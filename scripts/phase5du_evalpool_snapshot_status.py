#!/usr/bin/env python3
"""Read-only aggregate status check for Telegraph's SECURITY_REVIEW_GENERAL eval pool.

This intentionally does not call /submissions/mine: no submitter address is needed.
It cannot prove that any particular row was used by a miner.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

URL = "https://devnode.telegraphprotocol.com/api/evalpool/status?intent_id=SECURITY_REVIEW_GENERAL"
HOST = "devnode.telegraphprotocol.com"
MAX_BYTES = 1_000_000
TIMEOUT = 20


def require(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def snapshot_summary(value: object, label: str) -> dict | None:
    if value is None:
        return None
    require(isinstance(value, dict), f"{label} must be an object or null")
    corpus = value.get("corpus_version")
    rows = value.get("rows")
    submitters = value.get("submitters")
    activation = value.get("activation_epoch")
    require(isinstance(corpus, str) and corpus, f"{label}.corpus_version missing")
    require(type(rows) is int and rows >= 0, f"{label}.rows invalid")
    require(type(submitters) is int and submitters >= 0, f"{label}.submitters invalid")
    require(type(activation) is int and activation >= 0, f"{label}.activation_epoch invalid")
    return {
        "corpus_version": corpus,
        "rows": rows,
        "submitters": submitters,
        "activation_epoch": activation,
    }


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch() -> tuple[int, bytes]:
    request = Request(URL, headers={
        "Accept": "application/json",
        "User-Agent": "FALSUM-Phase5DU-read-only-evalpool-status/1.0",
    })
    # Do not follow redirects. The only permitted request target is the pinned
    # HTTPS host; a redirect is recorded as an HTTP failure, never fetched.
    opener = build_opener(NoRedirect)
    with opener.open(request, timeout=TIMEOUT) as response:
        final = urlparse(response.geturl())
        require(final.scheme == "https" and final.hostname == HOST,
                "response URL is outside the pinned HTTPS host")
        status = response.status
        raw = response.read(MAX_BYTES + 1)
    require(len(raw) <= MAX_BYTES, f"response exceeds {MAX_BYTES}-byte cap")
    return status, raw


def build_report() -> dict:
    now = datetime.now(timezone.utc).isoformat()
    try:
        http_status, raw = fetch()
    except HTTPError as exc:
        return {
            "status": "HTTP_UNAVAILABLE",
            "retrieved_at_utc": now,
            "source_url": URL,
            "http_status": exc.code,
            "per_row_usage_proven": False,
            "limitation": "This public endpoint exposes aggregate snapshots only; it does not expose per-row miner-use records.",
        }
    except URLError as exc:
        reason = getattr(exc, "reason", None)
        return {
            "status": "NETWORK_UNAVAILABLE",
            "retrieved_at_utc": now,
            "source_url": URL,
            "network_error_type": type(reason).__name__ if reason is not None else type(exc).__name__,
            "per_row_usage_proven": False,
            "limitation": "Could not reach the public status endpoint from this runner. No fallback or guessed values are used.",
        }

    try:
        payload = json.loads(raw.decode("utf-8", "strict"))
        require(isinstance(payload, dict), "response root must be an object")
        require(payload.get("intent_id") == "SECURITY_REVIEW_GENERAL", "unexpected intent_id")
        current_epoch = payload.get("current_epoch")
        submitters = payload.get("submitters")
        eligible_submitters = payload.get("eligible_submitters")
        min_submitters = payload.get("min_submitters")
        counts = payload.get("counts")
        require(type(current_epoch) is int and current_epoch >= 0, "current_epoch invalid")
        require(type(submitters) is int and submitters >= 0, "submitters invalid")
        require(type(eligible_submitters) is int and eligible_submitters >= 0,
                "eligible_submitters invalid")
        require(type(min_submitters) is int and min_submitters >= 0, "min_submitters invalid")
        require(isinstance(counts, list), "counts must be an array")
        safe_counts = []
        for row in counts:
            require(isinstance(row, dict), "count row must be an object")
            state = row.get("status")
            count = row.get("count")
            reason = row.get("reason")
            require(isinstance(state, str) and state, "count status missing")
            require(type(count) is int and count >= 0, "count value invalid")
            require(reason is None or isinstance(reason, str), "count reason invalid")
            safe_counts.append({
                "status": state,
                "reason": reason[:64] if reason else None,
                "count": count,
            })
        snapshot = snapshot_summary(payload.get("snapshot"), "snapshot")
        active = snapshot_summary(payload.get("active_snapshot"), "active_snapshot")
        minimum_met = eligible_submitters >= min_submitters
        active_now = active is not None and active["activation_epoch"] <= current_epoch
        latest_active = (
            snapshot is not None and active is not None
            and snapshot["corpus_version"] == active["corpus_version"]
        )
        if active is None:
            state = "NO_ACTIVE_SNAPSHOT"
        elif not active_now:
            state = "ACTIVE_SNAPSHOT_NOT_YET_EFFECTIVE"
        elif snapshot is not None and not latest_active:
            state = "OLDER_SNAPSHOT_ACTIVE_LATEST_WAITING"
        else:
            state = "ACTIVE_SNAPSHOT_CONFIRMED"
        return {
            "status": state,
            "retrieved_at_utc": now,
            "source_url": URL,
            "http_status": http_status,
            "raw_response_sha256": hashlib.sha256(raw).hexdigest(),
            "intent_id": "SECURITY_REVIEW_GENERAL",
            "current_epoch": current_epoch,
            "submitters": submitters,
            "eligible_submitters": eligible_submitters,
            "min_submitters": min_submitters,
            "eligible_submitter_minimum_met": minimum_met,
            "counts": safe_counts,
            "snapshot": snapshot,
            "active_snapshot": active,
            "latest_snapshot_is_active": latest_active,
            "per_row_usage_proven": False,
            "limitation": "The documented public status endpoint exposes aggregate snapshots only. It cannot prove that any specific submitted row was used in a miner's score.",
        }
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError, TypeError, KeyError) as exc:
        return {
            "status": "INVALID_RESPONSE",
            "retrieved_at_utc": now,
            "source_url": URL,
            "http_status": http_status,
            "raw_response_sha256": hashlib.sha256(raw).hexdigest(),
            "error": str(exc)[:300],
            "per_row_usage_proven": False,
        }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    require(args.out.suffix == ".json", "output must end in .json")
    require(not args.out.exists() and not args.out.is_symlink(), "output must be a fresh path")
    report = build_report()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(report, handle, indent=2, sort_keys=True, allow_nan=False)
        handle.write("\n")
    print(json.dumps({k: report[k] for k in report if k not in ("counts", "snapshot", "active_snapshot")}, sort_keys=True))
    return 1 if report["status"] == "INVALID_RESPONSE" else 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except ValueError as exc:
        sys.exit(f"PHASE5DU INVALID CONFIGURATION: {exc}")
