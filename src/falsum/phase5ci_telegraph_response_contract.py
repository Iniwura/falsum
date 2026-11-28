"""Validate the live Telegraph SECURITY_REVIEW_GENERAL wire contract.

This is a local, read-only compatibility check. It does not register an
adapter, submit evaluation material, or infer a hidden ranking result.
"""
from __future__ import annotations

import math
from typing import Any

INTENT_NAME = "SECURITY_REVIEW_GENERAL"
LIVE_SCHEMA_SHA256 = "5aa601520e854dafbf822e1fda4d227a699b55423a2c189e1a5d6ef64b1aadf0"
LIVE_INTENT_URL = (
    "https://devnode.telegraphprotocol.com/engine/v1/intents/"
    + INTENT_NAME
)
VERDICT_VALUES = ("Secure", "Needs changes", "Insecure")
OFFCHAIN_FIELDS = (
    "verdict",
    "vulnerability_count",
    "issues",
    "summary",
)
ONCHAIN_FIELDS = ("verdict", "vulnerability_count")
MAX_ONCHAIN_TARGET_BYTES = 256
MAX_ONCHAIN_VERDICT_BYTES = 256


def _number(value: object) -> bool:
    if type(value) is int:
        return True
    return type(value) is float and math.isfinite(value)


def _utf8_size(value: str) -> int | None:
    try:
        return len(value.encode("utf-8", "strict"))
    except UnicodeEncodeError:
        return None


def _report(
    payload: object,
    fields: tuple[str, ...],
    validators: dict[str, Any],
    *,
    required: tuple[str, ...] = (),
) -> dict[str, Any]:
    if type(payload) is not dict:
        return {
            "valid": False,
            "complete": False,
            "present_fields": [],
            "missing_fields": list(fields),
            "invalid_fields": {"$": "object_required"},
            "unknown_fields": [],
        }

    present = [name for name in fields if name in payload]
    missing = [name for name in fields if name not in payload]
    invalid: dict[str, str] = {}
    for name in present:
        reason = validators[name](payload[name])
        if reason is not None:
            invalid[name] = reason

    # Unknown properties are reported but not rejected: the observed live
    # schema does not publish an additionalProperties=false constraint.
    unknown = sorted(str(name) for name in payload if name not in validators)
    valid = not invalid and not any(name in missing for name in required)
    complete = valid and not missing
    return {
        "valid": valid,
        "complete": complete,
        "present_fields": present,
        "missing_fields": missing,
        "invalid_fields": invalid,
        "unknown_fields": unknown,
    }


def _verdict(value: object) -> str | None:
    if type(value) is not str:
        return "string_required"
    if value not in VERDICT_VALUES:
        return "enum_mismatch"
    return None


def _onchain_verdict(value: object) -> str | None:
    if type(value) is not str:
        return "string_required"
    size = _utf8_size(value)
    if size is None:
        return "invalid_unicode"
    if size > MAX_ONCHAIN_VERDICT_BYTES:
        return "max_bytes_exceeded"
    if value not in VERDICT_VALUES:
        return "enum_mismatch"
    return None


def _count(value: object) -> str | None:
    if not _number(value):
        return "finite_json_number_required"
    return None


def _issues(value: object) -> str | None:
    if type(value) is not list:
        return "array_required"
    # The live schema did not expose an item schema. Do not invent one.
    return None


def _summary(value: object) -> str | None:
    if type(value) is not str:
        return "string_required"
    return None


_OFFCHAIN_VALIDATORS = {
    "verdict": _verdict,
    "vulnerability_count": _count,
    "issues": _issues,
    "summary": _summary,
}
_ONCHAIN_VALIDATORS = {
    "verdict": _onchain_verdict,
    "vulnerability_count": _count,
}


def validate_request(payload: object, *, onchain: bool = False) -> dict[str, Any]:
    """Validate the required target string and the on-chain UTF-8 byte cap."""
    if type(payload) is not dict:
        return {
            "valid": False,
            "complete": False,
            "present_fields": [],
            "missing_fields": ["target"],
            "invalid_fields": {"$": "object_required"},
            "unknown_fields": [],
        }

    invalid: dict[str, str] = {}
    if "target" not in payload:
        invalid["target"] = "required"
    elif type(payload["target"]) is not str:
        invalid["target"] = "string_required"
    elif onchain:
        size = _utf8_size(payload["target"])
        if size is None:
            invalid["target"] = "invalid_unicode"
        elif size > MAX_ONCHAIN_TARGET_BYTES:
            invalid["target"] = "max_bytes_exceeded"

    unknown = sorted(str(name) for name in payload if name != "target")
    valid = not invalid
    return {
        "valid": valid,
        "complete": valid,
        "present_fields": ["target"] if "target" in payload else [],
        "missing_fields": [] if "target" in payload else ["target"],
        "invalid_fields": invalid,
        "unknown_fields": unknown,
    }


def validate_response(payload: object) -> dict[str, Any]:
    """Check present off-chain response fields without inventing requiredness."""
    return _report(payload, OFFCHAIN_FIELDS, _OFFCHAIN_VALIDATORS)


def project_onchain_response(payload: object) -> dict[str, Any]:
    """Project only fields actually exposed by the live on-chain response."""
    if type(payload) is not dict:
        return {}
    result: dict[str, Any] = {}
    for name, validator in _ONCHAIN_VALIDATORS.items():
        if name in payload and validator(payload[name]) is None:
            result[name] = payload[name]
    return result


def validate_onchain_response(payload: object) -> dict[str, Any]:
    """Validate the bounded on-chain response projection."""
    return _report(payload, ONCHAIN_FIELDS, _ONCHAIN_VALIDATORS)
