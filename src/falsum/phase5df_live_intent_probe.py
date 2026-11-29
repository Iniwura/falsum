from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

DEFAULT_NODE = "https://devnode.telegraphprotocol.com"
MISSION_FAMILIES = (
    "SMART_CONTRACT_AUDIT",
    "WASH_TRADING_DETECTION",
    "ONCHAIN_METRIC_VERIFY",
    "EVENT_OUTCOME_RESOLUTION",
    "CRYPTO_TRANSFER_VERIFY",
    "VULNERABILITY_TRIAGE",
    "SECURITY_REVIEW",
    "CODE_PATCH_VERIFY",
)
MAX_RESPONSE_BYTES = 2_000_000
SAFE_MINER_FIELDS = ("id", "miner_id", "name", "status", "active", "available")


def fetch_json(url: str, timeout: float = 20.0) -> dict[str, Any]:
    """Read one public JSON endpoint without credentials or payment headers."""
    request = Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "FALSUM-phase5df-read-only-intent-probe/1.0",
        },
        method="GET",
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            raw = response.read(MAX_RESPONSE_BYTES + 1)
            status = response.status
            headers = response.headers
    except HTTPError as exc:
        raw = exc.read(MAX_RESPONSE_BYTES + 1)
        status = exc.code
        headers = exc.headers
    except (URLError, TimeoutError, OSError) as exc:
        return {
            "http_status": None,
            "body_bytes": 0,
            "body_sha256": None,
            "headers": {},
            "json": None,
            "body_excerpt": None,
            "error": f"{type(exc).__name__}: {exc}",
        }

    if len(raw) > MAX_RESPONSE_BYTES:
        return {
            "http_status": status,
            "body_bytes": len(raw),
            "body_sha256": hashlib.sha256(raw).hexdigest(),
            "headers": {},
            "json": None,
            "body_excerpt": None,
            "error": f"response exceeded {MAX_RESPONSE_BYTES} bytes",
        }

    try:
        parsed = json.loads(raw.decode("utf-8"))
        excerpt = None
        parse_error = None
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        parsed = None
        excerpt = raw.decode("utf-8", errors="replace")[:500]
        parse_error = f"{type(exc).__name__}: {exc}"

    selected_headers = {}
    if headers is not None:
        for key in ("Content-Type", "Date", "ETag", "Last-Modified"):
            value = headers.get(key)
            if value:
                selected_headers[key.lower().replace("-", "_")] = value

    return {
        "http_status": status,
        "body_bytes": len(raw),
        "body_sha256": hashlib.sha256(raw).hexdigest(),
        "headers": selected_headers,
        "json": parsed,
        "body_excerpt": excerpt,
        "error": parse_error,
    }


def select_mission_intents(catalogue: Any) -> list[dict[str, Any]]:
    """Select exact names returned by the node; never synthesize a suffix."""
    if not isinstance(catalogue, dict):
        return []
    entries = catalogue.get("intents")
    if not isinstance(entries, list):
        return []

    selected: list[dict[str, Any]] = []
    seen: set[str] = set()
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        name = entry.get("intent_name")
        if entry.get("canonical") is not True:
            continue
        if not isinstance(name, str) or not name:
            continue
        if any(name == family or name.startswith(family + "_") for family in MISSION_FAMILIES):
            if name not in seen:
                selected.append(entry)
                seen.add(name)
    return selected


def _extract_list(payload: Any, keys: tuple[str, ...]) -> list[Any] | None:
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        for key in keys:
            value = payload.get(key)
            if isinstance(value, list):
                return value
    return None


def _miner_summary(response: dict[str, Any]) -> dict[str, Any]:
    payload = response.get("json")
    miners = _extract_list(payload, ("miners", "items", "data"))
    summaries = []
    if miners is not None:
        for item in miners:
            if not isinstance(item, dict):
                continue
            summaries.append({key: item[key] for key in SAFE_MINER_FIELDS if key in item})
    return {
        "http_status": response.get("http_status"),
        "body_sha256": response.get("body_sha256"),
        "listed_count": len(miners) if miners is not None else None,
        "entries": summaries,
        "error": response.get("error"),
    }


def _pool_status_summary(name: str, response: dict[str, Any]) -> dict[str, Any]:
    payload = response.get("json")
    if response.get("http_status") != 200:
        state = "HTTP_UNAVAILABLE"
        body = None
    elif not isinstance(payload, dict):
        state = "STATUS_NOT_OBJECT"
        body = None
    else:
        body = payload
        returned_name = body.get("intent_id")
        state = "READABLE" if returned_name == name else "INTENT_IDENTITY_UNCONFIRMED"

    counts_source = None
    if isinstance(body, dict):
        counts_source = body.get("by_state")
        if not isinstance(counts_source, dict):
            counts_source = body.get("state_counts")
    counts = {}
    if isinstance(counts_source, dict):
        counts = {
            str(key): value
            for key, value in counts_source.items()
            if isinstance(value, int) and not isinstance(value, bool) and value >= 0
        }

    return {
        "state": state,
        "http_status": response.get("http_status"),
        "body_sha256": response.get("body_sha256"),
        "intent_id": body.get("intent_id") if isinstance(body, dict) else None,
        "by_state": counts,
        "total_rows_by_state_sum": sum(counts.values()) if counts else None,
        "submitters": body.get("submitters") if isinstance(body, dict) else None,
        "eligible_submitters": body.get("eligible_submitters") if isinstance(body, dict) else None,
        "epoch": body.get("epoch") if isinstance(body, dict) else None,
        "error": response.get("error"),
    }


def _schema_summary(name: str, response: dict[str, Any]) -> dict[str, Any]:
    body = response.get("json")
    if response.get("http_status") != 200:
        state = "HTTP_UNAVAILABLE"
    elif not isinstance(body, dict):
        state = "DETAIL_NOT_OBJECT"
    else:
        returned_name = body.get("intent_name")
        request_schema = body.get("request")
        response_schema = body.get("response")
        params = request_schema.get("params") if isinstance(request_schema, dict) else None
        fields = response_schema.get("fields") if isinstance(response_schema, dict) else None
        identity_matches = returned_name == name
        params_present = isinstance(params, list) and bool(params)
        fields_present = isinstance(fields, list) and bool(fields)
        if not identity_matches:
            state = "INTENT_IDENTITY_MISMATCH"
        elif not params_present or not fields_present:
            state = "SCHEMA_INCOMPLETE"
        else:
            state = "SCHEMA_COMPLETE"

        return {
            "state": state,
            "returned_intent_name": returned_name,
            "identity_matches": identity_matches,
            "intent_class": body.get("class"),
            "request_params": params if params_present else None,
            "response_fields": fields if fields_present else None,
            "onchain": body.get("onchain"),
        }

    return {
        "state": state,
        "returned_intent_name": None,
        "identity_matches": False,
        "intent_class": None,
        "request_params": None,
        "response_fields": None,
        "onchain": None,
    }


def probe_node(
    fetcher: Callable[..., dict[str, Any]] = fetch_json,
    base_url: str = DEFAULT_NODE,
    timeout: float = 20.0,
    max_intents: int = 24,
) -> dict[str, Any]:
    base = base_url.rstrip("/")
    catalogue_url = base + "/engine/v1/intents"
    catalogue_response = fetcher(catalogue_url, timeout=timeout)
    catalogue = catalogue_response.get("json")
    selected = select_mission_intents(catalogue)
    truncated = len(selected) > max_intents
    selected = selected[:max_intents]

    candidates: list[dict[str, Any]] = []
    for entry in selected:
        name = entry["intent_name"]
        encoded_name = quote(name, safe="")
        detail_url = base + "/engine/v1/intents/" + encoded_name
        miners_url = detail_url + "/miners"
        pool_url = base + "/api/evalpool/status?intent_id=" + encoded_name
        detail = fetcher(detail_url, timeout=timeout)
        miners = fetcher(miners_url, timeout=timeout)
        pool = fetcher(pool_url, timeout=timeout)
        listed_count = entry.get("miner_count")
        if not isinstance(listed_count, int) or isinstance(listed_count, bool):
            listed_count = None
        miner_data = _miner_summary(miners)
        schema = _schema_summary(name, detail)
        candidates.append(
            {
                "intent_name": name,
                "catalogue_entry": {
                    "description": entry.get("description"),
                    "canonical": entry.get("canonical"),
                    "miner_count": listed_count,
                },
                "detail_response": {
                    "http_status": detail.get("http_status"),
                    "body_sha256": detail.get("body_sha256"),
                    "error": detail.get("error"),
                    "json": detail.get("json"),
                    "body_excerpt": detail.get("body_excerpt"),
                },
                "schema": schema,
                "miners": miner_data,
                "pool_status": _pool_status_summary(name, pool),
            }
        )

    complete = [
        item["intent_name"]
        for item in candidates
        if item["schema"]["state"] == "SCHEMA_COMPLETE"
    ]
    available = [
        item["intent_name"]
        for item in candidates
        if (
            (item["catalogue_entry"]["miner_count"] or 0) > 0
            or (item["miners"]["listed_count"] or 0) > 0
        )
    ]
    triage = next(
        (item for item in candidates if item["intent_name"] == "VULNERABILITY_TRIAGE_GENERAL"),
        None,
    )

    if catalogue_response.get("http_status") != 200:
        status = "CATALOGUE_UNAVAILABLE"
    elif not isinstance(catalogue, dict) or not isinstance(catalogue.get("intents"), list):
        status = "CATALOGUE_SHAPE_UNRECOGNIZED"
    elif not candidates:
        status = "NO_MISSION_INTENTS_PUBLISHED"
    elif truncated:
        status = "CANDIDATE_LIMIT_REACHED"
    elif len(complete) == len(candidates):
        status = "SCHEMA_READBACK_COMPLETE"
    else:
        status = "SCHEMA_READBACK_INCOMPLETE"

    return {
        "probe": "FALSUM Phase 5DF live Telegraph Intent readback",
        "checked_at_utc": datetime.now(timezone.utc).isoformat(),
        "node_base_url": base,
        "mission_reference": "https://github.com/telegraphprotocol/bounties/issues/202",
        "families_from_mission": list(MISSION_FAMILIES),
        "catalogue": {
            "url": catalogue_url,
            "http_status": catalogue_response.get("http_status"),
            "body_sha256": catalogue_response.get("body_sha256"),
            "error": catalogue_response.get("error"),
            "total_intents": (
                len(catalogue["intents"])
                if isinstance(catalogue, dict) and isinstance(catalogue.get("intents"), list)
                else None
            ),
            "matching_intents": [item["intent_name"] for item in selected],
            "candidate_limit_reached": truncated,
        },
        "candidate_intents": candidates,
        "summary": {
            "status": status,
            "mission_intent_count": len(candidates),
            "schema_complete_count": len(complete),
            "schema_complete_intents": complete,
            "catalogue_or_miner_listed_provider_intents": available,
            "pool_status_snapshots": [
                {
                    "intent_name": item["intent_name"],
                    "state": item["pool_status"]["state"],
                    "by_state": item["pool_status"]["by_state"],
                    "total_rows_by_state_sum": item["pool_status"]["total_rows_by_state_sum"],
                    "submitters": item["pool_status"]["submitters"],
                    "eligible_submitters": item["pool_status"]["eligible_submitters"],
                    "epoch": item["pool_status"]["epoch"],
                }
                for item in candidates
            ],
            "triage_general_listed": triage is not None,
            "triage_general_schema_state": triage["schema"]["state"] if triage else None,
            "triage_general_catalogue_miner_count": (
                triage["catalogue_entry"]["miner_count"] if triage else None
            ),
            "triage_general_miners_endpoint_count": (
                triage["miners"]["listed_count"] if triage else None
            ),
            "triage_general_schema_and_provider_present": bool(
                triage
                and triage["schema"]["state"] == "SCHEMA_COMPLETE"
                and (
                    (triage["catalogue_entry"]["miner_count"] or 0) > 0
                    or (triage["miners"]["listed_count"] or 0) > 0
                )
            ),
        },
        "safety": {
            "http_method": "GET only",
            "payment_headers_sent": False,
            "ask_endpoint_called": False,
            "wallet_or_signature_action": False,
            "credentials_used": False,
            "third_party_code_executed": False,
        },
        "interpretation": (
            "This is a live schema and published-provider readback only. A listed schema or "
            "miner count does not prove provider quality, mission completion, evaluation-material "
            "acceptance, ranking use, or adoption. Do not author or relabel triage material until "
            "the exact live Intent contract and source-licensed reference data are independently "
            "checked."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default=DEFAULT_NODE)
    parser.add_argument("--timeout", type=float, default=20.0)
    parser.add_argument("--max-intents", type=int, default=24)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    if args.timeout <= 0 or args.max_intents < 1:
        parser.error("--timeout must be positive and --max-intents must be at least 1")

    report = probe_node(
        base_url=args.base_url,
        timeout=args.timeout,
        max_intents=args.max_intents,
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report["summary"], indent=2, sort_keys=True))
    print(f"Report: {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
