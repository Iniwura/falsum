"""Local invoice/payment evidence binding, never payment authorization.

The caller owns the invoice namespace, trusted database path and expected
payment terms. Every attempt re-verifies the claim through the live RPC
contract. Database rollback, deletion or independent copies break replay
protection; this is not a distributed ledger or an invoice authentication
service.
"""
from __future__ import annotations
import hashlib
import json
import re
import sqlite3
from pathlib import Path

from .solana_payment_evidence import normalized_claim, verify_live

def result(decision, reason, recorded=False):
    return {"decision":decision,"reason":reason,"new_binding_recorded":recorded,
            "review_required":True,"payment_release_authorized":False,
            "security_clearance":False,"invoice_ownership_verified":False,
            "automated_action_allowed":False}

def digest(label, value):
    raw=json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()
    return hashlib.sha256(label.encode()+b"\0"+raw).hexdigest()

def bind_for_review(db: Path, invoice: str, claim: object) -> dict:
    """One verified signature per invoice, one invoice per verified signature.

    A match is evidence for manual review. Idempotent replays do not record
    new evidence bindings. A shared trusted SQLite file is mandatory.
    """
    try:
        if not isinstance(invoice,str) or not re.fullmatch(r"[A-Za-z0-9._:-]{1,128}",invoice):
            raise ValueError("invalid_invoice")
        db=Path(db)
        if str(db)==":memory:" or db.is_symlink() or not db.parent.is_dir():
            raise ValueError("invalid_database_path")
        c=normalized_claim(claim)
        live=verify_live(c)
        if live.get("decision")=="REJECT_CLAIM_MISMATCH" and live.get("two_observations_match") is True and live.get("public_rpc_fetch_performed") is True:
            return result("REJECT_CLAIM_MISMATCH","public_chain_claim_mismatch")
        observed=live.get("observed")
        if (live.get("decision")!="MATCHED_TRANSFER_EVIDENCE" or
                live.get("public_rpc_fetch_performed") is not True or
                live.get("two_observations_match") is not True or
                not isinstance(observed,dict) or
                any(observed.get(k)!=v for k,v in c.items())):
            return result("HOLD_UNVERIFIED","live_evidence_not_matched")
        invoice_hash=digest("invoice-v1",invoice)
        claim_hash=digest("payment-claim-v1",c)
        signature=c["signature"]
        genesis=c["genesis_hash"]
        con=sqlite3.connect(db,timeout=10,isolation_level=None)
        try:
            con.execute("BEGIN IMMEDIATE")
            con.execute("""CREATE TABLE IF NOT EXISTS payment_review_v1 (
                invoice_hash TEXT PRIMARY KEY NOT NULL,
                genesis TEXT NOT NULL,
                signature TEXT NOT NULL,
                claim_hash TEXT NOT NULL,
                UNIQUE(genesis,signature)
            )""")
            existing=con.execute("SELECT genesis,signature,claim_hash FROM payment_review_v1 WHERE invoice_hash=?",(invoice_hash,)).fetchone()
            if existing is not None:
                out=(result("ALREADY_RECORDED_FOR_REVIEW","same_binding")
                     if existing==(genesis,signature,claim_hash) else
                     result("REJECT_INVOICE_REBIND","invoice_has_different_binding"))
            elif con.execute("SELECT 1 FROM payment_review_v1 WHERE genesis=? AND signature=?",(genesis,signature)).fetchone():
                out=result("REJECT_TRANSACTION_REUSE","signature_bound_to_other_invoice")
            else:
                con.execute("INSERT INTO payment_review_v1 VALUES(?,?,?,?)",(invoice_hash,genesis,signature,claim_hash))
                out=result("RECORDED_FOR_REVIEW","new_local_binding",True)
            con.commit()
            return out
        except Exception:
            if con.in_transaction:con.rollback()
            raise
        finally:con.close()
    except (OSError,ValueError,TypeError,KeyError,sqlite3.Error):
        return result("HOLD_UNVERIFIED","invalid_input_or_local_storage_unavailable")
