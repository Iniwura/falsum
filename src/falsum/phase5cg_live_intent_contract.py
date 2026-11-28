"""Read-only live contract audit for Telegraph SECURITY_REVIEW_GENERAL.

Compares the public Intent schema class with the node's current scorer resolver.
It never submits, signs, pays, registers, or writes to Telegraph.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

INTENT_NAME = "SECURITY_REVIEW_GENERAL"
INTENT_URL = f"https://devnode.telegraphprotocol.com/engine/v1/intents/{INTENT_NAME}"
SCORER_URL = f"https://devnode.telegraphprotocol.com/api/wasm?resolve={INTENT_NAME}"
FAMILY_NAME = "SECURITY_REVIEW"
FAMILY_MODULE_URL = f"https://devnode.telegraphprotocol.com/api/wasm?intent={FAMILY_NAME}"
MAX_RESPONSE_BYTES = 4 * 1024 * 1024
TIMEOUT_SECONDS = 20
STATUS = "PHASE5CG_LIVE_INTENT_CONTRACT"


class IntentContractError(ValueError):
    """Raised when a public node contract response is not trustworthy."""


def need(condition: bool, message: str) -> None:
    if not condition:
        raise IntentContractError(message)


def _unique_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    output: dict[str, object] = {}
    for key, value in pairs:
        need(key not in output, "duplicate JSON key")
        output[key] = value
    return output


def _json_object(raw: bytes, label: str) -> dict[str, Any]:
    need(isinstance(raw, bytes) and 0 < len(raw) <= MAX_RESPONSE_BYTES,
         f"{label} response is empty or exceeds the byte cap")
    try:
        value = json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=_unique_pairs)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise IntentContractError(f"{label} response is not strict UTF-8 JSON") from exc
    need(isinstance(value, dict), f"{label} response must be an object")
    return value


# Only schema semantics needed to validate a future adapter are retained. Descriptions,
# examples, defaults and arbitrary server metadata are deliberately excluded.
_SCHEMA_KEYS = {
    "name", "type", "required", "enum", "enum_values", "values", "options", "choices",
    "items", "item_type", "item_schema", "element_type", "fields", "properties",
    "nullable", "format", "minimum", "maximum", "minItems", "maxItems",
    "additionalProperties",
}
_MAX_SCHEMA_DEPTH = 6
_MAX_SCHEMA_ITEMS = 32


def _safe_schema_value(value: object, depth: int = 0) -> Any:
    if depth > _MAX_SCHEMA_DEPTH:
        return {"truncated": True}
    if value is None or isinstance(value, (bool, int, float)):
        return value
    if isinstance(value, str):
        return value[:80]
    if isinstance(value, list):
        return [_safe_schema_value(item, depth + 1) for item in value[:_MAX_SCHEMA_ITEMS]]
    if isinstance(value, dict):
        output: dict[str, Any] = {}
        for key in sorted(value):
            if key == "properties" and isinstance(value[key], dict):
                output[key] = {
                    str(name)[:80]: _safe_schema_value(spec, depth + 1)
                    for name, spec in list(value[key].items())[:_MAX_SCHEMA_ITEMS]
                }
            elif key in _SCHEMA_KEYS:
                output[key] = _safe_schema_value(value[key], depth + 1)
        return output
    return {"unsupported_type": type(value).__name__}


def _field_descriptors(value: object, field: str) -> list[dict[str, Any]]:
    if value is None:
        return []
    descriptors: list[dict[str, Any]] = []
    if isinstance(value, list):
        source = []
        for index, item in enumerate(value):
            need(isinstance(item, dict), f"{field}[{index}] must be an object")
            source.append((item.get("name"), item))
    elif isinstance(value, dict):
        source = list(value.items())
    else:
        raise IntentContractError(f"{field} must be a list, object, or null")

    seen: set[str] = set()
    for index, (raw_name, raw_spec) in enumerate(source):
        need(isinstance(raw_name, str) and raw_name and len(raw_name) <= 120,
             f"{field}[{index}].name is missing or invalid")
        need(raw_name not in seen, f"{field} contains duplicate field name {raw_name!r}")
        seen.add(raw_name)
        descriptor: dict[str, Any] = {"name": raw_name}
        if isinstance(raw_spec, dict):
            for key in sorted(_SCHEMA_KEYS):
                if key in raw_spec:
                    descriptor[key] = _safe_schema_value(raw_spec[key])
        elif isinstance(raw_spec, str):
            descriptor["type"] = raw_spec[:80]
        elif raw_spec is not None:
            descriptor["descriptor_shape"] = _shape(raw_spec)
        descriptors.append(descriptor)
    return descriptors


def _field_names(value: object, field: str) -> list[str]:
    return [item["name"] for item in _field_descriptors(value, field)]


def _nested_schema_fields(value: object, field: str) -> list[dict[str, Any]]:
    if value is None:
        return []
    if not isinstance(value, dict):
        raise IntentContractError(f"{field} must be an object or null")
    for key in ("fields", "params", "properties"):
        if key in value:
            return _field_descriptors(value[key], f"{field}.{key}")
    return []


def parse_intent(raw: bytes) -> dict[str, Any]:
    payload = _json_object(raw, "intent")
    need(payload.get("intent_name") == INTENT_NAME, "intent response name does not match")
    intent_class = payload.get("class")
    need(intent_class in {"deterministic", "hybrid", "judgment"},
         "intent class is missing or unsupported")
    miner_count = payload.get("miner_count")
    need(miner_count is None or (
        isinstance(miner_count, int) and not isinstance(miner_count, bool) and miner_count >= 0
    ), "miner_count must be a non-negative integer or null")
    family = payload.get("family")
    need(family is None or isinstance(family, str), "family must be a string or null")
    adapter_registration = payload.get("adapter_registration")
    adapter_registered = (
        adapter_registration.get("registered")
        if isinstance(adapter_registration, dict) else None
    )
    need(adapter_registered is None or isinstance(adapter_registered, bool),
         "adapter_registration.registered must be a boolean or absent")
    adapter_fields: dict[str, Any] = {}
    for field in ("module", "register_on", "serves_intent", "tested_as"):
        value = adapter_registration.get(field) if isinstance(adapter_registration, dict) else None
        adapter_fields[field] = _safe_config_value(value)

    request_schema = payload.get("request")
    response_schema = payload.get("response")
    need(request_schema is None or isinstance(request_schema, dict),
         "request schema must be an object or null")
    need(response_schema is None or isinstance(response_schema, dict),
         "response schema must be an object or null")
    request_param_schema = _field_descriptors(
        request_schema.get("params") if request_schema else None,
        "request.params",
    )
    response_field_schema = _field_descriptors(
        response_schema.get("fields") if response_schema else None,
        "response.fields",
    )
    request_params = [item["name"] for item in request_param_schema]
    response_fields = [item["name"] for item in response_field_schema]
    onchain_schema = payload.get("onchain")
    need(onchain_schema is None or isinstance(onchain_schema, dict),
         "onchain schema must be an object or null")
    onchain_request = onchain_schema.get("request") if onchain_schema else None
    onchain_response = onchain_schema.get("response") if onchain_schema else None
    need(onchain_request is None or isinstance(onchain_request, dict),
         "onchain request schema must be an object or null")
    need(onchain_response is None or isinstance(onchain_response, dict),
         "onchain response schema must be an object or null")
    onchain_request_fields = _nested_schema_fields(onchain_request, "onchain.request")
    onchain_response_fields = _nested_schema_fields(onchain_response, "onchain.response")
    schema_material = {
        "request": request_schema,
        "response": response_schema,
        "onchain": onchain_schema,
    }
    schema_bytes = json.dumps(
        schema_material, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return {
        "intent_name": INTENT_NAME,
        "class": intent_class,
        "family": family,
        "miner_count": miner_count,
        "adapter_registration_registered": adapter_registered,
        "adapter_registration_fields": adapter_fields,
        "adapter_registration_shape": _shape(adapter_registration),
        "lifecycle_shape": _shape(payload.get("lifecycle")),
        "request_schema_present": request_schema is not None,
        "request_param_names": request_params,
        "request_param_schema": request_param_schema,
        "response_schema_present": response_schema is not None,
        "response_field_names": response_fields,
        "response_field_schema": response_field_schema,
        "onchain_schema_present": onchain_schema is not None,
        "onchain_request_shape": _shape(onchain_request),
        "onchain_response_shape": _shape(onchain_response),
        "onchain_request_field_schema": onchain_request_fields,
        "onchain_response_field_schema": onchain_response_fields,
        "schema_sha256": hashlib.sha256(schema_bytes).hexdigest(),
        "top_level_keys": sorted(payload),
    }


def _shape(value: object) -> dict[str, Any]:
    if isinstance(value, dict):
        return {"type": "object", "keys": sorted(str(key) for key in value)}
    if isinstance(value, list):
        first = value[0] if value else None
        return {
            "type": "array",
            "length": len(value),
            "item_type": type(first).__name__ if first is not None else None,
            "item_keys": sorted(str(key) for key in first) if isinstance(first, dict) else [],
        }
    return {"type": type(value).__name__ if value is not None else "null"}


def _safe_config_value(value: object) -> Any:
    if value is None or isinstance(value, str):
        return value
    if isinstance(value, list) and all(isinstance(item, str) for item in value):
        return value
    return _shape(value)


def parse_scorer(raw: bytes) -> dict[str, Any]:
    payload = _json_object(raw, "scorer resolver")
    resolve = payload.get("resolve")
    intents = payload.get("intents")
    candidate = resolve if isinstance(resolve, dict) else None
    if candidate is None and isinstance(intents, list):
        matches = [
            item for item in intents
            if isinstance(item, dict) and (
                item.get("intent_name") == INTENT_NAME or item.get("name") == INTENT_NAME
            )
        ]
        if len(matches) == 1:
            candidate = matches[0]
    candidate = candidate or payload

    scorer = candidate.get("scorer")
    served_by = candidate.get("served_by")
    resolver_class = candidate.get("class")
    resolved_intent = candidate.get("intent")
    generic_fallback = candidate.get("generic_fallback")
    need(scorer is None or isinstance(scorer, str),
         "resolved scorer must be a string or null")
    need(served_by is None or isinstance(served_by, str),
         "served_by must be a string or null")
    need(resolver_class is None or isinstance(resolver_class, str),
         "resolver class must be a string or null")
    need(resolved_intent is None or isinstance(resolved_intent, str),
         "resolved intent must be a string or null")
    inherited = candidate.get("inherited")
    routed = candidate.get("routed")
    need(inherited is None or isinstance(inherited, bool),
         "inherited must be a boolean or null")
    need(routed is None or isinstance(routed, bool),
         "routed must be a boolean or null")
    need(generic_fallback is None or isinstance(generic_fallback, bool),
         "generic_fallback must be a boolean or null")
    return {
        "scorer": scorer,
        "served_by": served_by,
        "resolver_class": resolver_class,
        "resolved_intent": resolved_intent,
        "generic_fallback": generic_fallback,
        "inherited": inherited,
        "routed": routed,
        "top_level_keys": sorted(payload),
        "resolver_shape": {
            "resolve": _shape(resolve),
            "intents": _shape(intents),
            "selected_entry_keys": sorted(candidate),
        },
        "response_sha256": hashlib.sha256(raw).hexdigest(),
    }


def parse_family_module(raw: bytes) -> dict[str, Any]:
    payload = _json_object(raw, "family module")
    intents = payload.get("intents")
    family_entry = intents.get(FAMILY_NAME) if isinstance(intents, dict) else None
    if family_entry is None and payload.get("intent") == FAMILY_NAME:
        family_entry = payload
    need(family_entry is None or isinstance(family_entry, dict),
         "SECURITY_REVIEW family entry must be an object or absent")
    if family_entry is None:
        return {
            "family": FAMILY_NAME,
            "family_entry_present": False,
            "champion": None,
            "entry_count": 0,
            "entries": [],
            "top_level_keys": sorted(payload),
            "response_sha256": hashlib.sha256(raw).hexdigest(),
        }
    champion_raw = family_entry.get("champion")
    need(champion_raw is None or isinstance(champion_raw, dict),
         "family champion must be an object or null")
    champion = None
    if champion_raw is not None:
        registration_id = champion_raw.get("registration_id")
        eval_score = champion_raw.get("eval_score")
        need(registration_id is None or (
            isinstance(registration_id, int) and not isinstance(registration_id, bool)
            and registration_id >= 0
        ), "champion registration_id must be a non-negative integer or null")
        need(eval_score is None or (
            isinstance(eval_score, (int, float)) and not isinstance(eval_score, bool)
            and math.isfinite(eval_score) and 0 <= eval_score <= 1
        ), "champion eval_score must be between zero and one or null")
        champion = {"registration_id": registration_id, "eval_score": eval_score}
    entries_raw = family_entry.get("entries", [])
    need(isinstance(entries_raw, list), "family entries must be an array")
    entries: list[dict[str, Any]] = []
    for index, entry in enumerate(entries_raw):
        need(isinstance(entry, dict), f"family entries[{index}] must be an object")
        registration_id = entry.get("registration_id")
        need(registration_id is None or (
            isinstance(registration_id, int) and not isinstance(registration_id, bool)
            and registration_id >= 0
        ), f"family entries[{index}].registration_id must be a non-negative integer or null")
        status = entry.get("activation_status")
        stage = entry.get("stage")
        adapter_class = entry.get("class")
        eval_score = entry.get("eval_score")
        rejection_reason = entry.get("rejection_reason")
        need(status is None or isinstance(status, str), "activation_status must be a string or null")
        need(stage is None or isinstance(stage, str), "stage must be a string or null")
        need(adapter_class is None or isinstance(adapter_class, str), "class must be a string or null")
        need(eval_score is None or (
            isinstance(eval_score, (int, float)) and not isinstance(eval_score, bool)
            and math.isfinite(eval_score) and 0 <= eval_score <= 1
        ), "entry eval_score must be between zero and one or null")
        need(rejection_reason is None or isinstance(rejection_reason, str),
             "rejection_reason must be a string or null")
        entries.append({
            "registration_id": registration_id,
            "activation_status": status,
            "stage": stage,
            "class": adapter_class,
            "eval_score": eval_score,
            "rejection_reason": rejection_reason[:300] if rejection_reason else None,
        })
    return {
        "family": FAMILY_NAME,
        "family_entry_present": True,
        "champion": champion,
        "entry_count": len(entries),
        "entries": entries,
        "top_level_keys": sorted(payload),
        "response_sha256": hashlib.sha256(raw).hexdigest(),
    }


def build_report(
    intent_raw: bytes,
    scorer_raw: bytes,
    family_module_raw: bytes = b'{"intent":"SECURITY_REVIEW","champion":null,"entries":[]}',
    *,
    observed_utc: str | None = None,
) -> dict[str, Any]:
    intent = parse_intent(intent_raw)
    scorer = parse_scorer(scorer_raw)
    family_module = parse_family_module(family_module_raw)
    expected_scorer = "comparator" if intent["class"] == "deterministic" else intent["class"]
    if scorer["scorer"] is None:
        interpretation = "SCORER_UNRESOLVED"
    elif (
        scorer["scorer"] == expected_scorer
        and (scorer["resolver_class"] is None or scorer["resolver_class"] == intent["class"])
    ):
        interpretation = "CLASS_AND_RESOLVED_SCORER_MATCH"
    else:
        interpretation = "CLASS_SCORER_DISCREPANCY"
    return {
        "schema_version": 1,
        "status": STATUS,
        "observed_utc": observed_utc or datetime.now(timezone.utc).isoformat(),
        "intent": intent,
        "scoring": scorer,
        "family_module": family_module,
        "response_bytes": {
            "intent": len(intent_raw),
            "scorer_resolver": len(scorer_raw),
            "family_module": len(family_module_raw),
            "maximum_per_response": MAX_RESPONSE_BYTES,
        },
        "interpretation": interpretation,
        "source": {
            "intent_endpoint": INTENT_URL,
            "scorer_endpoint": SCORER_URL,
            "authenticated": False,
            "payment_performed": False,
            "network_write_performed": False,
            "wallet_or_signature_used": False,
        },
        "limits": [
            "This is a public contract/configuration read, not a miner-quality benchmark.",
            "A resolved scorer does not prove that the scorer passed a hidden Stage 2 competition or that the Intent was ranked in a particular epoch.",
            "The read does not expose private evaluation rows, contributor identities, per-row active-snapshot membership, or ranking-use records.",
        ],
    }


def fetch_bytes(url: str, fetcher=None) -> bytes:
    if fetcher is not None:
        raw = fetcher(url)
        need(isinstance(raw, bytes), "injected fetcher must return bytes")
        return raw
    request = Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "FALSUM-phase5cg-live-intent-contract/1.0",
        },
    )
    with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        need(response.status == 200, "public node did not return HTTP 200")
        need(response.geturl() == url, "public node endpoint redirected unexpectedly")
        declared_length = response.headers.get("Content-Length")
        if declared_length is not None:
            try:
                declared_bytes = int(declared_length)
            except (TypeError, ValueError) as exc:
                raise IntentContractError("public node Content-Length is invalid") from exc
            need(declared_bytes >= 0, "public node Content-Length is negative")
            need(
                declared_bytes <= MAX_RESPONSE_BYTES,
                f"public node Content-Length {declared_bytes} exceeds the {MAX_RESPONSE_BYTES}-byte cap",
            )
        raw = response.read(MAX_RESPONSE_BYTES + 1)
    need(
        0 < len(raw) <= MAX_RESPONSE_BYTES,
        f"public node response exceeds the {MAX_RESPONSE_BYTES}-byte cap",
    )
    return raw


def write_once(path: Path, report: dict[str, Any]) -> None:
    need(path.suffix == ".json", "output path must end in .json")
    need(not path.exists() and not path.is_symlink(), "output must be a new path")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(report, handle, indent=2, sort_keys=True, allow_nan=False)
        handle.write("\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        report = build_report(fetch_bytes(INTENT_URL), fetch_bytes(SCORER_URL), fetch_bytes(FAMILY_MODULE_URL))
        write_once(args.out, report)
        print(json.dumps({
            "status": report["status"],
            "intent_class": report["intent"]["class"],
            "miner_count": report["intent"]["miner_count"],
            "request_param_names": report["intent"]["request_param_names"],
            "response_field_names": report["intent"]["response_field_names"],
            "resolved_scorer": report["scoring"]["scorer"],
            "served_by": report["scoring"]["served_by"],
            "inherited": report["scoring"]["inherited"],
            "routed": report["scoring"]["routed"],
            "interpretation": report["interpretation"],
        }, sort_keys=True))
        return 0
    except (OSError, TypeError, ValueError, KeyError) as exc:
        parser.exit(1, "PHASE5CG LIVE INTENT CONTRACT FAILED: " + str(exc)[:300] + "\n")


if __name__ == "__main__":
    raise SystemExit(main())
