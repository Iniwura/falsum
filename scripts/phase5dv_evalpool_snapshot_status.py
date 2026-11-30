#!/usr/bin/env python3
"""Read-only aggregate status check for Telegraph's SECURITY_REVIEW_GENERAL eval pool.

This intentionally does not call /submissions/mine: no submitter address is needed.
It cannot prove that any particular row was used by a miner.
"""
from __future__ import annotations

import argparse
import hashlib
import http.client
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

HOST = "devnode.telegraphprotocol.com"
PATH = "/api/evalpool/status"
QUERY = "intent_id=SECURITY_REVIEW_GENERAL"
URL = f"https://{HOST}{PATH}?{QUERY}"
IO_TIMEOUT = 2
TOTAL_TIMEOUT = 25
MAX_BYTES = 1_000_000
DOCUMENTED_QUESTION_CONTRIBUTOR_MINIMUM = 5
DOCUMENTATION_URL = "https://anjoman.ai/docs/scoring/contribute-evaluation-data"


class ProbeFailure(Exception):
    def __init__(self, status: str, **details):
        super().__init__(status)
        self.status = status
        self.details = details


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def require(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def snapshot_summary(value: object, label: str) -> dict | None:
    if value is None:
        return None
    require(isinstance(value, dict), f"{label} must be an object or explicit null")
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


def parse_response(payload: object, raw: bytes, http_status: int, retrieved_at: str) -> dict:
    require(isinstance(payload, dict), "response root must be an object")
    require(payload.get("intent_id") == "SECURITY_REVIEW_GENERAL", "unexpected intent_id")
    # Missing and explicitly-null snapshots are different. Both keys must exist.
    require("snapshot" in payload, "snapshot key missing")
    require("active_snapshot" in payload, "active_snapshot key missing")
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
    snapshot = snapshot_summary(payload["snapshot"], "snapshot")
    active = snapshot_summary(payload["active_snapshot"], "active_snapshot")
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
        "retrieved_at_utc": retrieved_at,
        "source_url": URL,
        "http_status": http_status,
        "raw_response_sha256": hashlib.sha256(raw).hexdigest(),
        "intent_id": "SECURITY_REVIEW_GENERAL",
        "current_epoch": current_epoch,
        "submitters": submitters,
        "eligible_submitters": eligible_submitters,
        "min_submitters": min_submitters,
        "eligible_submitter_minimum_met": minimum_met,
        "documented_question_contributor_minimum": DOCUMENTED_QUESTION_CONTRIBUTOR_MINIMUM,
        "documented_minimum_matches_runtime": min_submitters == DOCUMENTED_QUESTION_CONTRIBUTOR_MINIMUM,
        "minimum_documentation_url": DOCUMENTATION_URL,
        "minimum_interpretation": "The published guide states five contributors for question material; min_submitters is the live runtime value. A mismatch is surfaced, not treated as a fetch failure or proof of misconfiguration.",
        "counts": safe_counts,
        "snapshot": snapshot,
        "active_snapshot": active,
        "latest_snapshot_is_active": latest_active,
        "per_row_usage_proven": False,
        "limitation": "The documented public status endpoint exposes aggregate snapshots only. It cannot prove that any specific submitted row was used in a miner's score.",
    }


def fetch() -> tuple[int, bytes]:
    """One pinned HTTPS GET, no redirects, byte cap and elapsed-time budget."""
    request = Request(URL, headers={
        "Accept": "application/json",
        "Accept-Encoding": "identity",
        "User-Agent": "FALSUM-Phase5DV-read-only-evalpool-status/1.0",
    })
    opener = build_opener(NoRedirect)
    deadline = time.monotonic() + TOTAL_TIMEOUT
    try:
        response = opener.open(request, timeout=IO_TIMEOUT)
    except HTTPError as exc:
        if 300 <= exc.code < 400:
            raise ProbeFailure("REDIRECT_BLOCKED", http_status=exc.code) from exc
        raise ProbeFailure("HTTP_UNAVAILABLE", http_status=exc.code) from exc
    except http.client.HTTPException as exc:
        raise ProbeFailure("INVALID_RESPONSE", error_type=type(exc).__name__) from exc
    except (TimeoutError, OSError) as exc:
        raise ProbeFailure("NETWORK_UNAVAILABLE", error_type=type(exc).__name__) from exc
    except URLError as exc:
        reason = getattr(exc, "reason", None)
        if isinstance(reason, (TimeoutError, OSError)):
            state = "NETWORK_TIMEOUT" if isinstance(reason, TimeoutError) else "NETWORK_UNAVAILABLE"
            raise ProbeFailure(state, error_type=type(reason).__name__) from exc
        raise ProbeFailure("NETWORK_UNAVAILABLE", error_type=type(reason).__name__ if reason else "URLError") from exc

    with response:
        final = urlparse(response.geturl())
        require(
            final.scheme == "https"
            and final.hostname == HOST
            and final.port in (None, 443)
            and final.path == PATH
            and final.query == QUERY,
            "response URL is outside the exact pinned HTTPS endpoint",
        )
        http_status = response.getcode()
        if http_status != 200:
            raise ProbeFailure("HTTP_UNAVAILABLE", http_status=http_status)

        declared = response.headers.get("Content-Length")
        declared_size = None
        if declared is not None:
            try:
                declared_size = int(declared)
            except ValueError as exc:
                raise ProbeFailure("INVALID_RESPONSE", error="invalid Content-Length") from exc
            if declared_size < 0 or declared_size > MAX_BYTES:
                raise ProbeFailure("RESPONSE_TOO_LARGE", declared_bytes=declared_size, max_bytes=MAX_BYTES)

        raw = bytearray()
        while True:
            if time.monotonic() >= deadline:
                raise ProbeFailure("NETWORK_TIMEOUT", stage="response_body", total_timeout_seconds=TOTAL_TIMEOUT)
            try:
                # read1 returns after one underlying read; the loop checks the
                # monotonic deadline between chunks instead of waiting for EOF.
                chunk = response.read1(min(65_536, MAX_BYTES + 1 - len(raw)))
            except http.client.IncompleteRead as exc:
                expected = exc.expected if type(exc.expected) is int else None
                framing = (
                    "chunked" if getattr(response, "chunked", False)
                    else "content_length" if declared_size is not None
                    else "unknown"
                )
                raise ProbeFailure(
                    "INCOMPLETE_RESPONSE",
                    framing=framing,
                    expected_bytes=expected,
                    received_bytes=len(raw) + len(exc.partial),
                ) from exc
            except http.client.HTTPException as exc:
                framing = (
                    "chunked" if getattr(response, "chunked", False)
                    else "content_length" if declared_size is not None
                    else "unknown"
                )
                raise ProbeFailure(
                    "INVALID_RESPONSE",
                    framing=framing,
                    error_type=type(exc).__name__,
                    received_bytes=len(raw),
                ) from exc
            except (TimeoutError, OSError) as exc:
                raise ProbeFailure("NETWORK_TIMEOUT", stage="response_body", error_type=type(exc).__name__) from exc
            if not chunk:
                break
            raw.extend(chunk)
            if len(raw) > MAX_BYTES:
                raise ProbeFailure("RESPONSE_TOO_LARGE", max_bytes=MAX_BYTES)
        if time.monotonic() > deadline:
            raise ProbeFailure("NETWORK_TIMEOUT", stage="response_body", total_timeout_seconds=TOTAL_TIMEOUT)
        if declared_size is not None and len(raw) != declared_size:
            raise ProbeFailure(
                "INCOMPLETE_RESPONSE",
                declared_bytes=declared_size,
                received_bytes=len(raw),
            )
        return http_status, bytes(raw)


def build_report() -> dict:
    now = datetime.now(timezone.utc).isoformat()
    try:
        http_status, raw = fetch()
    except ProbeFailure as exc:
        return {
            "status": exc.status,
            "retrieved_at_utc": now,
            "source_url": URL,
            "per_row_usage_proven": False,
            "limitation": "The probe did not obtain a valid aggregate status response. No fallback or guessed values are used.",
            **exc.details,
        }
    except ValueError as exc:
        return {
            "status": "INVALID_RESPONSE",
            "retrieved_at_utc": now,
            "source_url": URL,
            "error": str(exc)[:300],
            "per_row_usage_proven": False,
        }

    try:
        payload = json.loads(raw.decode("utf-8", "strict"))
        return parse_response(payload, raw, http_status, now)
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
