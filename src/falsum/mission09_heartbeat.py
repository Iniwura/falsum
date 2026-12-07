"""Bounded local personal-agent review loop; not a payment client."""
from __future__ import annotations
import argparse
import hashlib
import hmac
import json
import re
import sqlite3
import sys
import time
from pathlib import Path
from .agent_evidence_heartbeat import assess_packet, unique_pairs, invalid_constant, MAX_BYTES

KEYS = {"task_id", "packet_sha256", "captured_at_epoch", "ttl_seconds",
        "budget_micro", "quote_micro", "purchase_state"}
STATES = {"NOT_ATTEMPTED", "FAILED", "UNKNOWN", "SETTLED_REPORTED"}
DECISIONS = {"FLAG_FOR_REVIEW", "REVIEW_REQUIRED", "INVALID_INPUT"}
MAX_MANIFEST = 8192

def result(decision, procurement="HOLD_NO_PAYMENT_AUTHORIZED", **extra):
    return {"schema": "falsum.mission09.local-heartbeat.v1",
            "decision": decision, "procurement": procurement,
            "new_paid_request": False, "payment_authorized": False,
            "external_action_authorized": False, "security_clearance": False,
            "provider_freshness_verified": False, "receipt_verified": False,
            "independent_adoption": False, "mission_complete": False, **extra}

def valid_int(v, low, high):
    return type(v) is int and low <= v <= high

def parse_manifest(raw):
    if type(raw) is not bytes or len(raw) > MAX_MANIFEST:
        raise ValueError("manifest")
    m = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_pairs,
                   parse_constant=invalid_constant)
    if type(m) is not dict or set(m) != KEYS:
        raise ValueError("keys")
    if (type(m["task_id"]) is not str or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",m["task_id"])
        or type(m["packet_sha256"]) is not str or not re.fullmatch(r"[0-9a-f]{64}",m["packet_sha256"])
        or not valid_int(m["captured_at_epoch"],0,2**53-1)
        or not valid_int(m["ttl_seconds"],1,86400)
        or not valid_int(m["budget_micro"],0,10**12)
        or not valid_int(m["quote_micro"],1,10**12)
        or type(m["purchase_state"]) is not str or m["purchase_state"] not in STATES):
        raise ValueError("manifest values")
    return m

def init_state(db):
    db.execute("""CREATE TABLE IF NOT EXISTS reviews (
        task TEXT NOT NULL, digest TEXT NOT NULL,
        captured INTEGER NOT NULL, ttl INTEGER NOT NULL, purchase TEXT NOT NULL,
        budget INTEGER NOT NULL, quote INTEGER NOT NULL, last_seen INTEGER NOT NULL,
        decision TEXT NOT NULL, ticks INTEGER NOT NULL,
        PRIMARY KEY(task,digest))""")
    db.execute("""CREATE TABLE IF NOT EXISTS procurement (
        task TEXT NOT NULL, digest TEXT NOT NULL,
        quote INTEGER NOT NULL, budget INTEGER NOT NULL,
        claimed_at INTEGER NOT NULL, attempts INTEGER NOT NULL,
        payment_state TEXT NOT NULL,
        PRIMARY KEY(task,digest))""")


def claim_procurement(db, manifest, raw, now, expected_quote_micro=None):
    """Atomically reserve the one allowed paid attempt for this packet.

    This is deliberately a claim, not a payment authorization.  The claim is
    durable before the caller constructs a payment header, so an upstream
    timeout, process crash, or restart cannot turn an unknown payment state
    into an automatic retry.
    """
    try:
        m = parse_manifest(manifest)
        if not valid_int(now, 0, 2**53 - 1):
            return {"claimed": False, "decision": "HOLD_INVALID_CLOCK"}
        if (type(raw) is not bytes or len(raw) > MAX_BYTES or
                not hmac.compare_digest(hashlib.sha256(raw).hexdigest(), m["packet_sha256"])):
            return {"claimed": False, "decision": "HOLD_PACKET_MISSING_OR_DIGEST_MISMATCH"}
        if now < m["captured_at_epoch"]:
            return {"claimed": False, "decision": "HOLD_FUTURE_TIMESTAMP"}
        task, digest = m["task_id"], m["packet_sha256"]
        db.execute("BEGIN IMMEDIATE")
        existing = db.execute(
            "SELECT quote,budget,claimed_at,attempts,payment_state FROM procurement "
            "WHERE task=? AND digest=?", (task, digest)).fetchone()
        if existing is not None:
            db.rollback()
            return {"claimed": False, "decision": "DUPLICATE_PURCHASE_PREVENTED",
                    "task_id": task, "packet_sha256": digest,
                    "attempts": existing[3], "payment_state": existing[4]}
        if now - m["captured_at_epoch"] >= m["ttl_seconds"]:
            db.rollback()
            return {"claimed": False, "decision": "HOLD_STALE_PACKET"}
        if m["purchase_state"] != "NOT_ATTEMPTED":
            db.rollback()
            return {"claimed": False, "decision": "HOLD_PURCHASE_STATE_NOT_ATTEMPTED"}
        if expected_quote_micro is not None and m["quote_micro"] != expected_quote_micro:
            db.rollback()
            return {"claimed": False, "decision": "HOLD_QUOTE_MISMATCH"}
        if m["quote_micro"] > m["budget_micro"]:
            db.rollback()
            return {"claimed": False, "decision": "HOLD_INSUFFICIENT_BUDGET"}
        db.execute("INSERT INTO procurement VALUES (?,?,?,?,?,?,?)",
                   (task, digest, m["quote_micro"], m["budget_micro"], now, 1, "CLAIMED"))
        db.commit()
        return {"claimed": True, "decision": "PROCUREMENT_CLAIMED",
                "task_id": task, "packet_sha256": digest,
                "quote_micro": m["quote_micro"], "budget_micro": m["budget_micro"],
                "attempts": 1, "payment_state": "CLAIMED"}
    except (ValueError, TypeError, KeyError, OverflowError, RecursionError, sqlite3.Error, OSError):
        try:
            db.rollback()
        except sqlite3.Error:
            pass
        return {"claimed": False, "decision": "HOLD_INVALID_INPUT_OR_STATE"}

def tick(db, manifest, raw, now):
    """All decisions require a trusted private state and operator manifest."""
    try:
        m = parse_manifest(manifest)
        if not valid_int(now,0,2**53-1):
            return result("HOLD_INVALID_CLOCK")
        procure = ("HOLD_INSUFFICIENT_BUDGET" if m["quote_micro"] > m["budget_micro"]
                   else "HOLD_NO_PAYMENT_AUTHORIZED")
        if (type(raw) is not bytes or len(raw)>MAX_BYTES or
            not hmac.compare_digest(hashlib.sha256(raw).hexdigest(),m["packet_sha256"])):
            return result("HOLD_PACKET_MISSING_OR_DIGEST_MISMATCH",procure)
        if now < m["captured_at_epoch"]:
            return result("HOLD_FUTURE_TIMESTAMP",procure)
        # Timestamp policy comes only from the trusted operator; it is not verified origin.
        task,digest=m["task_id"],m["packet_sha256"]
        policy=(m["captured_at_epoch"],m["ttl_seconds"],m["purchase_state"],
                m["budget_micro"],m["quote_micro"])
        db.execute("BEGIN IMMEDIATE")
        # Bind timestamps across task IDs too; changing a task name cannot refresh a digest.
        age_rows=db.execute("SELECT DISTINCT captured FROM reviews WHERE digest=?",(digest,)).fetchall()
        if any(v[0]!=policy[0] for v in age_rows):
            db.rollback()
            return result("HOLD_TIMESTAMP_REBIND",procure)
        old=db.execute("""SELECT captured,ttl,purchase,budget,quote,last_seen,decision,ticks
            FROM reviews WHERE task=? AND digest=?""",(task,digest)).fetchone()
        if old is not None and (tuple(old[:5])!=policy or now<old[5] or old[7]<1
                                or old[6] not in DECISIONS | {"HOLD_STALE_PACKET","HOLD_PAYMENT_FAILED_OR_UNKNOWN"}):
            db.rollback()
            return result("HOLD_STATE_OR_POLICY_MISMATCH",procure)
        stale=now-policy[0]>=policy[1]
        failed=policy[2] in {"FAILED","UNKNOWN"}
        if stale:
            decision="HOLD_STALE_PACKET"
            action="REQUEST_FRESH_EVIDENCE_FOR_MANUAL_REVIEW"
            reused=False
        elif failed:
            decision="HOLD_PAYMENT_FAILED_OR_UNKNOWN"
            action="CHECK_EXISTING_SETTLEMENT_MANUALLY"
            reused=False
        elif old is not None:
            decision=old[6]
            action="NO_DUPLICATE_REVIEW"
            reused=True
        else:
            assessed=assess_packet(raw,digest)
            decision=assessed.get("decision")
            if decision not in DECISIONS:
                raise ValueError("gate decision")
            action="ESCALATE_TO_MANUAL_REVIEW" if decision=="FLAG_FOR_REVIEW" else "MANUAL_REVIEW_REQUIRED"
            reused=False
        ticks=(old[7]+1) if old else 1
        if old is None:
            db.execute("INSERT INTO reviews VALUES (?,?,?,?,?,?,?,?,?,?)",
                       (task,digest,*policy,now,decision,ticks))
        else:
            # Once expired, never turn the previous packet into a current review.
            if old[6]=="HOLD_STALE_PACKET" and not stale:
                db.rollback()
                return result("HOLD_STATE_OR_POLICY_MISMATCH",procure)
            db.execute("UPDATE reviews SET last_seen=?,decision=?,ticks=? WHERE task=? AND digest=?",
                       (now,decision,ticks,task,digest))
        db.commit()
        return result(decision,procure,review_action=action,review_reused=reused,
                      tick_count=ticks,operator_age_seconds=now-policy[0],
                      operator_timestamp_only=True,quoted_budget_micro=policy[3],
                      illustrative_quote_micro=policy[4],purchase_state=policy[2])
    except (ValueError,TypeError,KeyError,OverflowError,RecursionError,sqlite3.Error,OSError):
        try: db.rollback()
        except sqlite3.Error: pass
        return result("HOLD_INVALID_INPUT_OR_STATE")

def bounded_read(path,limit):
    with open(path,"rb") as f:
        raw=f.read(limit+1)
    if len(raw)>limit:
        raise ValueError("oversize")
    return raw

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--manifest",required=True)
    p.add_argument("--packet",required=True)
    p.add_argument("--state",required=True)
    p.add_argument("--cycles",type=int,default=3)
    p.add_argument("--interval",type=int,default=1)
    p.add_argument("--claim-procurement", action="store_true")
    p.add_argument("--now", type=int, default=None)
    p.add_argument("--expected-quote-micro", type=int, default=None)
    args=p.parse_args(argv)
    if not valid_int(args.cycles,1,10) or not valid_int(args.interval,1,60):
        print(json.dumps(result("HOLD_INVALID_SCHEDULE")));return 2
    db=None
    try:
        paths=[Path(v).resolve() for v in (args.manifest,args.packet,args.state)]
        if len(set(paths))!=3 or (paths[2].exists() and not paths[2].is_file()):
            raise ValueError("paths")
        db=sqlite3.connect(paths[2],timeout=2,isolation_level=None)
        init_state(db)
        if args.claim_procurement:
            manifest = bounded_read(paths[0], MAX_MANIFEST)
            raw = bounded_read(paths[1], MAX_BYTES)
            claim = claim_procurement(db, manifest, raw,
                                      int(time.time()) if args.now is None else args.now,
                                      args.expected_quote_micro)
            print(json.dumps({"schema": "falsum.mission09.procurement-claim.v1", **claim},
                             sort_keys=True), flush=True)
            return 0 if claim.get("claimed") else 2
        for i in range(args.cycles):
            try:
                m=bounded_read(paths[0],MAX_MANIFEST)
                raw=bounded_read(paths[1],MAX_BYTES)
                r=tick(db,m,raw,int(time.time()))
            except (ValueError,OSError):
                r=result("HOLD_MISSING_OR_INVALID_LOCAL_FILES")
            print(json.dumps({"cycle":i+1,**r},sort_keys=True),flush=True)
            if i+1<args.cycles: time.sleep(args.interval)
        return 0 # execution status only, never an approval
    except (ValueError,OSError,sqlite3.Error):
        print(json.dumps(result("HOLD_INVALID_STATE_OR_PATH")))
        return 2
    finally:
        if db is not None: db.close()

if __name__=="__main__":
    raise SystemExit(main())
