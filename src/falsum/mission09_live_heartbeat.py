"""Read-only Telegraph preflight joined to the Mission 09 heartbeat.

This module performs only public Intent/schema/provider reads, an unpaid 402
quote request, and an independent OSV reference read.  It then feeds an
independent-reference projection into the existing local heartbeat gate.  No
payment header, wallet, signature, or paid POST is created here.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import sqlite3
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from .mission09_heartbeat import init_state, tick

LIVE_INTENT = "SECURITY_REVIEW_GENERAL"
TARGET = {"ecosystem": "RubyGems", "package": "rack", "version": "3.2.5"}
TARGET_TEXT = "RubyGems:rack@3.2.5"
DEFAULT_NODE = "https://devnode.telegraphprotocol.com"
DEFAULT_REFERENCE_URL = "https://api.osv.dev/v1/query"
ASK_PATH = "/engine/v1/ask"
TASK_ID = "mission09-rack-3-2-5"
MAX_RESPONSE_BYTES = 4 * 1024 * 1024
MAX_REFERENCE_IDS = 100

# The paid adapter is deliberately separate from this read-only preparation.
# If later owner authorization is given, the adapter delegates the hardened
# shared implementation and its synchronous single-attempt guard.
PAID_CAPTURE_IMPLEMENTATION = "scripts/mission09-live-paid-capture.mjs"
PAID_CAPTURE_SHARED_IMPLEMENTATION = "scripts/mission14-live-paid-capture.mjs"
PAID_CAPTURE_GUARD = "postPaidOnce"
PAID_CAPTURE_REGRESSION = "scripts/test-mission09-live-paid-capture.mjs"


class LivePreparationError(ValueError):
    """The live contract or independent reference cannot be proven."""


def _sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _utc() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _json_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def _pretty(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True,
                       indent=2, allow_nan=False) + "\n").encode("utf-8")


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise LivePreparationError(message)


def _response_headers(headers: Any) -> dict[str, str]:
    if headers is None:
        return {}
    try:
        return {str(k).lower(): str(v) for k, v in headers.items()}
    except AttributeError as exc:
        raise LivePreparationError("invalid response headers") from exc


def fetch_bytes(
    url: str,
    *,
    method: str = "GET",
    body: bytes | None = None,
    headers: dict[str, str] | None = None,
    timeout: float = 30.0,
) -> dict[str, Any]:
    """Fetch bounded public bytes, retaining HTTP 402 bodies for inspection."""
    request_headers = dict(headers or {})
    request = Request(url, data=body, headers=request_headers, method=method)
    response_headers: Any = {}
    try:
        with urlopen(request, timeout=timeout) as response:
            raw = response.read(MAX_RESPONSE_BYTES + 1)
            status = int(response.status)
            response_headers = response.headers
    except HTTPError as error:
        raw = error.read(MAX_RESPONSE_BYTES + 1)
        status = int(error.code)
        response_headers = error.headers
    except (URLError, TimeoutError, OSError) as error:
        raise LivePreparationError(f"public read failed: {type(error).__name__}") from error
    _require(len(raw) <= MAX_RESPONSE_BYTES, "public response exceeds byte limit")
    return {
        "url": url,
        "method": method,
        "request_headers": request_headers,
        "status": status,
        "headers": _response_headers(response_headers),
        "raw": raw,
        "body_bytes": len(raw),
        "body_sha256": _sha256(raw),
        "retrieved_at_utc": _utc(),
    }


def _json_response(result: dict[str, Any], label: str) -> Any:
    try:
        return json.loads(result["raw"].decode("utf-8"))
    except (KeyError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise LivePreparationError(f"{label} is not valid JSON") from error


def _header(result: dict[str, Any], name: str) -> str | None:
    headers = result.get("headers")
    if not isinstance(headers, dict):
        return None
    value = headers.get(name.lower())
    return value if isinstance(value, str) else None


def _decode_header(value: str, label: str) -> dict[str, Any]:
    try:
        decoded = base64.b64decode(value, validate=True)
        parsed = json.loads(decoded.decode("utf-8"))
    except (ValueError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise LivePreparationError(f"{label} is not base64 JSON") from error
    _require(isinstance(parsed, dict), f"{label} must be an object")
    return parsed


def _find_field(items: Any, name: str) -> dict[str, Any]:
    if not isinstance(items, list):
        raise LivePreparationError("live schema field list is missing")
    for item in items:
        if isinstance(item, dict) and item.get("name") == name:
            return item
    raise LivePreparationError(f"live schema field {name!r} is missing")


def _public_offer(offer: dict[str, Any]) -> dict[str, Any]:
    extra = offer.get("extra")
    return {
        "scheme": offer.get("scheme"),
        "network": offer.get("network"),
        "asset": offer.get("asset"),
        "payTo": offer.get("payTo"),
        "amount": str(offer.get("amount")) if offer.get("amount") is not None else None,
        "maxTimeoutSeconds": offer.get("maxTimeoutSeconds"),
        "extra": {
            "name": extra.get("name") if isinstance(extra, dict) else None,
            "version": extra.get("version") if isinstance(extra, dict) else None,
        },
    }


def _write_exclusive(directory: Path, name: str, raw: bytes) -> None:
    path = directory / name
    with path.open("xb") as handle:
        handle.write(raw)


def _write_json(directory: Path, name: str, value: Any) -> None:
    _write_exclusive(directory, name, _pretty(value))


def _provider_summary(miners: Any) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    rows = miners.get("miners") if isinstance(miners, dict) else None
    _require(isinstance(rows, list), "provider availability shape is missing miners")
    public = []
    mapped = []
    for item in rows:
        if not isinstance(item, dict):
            continue
        record = {
            "id": item.get("id"),
            "slug": item.get("slug"),
            "name": item.get("name"),
            "compatible": item.get("compatible"),
            "cost_per_call": item.get("cost_per_call"),
            "compatible_endpoints": item.get("compatible_endpoints"),
        }
        public.append(record)
        endpoints = item.get("compatible_endpoints")
        if item.get("compatible") is True and isinstance(endpoints, list) and endpoints:
            if any(isinstance(endpoint, str) and endpoint != "/query" for endpoint in endpoints):
                mapped.append(record)
    return public, mapped


def _reference_summary(reference: dict[str, Any], target: dict[str, str]) -> tuple[dict[str, Any], list[str]]:
    payload = _json_response(reference, "OSV reference")
    vulns = payload.get("vulns", []) if isinstance(payload, dict) else None
    _require(isinstance(vulns, list), "OSV reference has no vulnerability list")
    identifiers: list[str] = []
    rows: list[dict[str, Any]] = []
    for item in vulns[:MAX_REFERENCE_IDS]:
        if not isinstance(item, dict) or not isinstance(item.get("id"), str):
            continue
        identifier = item["id"]
        identifiers.append(identifier)
        aliases = item.get("aliases")
        rows.append({
            "id": identifier,
            "aliases": [value for value in aliases if isinstance(value, str)] if isinstance(aliases, list) else [],
            "published": item.get("published") if isinstance(item.get("published"), str) else None,
            "modified": item.get("modified") if isinstance(item.get("modified"), str) else None,
            "summary": item.get("summary") if isinstance(item.get("summary"), str) else None,
        })
    _require(identifiers, "OSV reference returned no identifiers")
    return {
        "schema": "falsum.mission09.independent-reference.v1",
        "source": "OSV",
        "url": reference["url"],
        "method": reference["method"],
        "http_status": reference["status"],
        "target": target,
        "retrieved_at_utc": reference["retrieved_at_utc"],
        "body_bytes": reference["body_bytes"],
        "body_sha256": reference["body_sha256"],
        "advisory_count": len(identifiers),
        "advisories": rows,
        "current_feed_completeness": False,
    }, identifiers


def prepare_live_task(
    *,
    output: Path,
    base_url: str = DEFAULT_NODE,
    reference_url: str = DEFAULT_REFERENCE_URL,
    fetcher: Callable[..., dict[str, Any]] = fetch_bytes,
    captured_at_epoch: int | None = None,
    budget_micro: int = 0,
    ttl_seconds: int = 300,
) -> dict[str, Any]:
    """Read the live contract, freeze a reference, obtain a 402 quote, and tick."""
    _require(type(budget_micro) is int and 0 <= budget_micro <= 10**12, "invalid budget")
    _require(type(ttl_seconds) is int and 1 <= ttl_seconds <= 86400, "invalid TTL")
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    base = base_url.rstrip("/")
    catalogue_url = base + "/engine/v1/intents"
    intent_url = base + "/engine/v1/intents/" + quote(LIVE_INTENT, safe="")
    miners_url = intent_url + "/miners"
    ask_url = base + ASK_PATH
    request = {"intent": LIVE_INTENT, "params": {"target": TARGET_TEXT}}
    request_raw = _json_bytes(request)
    reference_request_raw = _json_bytes({"package": {"ecosystem": TARGET["ecosystem"], "name": TARGET["package"]},
                                         "version": TARGET["version"]})
    public_headers = {"Accept": "application/json", "User-Agent": "FALSUM-Mission09-live-prep/1.0"}

    catalogue = fetcher(catalogue_url, method="GET", headers=public_headers)
    detail = fetcher(intent_url, method="GET", headers=public_headers)
    miners_result = fetcher(miners_url, method="GET", headers=public_headers)
    catalogue_json = _json_response(catalogue, "Intent catalogue")
    detail_json = _json_response(detail, "Intent detail")
    miners_json = _json_response(miners_result, "provider availability")
    _require(catalogue["status"] == 200 and detail["status"] == 200 and miners_result["status"] == 200,
             "live Intent/schema/provider read failed")
    intents = catalogue_json.get("intents") if isinstance(catalogue_json, dict) else None
    entry = next((item for item in intents or []
                  if isinstance(item, dict) and item.get("intent_name") == LIVE_INTENT), None)
    _require(isinstance(entry, dict) and entry.get("canonical") is True,
             "canonical live Intent is unavailable")
    _require(detail_json.get("intent_name") == LIVE_INTENT and detail_json.get("class") == "judgment",
             "live Intent identity/class changed")
    lifecycle = detail_json.get("lifecycle")
    _require(isinstance(lifecycle, dict) and lifecycle.get("state") == "active",
             "live Intent is not active")
    target_field = _find_field(detail_json.get("request", {}).get("params"), "target")
    _require(target_field.get("type") == "string" and target_field.get("required") is True,
             "live target request schema changed")
    response_fields = detail_json.get("response", {}).get("fields")
    expected_response_types = {"verdict": "enum", "vulnerability_count": "number",
                               "issues": "list", "summary": "string"}
    response_summary = []
    for name, expected_type in expected_response_types.items():
        field = _find_field(response_fields, name)
        _require(field.get("type") == expected_type, f"live response field {name} changed")
        response_summary.append({"name": name, "type": field.get("type"),
                                 "description": field.get("description")})
    providers, mapped_providers = _provider_summary(miners_json)
    _require(providers and mapped_providers, "no compatible live provider is listed")

    reference = fetcher(reference_url, method="POST", body=reference_request_raw,
                        headers={**public_headers, "Content-Type": "application/json"})
    _require(reference["status"] == 200, "independent OSV reference read failed")
    reference_summary, advisory_ids = _reference_summary(reference, TARGET)

    quote_result = fetcher(ask_url, method="POST", body=request_raw,
                           headers={**public_headers, "Content-Type": "application/json"})
    _require(quote_result["status"] == 402, f"unpaid quote expected HTTP 402, got {quote_result['status']}")
    quote_header = _header(quote_result, "payment-required")
    _require(quote_header is not None, "unpaid quote lacks payment-required header")
    quote_envelope = _decode_header(quote_header, "payment-required")
    _require(quote_envelope.get("x402Version") == 2 and quote_envelope.get("resource", {}).get("url") == ask_url,
             "unpaid quote contract changed")
    offers = quote_envelope.get("accepts")
    _require(isinstance(offers, list) and offers, "unpaid quote has no offers")
    public_offers = [_public_offer(item) for item in offers if isinstance(item, dict)]
    selected = next((item for item in public_offers
                     if item.get("network") == "eip155:84532" and item.get("scheme") == "exact"), None)
    _require(selected is not None and isinstance(selected.get("amount"), str) and selected["amount"].isdigit(),
             "Rabby-compatible Base Sepolia quote is unavailable")
    quote_micro = int(selected["amount"])
    captured = captured_at_epoch if captured_at_epoch is not None else int(time.time())
    _require(type(captured) is int and 0 <= captured <= 2**53 - 1, "invalid capture timestamp")

    # The heartbeat packet is an independent-reference projection.  It is not
    # relabeled as a Telegraph response because the unpaid path never obtains
    # provider answer bytes.
    packet = {
        "intent": LIVE_INTENT,
        "target": TARGET,
        "references": advisory_ids,
        "response": {
            "verdict": "Needs changes" if advisory_ids else "Secure",
            "vulnerability_count": len(advisory_ids),
            "issues": advisory_ids,
            "summary": "Independent OSV snapshot only; no Telegraph response was obtained because preparation stopped at the unpaid quote.",
        },
    }
    packet_raw = _json_bytes(packet)
    manifest = {
        "task_id": TASK_ID,
        "packet_sha256": _sha256(packet_raw),
        "captured_at_epoch": captured,
        "ttl_seconds": ttl_seconds,
        "budget_micro": budget_micro,
        "quote_micro": quote_micro,
        "purchase_state": "NOT_ATTEMPTED",
    }
    manifest_raw = _json_bytes(manifest)
    _write_exclusive(output, "intent-catalogue.raw.json", catalogue["raw"])
    _write_exclusive(output, "intent-schema.raw.json", detail["raw"])
    _write_exclusive(output, "miner-availability.raw.json", miners_result["raw"])
    _write_exclusive(output, "reference-osv.raw.json", reference["raw"])
    _write_exclusive(output, "quote-body.raw.json", quote_result["raw"])
    _write_exclusive(output, "quote-header.raw.txt", quote_header.encode("ascii"))
    _write_exclusive(output, "packet.json", packet_raw)
    _write_exclusive(output, "manifest.json", manifest_raw)
    _write_json(output, "state-policy.json", {"budget_micro": budget_micro, "quote_micro": quote_micro,
                                                "ttl_seconds": ttl_seconds, "purchase_state": "NOT_ATTEMPTED"})

    state_path = output / "state.db"
    db = sqlite3.connect(state_path, isolation_level=None)
    try:
        init_state(db)
        first = tick(db, manifest_raw, packet_raw, captured + 1)
        second = tick(db, manifest_raw, packet_raw, captured + 2)
    finally:
        db.close()
    # A second connection is the persistent-restart proof; it must reuse the
    # same digest and policy rather than evaluating the packet again.
    db = sqlite3.connect(state_path, isolation_level=None)
    try:
        init_state(db)
        restarted = tick(db, manifest_raw, packet_raw, captured + 3)
    finally:
        db.close()
    heartbeat_rows = [first, second, restarted]
    _write_json(output, "heartbeat-results.json", {"schema": "falsum.mission09.live-heartbeat-results.v1",
                                                    "rows": heartbeat_rows})

    summary = {
        "schema": "falsum.mission09.live-preparation.v1",
        "status": "UNPAID_PREPARATION_COMPLETE",
        "task_id": TASK_ID,
        "intent": LIVE_INTENT,
        "target": TARGET,
        "target_text": TARGET_TEXT,
        "checked_at_utc": _utc(),
        "live_intent": {
            "catalogue_url": catalogue_url, "http_status": catalogue["status"],
            "body_sha256": catalogue["body_sha256"], "canonical": True,
            "detail_url": intent_url, "detail_http_status": detail["status"],
            "detail_body_sha256": detail["body_sha256"], "lifecycle": lifecycle,
        },
        "schema": {"request": {"name": "target", "type": "string", "required": True},
                   "response": response_summary},
        "provider_availability": {
            "url": miners_url, "http_status": miners_result["status"],
            "body_sha256": miners_result["body_sha256"], "listed_count": len(providers),
            "mapped_compatible_count": len(mapped_providers),
            "mapped_compatible_provider_ids": [item.get("id") for item in mapped_providers],
            "mapped_compatible_provider_slugs": [item.get("slug") for item in mapped_providers],
        },
        "independent_reference": reference_summary,
        "unpaid_quote": {
            "url": ask_url, "method": "POST", "http_status": quote_result["status"],
            "body_sha256": quote_result["body_sha256"], "header_sha256": _sha256(quote_header.encode("ascii")),
            "x402_version": quote_envelope["x402Version"], "resource_url": quote_envelope["resource"]["url"],
            "offers": public_offers, "selected_offer": selected,
            "payment_header_sent": False, "payment_attempted": False,
        },
        "heartbeat": {
            "manifest_sha256": _sha256(manifest_raw), "packet_sha256": manifest["packet_sha256"],
            "budget_micro": budget_micro, "quote_micro": quote_micro,
            "rows": heartbeat_rows, "persistent_restart": restarted.get("review_reused") is True,
            "freshness_policy": "tick rejects future timestamps and reuses only before TTL; stale packets hold",
        },
        "wallet_policy": "Rabby only if a later payment is explicitly authorized; no wallet was accessed",
        "paid_capture_reuse": {
            "implementation": PAID_CAPTURE_IMPLEMENTATION, "single_payment_guard": PAID_CAPTURE_GUARD,
            "shared_hardened_implementation": PAID_CAPTURE_SHARED_IMPLEMENTATION,
            "regression_suite": PAID_CAPTURE_REGRESSION, "invoked": False,
            "reason": "unpaid preparation stops before any wallet or paid POST",
        },
        "safety": {"payment_headers_sent": False, "wallet_accessed": False,
                   "signature_created": False, "paid_post_made": False,
                   "automatic_retry": False, "security_clearance": False,
                   "mission_complete": False},
    }
    _write_json(output, "live-preparation-summary.json", summary)
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--base-url", default=DEFAULT_NODE)
    parser.add_argument("--reference-url", default=DEFAULT_REFERENCE_URL)
    parser.add_argument("--budget-micro", type=int, default=0)
    parser.add_argument("--ttl-seconds", type=int, default=300)
    args = parser.parse_args(argv)
    try:
        summary = prepare_live_task(output=args.out, base_url=args.base_url,
                                    reference_url=args.reference_url,
                                    budget_micro=args.budget_micro,
                                    ttl_seconds=args.ttl_seconds)
        print(json.dumps({"status": summary["status"], "task_id": summary["task_id"],
                          "intent": summary["intent"], "target": summary["target"],
                          "quote": summary["unpaid_quote"]["selected_offer"],
                          "heartbeat": summary["heartbeat"]}, sort_keys=True))
        return 0
    except (LivePreparationError, OSError, sqlite3.Error, KeyError, TypeError) as error:
        print(json.dumps({"status": "HOLD_UNPAID_PREPARATION", "reason": str(error)}, sort_keys=True))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
