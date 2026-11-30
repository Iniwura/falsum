#!/usr/bin/env python3
"""Read-only aggregate status check for Telegraph's SECURITY_REVIEW_GENERAL eval pool.

This intentionally does not call /submissions/mine: no submitter address is needed.
It cannot prove that any particular row was used by a miner.
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import ssl
import sys
from datetime import datetime, timezone
from pathlib import Path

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


MAX_LINE_BYTES = 8192
MAX_HEADER_BYTES = 32_768
MAX_TRAILER_BYTES = 16_384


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


async def _await_before_deadline(awaitable, deadline: float, stage: str, total_timeout: float):
    remaining = deadline - asyncio.get_running_loop().time()
    if remaining <= 0:
        raise ProbeFailure("NETWORK_TIMEOUT", stage=stage, total_timeout_seconds=total_timeout)
    try:
        return await asyncio.wait_for(awaitable, timeout=remaining)
    except asyncio.TimeoutError as exc:
        raise ProbeFailure("NETWORK_TIMEOUT", stage=stage, total_timeout_seconds=total_timeout) from exc


async def _readline(reader: asyncio.StreamReader, deadline: float, stage: str, total_timeout: float) -> bytes:
    try:
        line = await _await_before_deadline(reader.readline(), deadline, stage, total_timeout)
    except (ValueError, asyncio.LimitOverrunError) as exc:
        raise ProbeFailure("INVALID_RESPONSE", stage=stage, error_type="LineTooLong") from exc
    if not line:
        raise ProbeFailure("INCOMPLETE_RESPONSE", stage=stage, received_bytes=0)
    if not line.endswith(b"\r\n"):
        raise ProbeFailure("INCOMPLETE_RESPONSE", stage=stage, received_bytes=len(line))
    return line


async def _readexactly(
    reader: asyncio.StreamReader,
    size: int,
    deadline: float,
    stage: str,
    total_timeout: float,
) -> bytes:
    try:
        return await _await_before_deadline(reader.readexactly(size), deadline, stage, total_timeout)
    except asyncio.IncompleteReadError as exc:
        raise ProbeFailure(
            "INCOMPLETE_RESPONSE",
            stage=stage,
            expected_bytes=size,
            received_bytes=len(exc.partial),
        ) from exc


async def _read_chunked(
    reader: asyncio.StreamReader,
    deadline: float,
    total_timeout: float,
) -> bytes:
    body = bytearray()
    trailer_bytes = 0
    while True:
        line = await _readline(reader, deadline, "chunk_size", total_timeout)
        token = line[:-2].split(b";", 1)[0].strip()
        if not token or any(ch not in b"0123456789abcdefABCDEF" for ch in token):
            raise ProbeFailure("INVALID_RESPONSE", stage="chunk_size", error_type="InvalidChunkSize")
        try:
            size = int(token, 16)
        except ValueError as exc:
            raise ProbeFailure("INVALID_RESPONSE", stage="chunk_size", error_type="InvalidChunkSize") from exc
        if size > MAX_BYTES - len(body):
            raise ProbeFailure("RESPONSE_TOO_LARGE", max_bytes=MAX_BYTES)
        if size == 0:
            # RFC 9112 requires the trailer section's terminating empty line.
            # Do not accept EOF after the zero-size line as a complete message.
            while True:
                trailer = await _readline(reader, deadline, "chunk_trailers", total_timeout)
                trailer_bytes += len(trailer)
                if trailer_bytes > MAX_TRAILER_BYTES:
                    raise ProbeFailure("INVALID_RESPONSE", stage="chunk_trailers", error_type="TrailerSectionTooLarge")
                if trailer == b"\r\n":
                    return bytes(body)
                if trailer[:1] in (b" ", b"\t") or b":" not in trailer[:-2]:
                    raise ProbeFailure("INVALID_RESPONSE", stage="chunk_trailers", error_type="InvalidTrailer")
                trailer_name = trailer[:-2].split(b":", 1)[0].strip()
                if not trailer_name or not trailer_name.replace(b"-", b"").isalnum():
                    raise ProbeFailure("INVALID_RESPONSE", stage="chunk_trailers", error_type="InvalidTrailer")
        chunk = await _readexactly(reader, size, deadline, "chunk_data", total_timeout)
        terminator = await _readexactly(reader, 2, deadline, "chunk_terminator", total_timeout)
        if terminator != b"\r\n":
            raise ProbeFailure("INVALID_RESPONSE", stage="chunk_terminator", error_type="InvalidChunkTerminator")
        body.extend(chunk)


async def _exchange(
    reader: asyncio.StreamReader,
    writer: asyncio.StreamWriter,
    deadline: float,
    total_timeout: float,
) -> tuple[int, bytes]:
    request = (
        f"GET {PATH}?{QUERY} HTTP/1.1\r\n"
        f"Host: {HOST}\r\n"
        "Accept: application/json\r\n"
        "Accept-Encoding: identity\r\n"
        "User-Agent: FALSUM-Phase5DV-read-only-evalpool-status/1.0\r\n"
        "Connection: close\r\n\r\n"
    ).encode("ascii")
    writer.write(request)
    await _await_before_deadline(writer.drain(), deadline, "request_write", total_timeout)

    status_line = await _readline(reader, deadline, "status_line", total_timeout)
    parts = status_line[:-2].split(b" ", 2)
    if len(parts) < 2 or parts[0] not in (b"HTTP/1.0", b"HTTP/1.1") or len(parts[1]) != 3 or not parts[1].isdigit():
        raise ProbeFailure("INVALID_RESPONSE", stage="status_line", error_type="MalformedStatusLine")
    http_status = int(parts[1])
    if 300 <= http_status < 400:
        raise ProbeFailure("REDIRECT_BLOCKED", http_status=http_status)
    if http_status != 200:
        raise ProbeFailure("HTTP_UNAVAILABLE", http_status=http_status)

    headers: dict[bytes, list[bytes]] = {}
    header_bytes = 0
    while True:
        line = await _readline(reader, deadline, "headers", total_timeout)
        header_bytes += len(line)
        if header_bytes > MAX_HEADER_BYTES:
            raise ProbeFailure("INVALID_RESPONSE", stage="headers", error_type="HeaderSectionTooLarge")
        if line == b"\r\n":
            break
        if line[:1] in (b" ", b"\t") or b":" not in line[:-2]:
            raise ProbeFailure("INVALID_RESPONSE", stage="headers", error_type="MalformedHeader")
        name, value = line[:-2].split(b":", 1)
        key = name.strip().lower()
        if not key or not key.replace(b"-", b"").isalnum():
            raise ProbeFailure("INVALID_RESPONSE", stage="headers", error_type="MalformedHeaderName")
        headers.setdefault(key, []).append(value.strip())

    content_lengths = headers.get(b"content-length", [])
    transfer_encodings = headers.get(b"transfer-encoding", [])
    content_encodings = headers.get(b"content-encoding", [])
    if len(content_lengths) > 1 or len(transfer_encodings) > 1:
        raise ProbeFailure("INVALID_RESPONSE", stage="headers", error_type="DuplicateFramingHeader")
    if content_lengths and transfer_encodings:
        raise ProbeFailure("INVALID_RESPONSE", stage="headers", error_type="AmbiguousMessageFraming")
    if content_encodings and any(value.lower() != b"identity" for value in content_encodings):
        raise ProbeFailure("INVALID_RESPONSE", stage="headers", error_type="UnsupportedContentEncoding")

    if transfer_encodings:
        encodings = [part.strip().lower() for part in transfer_encodings[0].split(b",")]
        if encodings != [b"chunked"]:
            raise ProbeFailure("INVALID_RESPONSE", stage="headers", error_type="UnsupportedTransferEncoding")
        body = await _read_chunked(reader, deadline, total_timeout)
        return http_status, body

    if content_lengths:
        value = content_lengths[0]
        if not value or not value.isdigit():
            raise ProbeFailure("INVALID_RESPONSE", stage="headers", error_type="InvalidContentLength")
        declared_size = int(value)
        if declared_size > MAX_BYTES:
            raise ProbeFailure("RESPONSE_TOO_LARGE", declared_bytes=declared_size, max_bytes=MAX_BYTES)
        body = await _readexactly(reader, declared_size, deadline, "response_body", total_timeout)
        return http_status, body

    body = bytearray()
    while True:
        remaining = MAX_BYTES + 1 - len(body)
        if remaining <= 0:
            raise ProbeFailure("RESPONSE_TOO_LARGE", max_bytes=MAX_BYTES)
        chunk = await _await_before_deadline(
            reader.read(min(65_536, remaining)),
            deadline,
            "response_body",
            total_timeout,
        )
        if not chunk:
            return http_status, bytes(body)
        body.extend(chunk)
        if len(body) > MAX_BYTES:
            raise ProbeFailure("RESPONSE_TOO_LARGE", max_bytes=MAX_BYTES)


async def _fetch_async(
    *,
    host: str = HOST,
    port: int = 443,
    ssl_context: ssl.SSLContext | None = None,
    total_timeout: float = TOTAL_TIMEOUT,
) -> tuple[int, bytes]:
    loop = asyncio.get_running_loop()
    deadline = loop.time() + total_timeout
    writer = None
    try:
        kwargs = {"limit": MAX_LINE_BYTES}
        if ssl_context is None and host == HOST and port == 443:
            ssl_context = ssl.create_default_context()
        if ssl_context is not None:
            kwargs["ssl"] = ssl_context
            kwargs["server_hostname"] = host
        reader, writer = await _await_before_deadline(
            asyncio.open_connection(host, port, **kwargs),
            deadline,
            "connection",
            total_timeout,
        )
        return await _exchange(reader, writer, deadline, total_timeout)
    except ProbeFailure:
        raise
    except (OSError, ssl.SSLError) as exc:
        raise ProbeFailure("NETWORK_UNAVAILABLE", stage="connection", error_type=type(exc).__name__) from exc
    finally:
        if writer is not None:
            writer.close()
            remaining = deadline - loop.time()
            if remaining > 0:
                try:
                    await asyncio.wait_for(writer.wait_closed(), timeout=min(0.5, remaining))
                except (asyncio.TimeoutError, OSError, ssl.SSLError):
                    pass


def fetch() -> tuple[int, bytes]:
    """One bounded HTTPS GET to the exact endpoint; no redirects or credentials."""
    try:
        return asyncio.run(_fetch_async())
    except ProbeFailure:
        raise
    except RuntimeError as exc:
        raise ProbeFailure("NETWORK_UNAVAILABLE", error_type="EventLoopAlreadyRunning") from exc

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
        sys.exit(f"PHASE5DV INVALID CONFIGURATION: {exc}")
