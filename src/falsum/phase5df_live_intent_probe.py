from __future__ import annotations

import argparse
import hashlib
import json
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit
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

    count_rows = []
    if isinstance(body, dict) and isinstance(body.get("counts"), list):
        for item in body["counts"]:
            if not isinstance(item, dict):
                continue
            status_name = item.get("status")
            count = item.get("count")
            if isinstance(status_name, str) and isinstance(count, int) and not isinstance(count, bool):
                count_rows.append({
                    "status": status_name,
                    "reason": item.get("reason"),
                    "count": count,
                })

    def snapshot_summary(value: Any) -> dict[str, Any] | None:
        if not isinstance(value, dict):
            return None
        return {
            key: value.get(key)
            for key in ("corpus_version", "rows", "submitters", "activation_epoch")
            if key in value
        }

    snapshot = snapshot_summary(body.get("snapshot")) if isinstance(body, dict) else None
    active_snapshot = snapshot_summary(body.get("active_snapshot")) if isinstance(body, dict) else None
    snapshot_keys = ("corpus_version", "rows", "submitters", "activation_epoch")

    def snapshot_is_complete(value: dict[str, Any] | None) -> bool:
        if value is None or any(key not in value or value[key] is None for key in snapshot_keys):
            return False
        if not isinstance(value["corpus_version"], str) or not value["corpus_version"].strip():
            return False
        return all(
            isinstance(value[key], int) and not isinstance(value[key], bool) and value[key] >= 0
            for key in ("rows", "submitters", "activation_epoch")
        )

    if snapshot_is_complete(snapshot) and snapshot_is_complete(active_snapshot):
        latest_snapshot_is_active = all(
            snapshot[key] == active_snapshot[key] for key in snapshot_keys
        )
    else:
        latest_snapshot_is_active = None

    current_epoch = None
    if isinstance(body, dict):
        current_epoch = body.get("current_epoch", body.get("epoch"))

    return {
        "state": state,
        "http_status": response.get("http_status"),
        "body_sha256": response.get("body_sha256"),
        "intent_id": body.get("intent_id") if isinstance(body, dict) else None,
        "counts": count_rows,
        "by_state": counts,
        "total_rows_by_state_sum": sum(counts.values()) if counts else None,
        "submitters": body.get("submitters") if isinstance(body, dict) else None,
        "eligible_submitters": body.get("eligible_submitters") if isinstance(body, dict) else None,
        "min_submitters": body.get("min_submitters") if isinstance(body, dict) else None,
        "snapshot": snapshot,
        "active_snapshot": active_snapshot,
        "latest_snapshot_is_active": latest_snapshot_is_active,
        "current_epoch": current_epoch,
        "error": response.get("error"),
    }


def _public_token(value: Any) -> str | None:
    """Keep public enum-like metadata bounded and free of arbitrary endpoint or secret text."""
    if (
        not isinstance(value, str)
        or not value
        or len(value) > 64
        or not value.isascii()
        or any(not (character.isalnum() or character in "._-") for character in value)
    ):
        return None
    return value


def _evaluation_summary(value: Any) -> dict[str, Any] | None:
    """Expose only the public evaluator route fields; never infer a specific adapter identity."""
    if not isinstance(value, dict):
        return None
    kind = _public_token(value.get("kind"))
    via = _public_token(value.get("via"))
    bootstrap = value.get("bootstrap_evaluator")
    if not isinstance(bootstrap, bool):
        bootstrap = None
    route_state = (
        "ADAPTER_BACKED" if via == "adapter"
        else "GENERIC_EVALUATOR" if via == "generic"
        else "UNCLASSIFIED"
    )
    return {
        "kind": kind,
        "via": via,
        "bootstrap_evaluator": bootstrap,
        "route_state": route_state,
    }


def _lifecycle_summary(value: Any) -> dict[str, Any] | None:
    """Expose bounded public lifecycle metadata without copying arbitrary detail payloads."""
    if not isinstance(value, dict):
        return None
    state = _public_token(value.get("state"))
    since = value.get("since")
    if not isinstance(since, str) or len(since) > 64 or not since.isascii():
        since = None
    raw_reasons = value.get("reasons")
    reasons = []
    if isinstance(raw_reasons, list):
        for reason in raw_reasons[:8]:
            if isinstance(reason, str):
                normalized = " ".join(reason.split())
                if normalized:
                    reasons.append(normalized[:200])
    return {"state": state, "since": since, "reasons": reasons}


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
            "evaluation": _evaluation_summary(body.get("evaluation")),
            "lifecycle": _lifecycle_summary(body.get("lifecycle")),
        }

    return {
        "state": state,
        "returned_intent_name": None,
        "identity_matches": False,
        "intent_class": None,
        "request_params": None,
        "response_fields": None,
        "onchain": None,
        "evaluation": None,
        "lifecycle": None,
    }


EXTERNAL_EVALPOOL_VALIDATOR = (
    "https://github.com/lexuantamle8-tech/telegraph-defi-eval-pack/blob/main/submit_evalpool.mjs"
)
EXTERNAL_EVALPOOL_README = (
    "https://github.com/lexuantamle8-tech/telegraph-defi-eval-pack/blob/main/README.md"
)
REJECTED_SOURCE_KINDS = {"llm", "synthetic", "generated", "model"}


def audit_evalpool_material(packet: Any, jsonl_text: str) -> dict[str, Any]:
    """Audit a real local candidate packet against a public third-party check-only contract.

    This is not an official Anjoman validator and never submits or signs material.
    """
    expected_intent = packet.get("intent") if isinstance(packet, dict) else None
    parsed_rows = []
    parse_error_lines = []
    for line_number, line in enumerate(jsonl_text.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            parse_error_lines.append(line_number)
            continue
        if not isinstance(row, dict):
            parse_error_lines.append(line_number)
            continue
        parsed_rows.append((line_number, row))

    counts = {
        "missing_prompt_or_chosen": [],
        "invalid_preference_pair": [],
        "intent_mismatch": [],
        "invalid_provenance_url": [],
        "rejected_source_kind": [],
        "nonhuman_source_kind": [],
        "duplicate_normalized_prompt": [],
    }
    source_kinds: dict[str, int] = {}
    label_kinds: dict[str, int] = {}
    intent_ids: dict[str, int] = {}
    seen_prompts: set[str] = set()

    for line_number, row in parsed_rows:
        prompt = row.get("prompt")
        chosen = row.get("chosen")
        rejected = row.get("rejected")
        if not isinstance(prompt, str) or not prompt.strip() or not isinstance(chosen, str) or not chosen.strip():
            counts["missing_prompt_or_chosen"].append(line_number)

        label_kind = row.get("label_kind") or "preference_pair"
        label_kinds[label_kind if isinstance(label_kind, str) else "<invalid>"] = (
            label_kinds.get(label_kind if isinstance(label_kind, str) else "<invalid>", 0) + 1
        )
        if label_kind == "preference_pair" and (
            not isinstance(rejected, str) or not rejected.strip() or rejected == chosen
        ):
            counts["invalid_preference_pair"].append(line_number)

        row_intent = row.get("intent_id")
        if isinstance(row_intent, str):
            intent_ids[row_intent] = intent_ids.get(row_intent, 0) + 1
            if expected_intent and row_intent != expected_intent:
                counts["intent_mismatch"].append(line_number)

        normalized = (
            unicodedata.normalize("NFC", prompt)
            if isinstance(prompt, str)
            else ""
        )
        normalized = " ".join(normalized.split())
        if normalized:
            if normalized in seen_prompts:
                counts["duplicate_normalized_prompt"].append(line_number)
            seen_prompts.add(normalized)

        provenance = row.get("provenance")
        provenance = provenance if isinstance(provenance, dict) else {}
        source_url = provenance.get("source_url")
        valid_url = False
        if isinstance(source_url, str):
            try:
                parsed_url = urlsplit(source_url)
                valid_url = parsed_url.scheme in ("http", "https") and bool(parsed_url.netloc)
            except ValueError:
                valid_url = False
        if not valid_url:
            counts["invalid_provenance_url"].append(line_number)

        source_kind = provenance.get("source_kind")
        source_kind = source_kind.casefold() if isinstance(source_kind, str) else "<missing>"
        source_kinds[source_kind] = source_kinds.get(source_kind, 0) + 1
        if source_kind in REJECTED_SOURCE_KINDS:
            counts["rejected_source_kind"].append(line_number)
        if source_kind != "human":
            counts["nonhuman_source_kind"].append(line_number)

    row_count = len(parsed_rows)
    all_external_checks_clear = not parse_error_lines and not any(
        counts[key]
        for key in (
            "missing_prompt_or_chosen",
            "invalid_preference_pair",
            "intent_mismatch",
            "invalid_provenance_url",
            "rejected_source_kind",
            "duplicate_normalized_prompt",
        )
    )
    packet_flags_ready = (
        isinstance(packet, dict)
        and packet.get("network_eligibility") is True
        and packet.get("human_adjudication") is True
        and row_count == packet.get("candidate_pair_count")
        and not counts["nonhuman_source_kind"]
    )
    reasons = []
    if parse_error_lines:
        reasons.append(f"{len(parse_error_lines)} malformed/non-object JSONL rows")
    for rule, lines in counts.items():
        if lines:
            reasons.append(f"{len(lines)} row(s) fail {rule}")
    if isinstance(packet, dict) and packet.get("network_eligibility") is not True:
        reasons.append("packet explicitly sets network_eligibility=false")
    if isinstance(packet, dict) and packet.get("human_adjudication") is not True:
        reasons.append("packet explicitly sets human_adjudication=false")
    if row_count != (packet.get("candidate_pair_count") if isinstance(packet, dict) else None):
        reasons.append("packet candidate_pair_count does not match parsed JSONL row count")

    return {
        "audit": "third-party evalpool check-only compatibility; not official Anjoman validation",
        "external_validator_source": EXTERNAL_EVALPOOL_VALIDATOR,
        "external_validator_readme": EXTERNAL_EVALPOOL_README,
        "intent": expected_intent,
        "packet_status": packet.get("status") if isinstance(packet, dict) else None,
        "submission_state": packet.get("submission_state") if isinstance(packet, dict) else None,
        "candidate_pair_count": packet.get("candidate_pair_count") if isinstance(packet, dict) else None,
        "parsed_jsonl_rows": row_count,
        "parse_error_lines": parse_error_lines,
        "source_kind_counts": source_kinds,
        "label_kind_counts": label_kinds,
        "intent_id_counts": intent_ids,
        "unique_normalized_prompts": len(seen_prompts),
        "rule_failures_by_line": counts,
        "third_party_validator_compatible": all_external_checks_clear,
        "third_party_source_kind_filter_counts": {
            "rejected_by_published_filter": sum(
                count for source_kind, count in source_kinds.items()
                if source_kind in REJECTED_SOURCE_KINDS
            ),
            "not_rejected_by_filter_not_attested": sum(
                count for source_kind, count in source_kinds.items()
                if source_kind != "<missing>" and source_kind not in REJECTED_SOURCE_KINDS
            ),
            "missing": source_kinds.get("<missing>", 0),
        },
        "packet_flags_ready": packet_flags_ready,
        "submission_ready": all_external_checks_clear and packet_flags_ready,
        "decision": (
            "READY_FOR_OWNER_REVIEW_ONLY"
            if all_external_checks_clear and packet_flags_ready
            else "BLOCKED_NOT_SUBMISSION_READY"
        ),
        "reasons": reasons,
        "safety": {
            "network_write_performed": False,
            "wallet_created_or_read": False,
            "signature_created": False,
            "paid_request_made": False,
            "evaluation_rows_uploaded": False,
            "prompt_or_answer_text_in_report": False,
        },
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
            "evaluator_routes": [
                {
                    "intent_name": item["intent_name"],
                    "evaluation": item["schema"]["evaluation"],
                    "lifecycle": item["schema"]["lifecycle"],
                }
                for item in candidates
            ],
            "pool_status_snapshots": [
                {
                    "intent_name": item["intent_name"],
                    "state": item["pool_status"]["state"],
                    "by_state": item["pool_status"]["by_state"],
                    "total_rows_by_state_sum": item["pool_status"]["total_rows_by_state_sum"],
                    "submitters": item["pool_status"]["submitters"],
                    "eligible_submitters": item["pool_status"]["eligible_submitters"],
                    "min_submitters": item["pool_status"]["min_submitters"],
                    "snapshot": item["pool_status"]["snapshot"],
                    "active_snapshot": item["pool_status"]["active_snapshot"],
                    "latest_snapshot_is_active": item["pool_status"]["latest_snapshot_is_active"],
                    "current_epoch": item["pool_status"]["current_epoch"],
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
    parser.add_argument("--packet", type=Path)
    parser.add_argument("--jsonl", type=Path)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    if args.timeout <= 0 or args.max_intents < 1:
        parser.error("--timeout must be positive and --max-intents must be at least 1")

    if bool(args.packet) != bool(args.jsonl):
        parser.error("--packet and --jsonl must be supplied together")

    report = probe_node(
        base_url=args.base_url,
        timeout=args.timeout,
        max_intents=args.max_intents,
    )
    if args.packet and args.jsonl:
        packet = json.loads(args.packet.read_text(encoding="utf-8"))
        jsonl_text = args.jsonl.read_text(encoding="utf-8")
        report["material_compatibility"] = audit_evalpool_material(packet, jsonl_text)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    console_summary = {"live_node": report["summary"]}
    if "material_compatibility" in report:
        console_summary["material_compatibility"] = {
            key: report["material_compatibility"][key]
            for key in (
                "intent",
                "parsed_jsonl_rows",
                "source_kind_counts",
                "third_party_validator_compatible",
                "third_party_source_kind_filter_counts",
                "packet_flags_ready",
                "submission_ready",
                "decision",
                "reasons",
            )
        }
    print(json.dumps(console_summary, indent=2, sort_keys=True))
    print(f"Report: {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
