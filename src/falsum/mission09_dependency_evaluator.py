"""Conservative evaluator for the Mission 09 dependency-security response.

The provider answer and the independently frozen OSV bytes are evaluated as
separate sources.  OSV applicability is bounded to the exact ecosystem,
package, and version; unsupported range syntax is UNKNOWN, never safe.  The
snapshot is not treated as a complete advisory feed and this module never
grants security clearance.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .phase5ag_reviewed_reference_evaluator import (
    APPLICABLE,
    INAPPLICABLE,
    INSUFFICIENT,
    UNKNOWN,
    evaluate as evaluate_reviewed,
    numbers,
    range_status,
)

MAX_BYTES = 4 * 1024 * 1024
TARGET_KEYS = {"ecosystem", "package", "version"}
RESPONSE_KEYS = {"verdict", "vulnerability_count", "issues", "summary"}
TARGET = {"ecosystem": "RubyGems", "package": "rack", "version": "3.2.5"}


def _read_json(path: Path, maximum: int = MAX_BYTES) -> Any:
    raw = path.read_bytes()
    if not 0 < len(raw) <= maximum:
        raise ValueError("bounded JSON file required")
    return json.loads(raw.decode("utf-8", "strict"))


def _target(value: Any) -> dict[str, str]:
    if not isinstance(value, dict) or set(value) != TARGET_KEYS:
        raise ValueError("exact target object required")
    if any(not isinstance(value[key], str) or not value[key].strip() for key in TARGET_KEYS):
        raise ValueError("nonempty target strings required")
    if value != TARGET:
        raise ValueError("Mission 09 target is fixed to RubyGems:rack@3.2.5")
    if numbers(value["version"]) is None:
        raise ValueError("numeric target version required")
    return dict(value)


def _provider_response(value: Any) -> tuple[str, dict[str, Any]]:
    if not isinstance(value, dict):
        return "INVALID", {"reason": "RESPONSE_NOT_OBJECT"}
    container = "direct"
    candidate = value
    if not RESPONSE_KEYS <= set(value) and isinstance(value.get("result"), dict):
        candidate = value["result"]
        container = "result"
    missing = sorted(RESPONSE_KEYS - set(candidate))
    if missing:
        return "INCOMPLETE", {"reason": "MISSING_RESPONSE_FIELDS", "missing": missing, "container": container}
    if (candidate.get("verdict") is None or candidate.get("vulnerability_count") is None
            or candidate.get("issues") is None or candidate.get("summary") is None):
        return "INCOMPLETE", {"reason": "NULL_RESPONSE_FIELD", "container": container}
    if not isinstance(candidate["verdict"], str) or not candidate["verdict"].strip():
        return "INVALID", {"reason": "VERDICT_NOT_STRING", "container": container}
    if type(candidate["vulnerability_count"]) is not int or candidate["vulnerability_count"] < 0:
        return "INVALID", {"reason": "VULNERABILITY_COUNT_NOT_NONNEGATIVE_INTEGER", "container": container}
    if not isinstance(candidate["issues"], list) or len(candidate["issues"]) > 1000:
        return "INVALID", {"reason": "ISSUES_NOT_BOUNDED_LIST", "container": container}
    if not isinstance(candidate["summary"], str) or not candidate["summary"].strip():
        return "INVALID", {"reason": "SUMMARY_NOT_STRING", "container": container}
    if candidate["vulnerability_count"] != len(candidate["issues"]):
        return "INVALID", {"reason": "PROVIDER_COUNT_DOES_NOT_MATCH_ISSUES",
                            "issue_count": len(candidate["issues"]),
                            "vulnerability_count": candidate["vulnerability_count"],
                            "container": container}
    return "VALID", {"verdict": candidate["verdict"],
                      "vulnerability_count": candidate["vulnerability_count"],
                      "issue_count": len(candidate["issues"]), "container": container}


def _osv_decision(advisory: Any, target: dict[str, str]) -> dict[str, Any]:
    identifier = advisory.get("id") if isinstance(advisory, dict) else None
    base = {"id": identifier if isinstance(identifier, str) else None,
            "applicability": UNKNOWN, "reason": "MALFORMED_ADVISORY"}
    if not isinstance(advisory, dict) or not isinstance(identifier, str) or not identifier:
        return base
    affected = advisory.get("affected")
    if not isinstance(affected, list) or not affected:
        base["reason"] = "MISSING_AFFECTED_RANGES"
        return base
    selected: list[dict[str, Any]] = []
    for row in affected:
        if not isinstance(row, dict) or not isinstance(row.get("package"), dict):
            base["reason"] = "MALFORMED_AFFECTED_PACKAGE_RECORD"
            return base
        package = row["package"]
        if package.get("ecosystem") == target["ecosystem"] and package.get("name") == target["package"]:
            selected.append(row)
    if not selected:
        base["applicability"] = INAPPLICABLE
        base["reason"] = "SOURCE_TARGET_PACKAGE_MISMATCH"
        return base
    version = numbers(target["version"])
    if version is None:
        base["reason"] = "UNSUPPORTED_TARGET_VERSION"
        return base
    saw_interval = False
    uncertain = False
    for row in selected:
        ranges = row.get("ranges")
        if not isinstance(ranges, list) or not ranges:
            uncertain = True
            continue
        for item in ranges:
            if not isinstance(item, dict) or item.get("type") not in ("ECOSYSTEM", "SEMVER"):
                uncertain = True
                continue
            saw_interval = True
            status = range_status(item.get("events"), version)
            if status == APPLICABLE:
                base["applicability"] = APPLICABLE
                base["reason"] = "OSV_EXACT_VERSION_IN_AFFECTED_INTERVAL"
                return base
            if status not in (INAPPLICABLE,):
                uncertain = True
    if uncertain or not saw_interval:
        base["reason"] = "UNSUPPORTED_OR_AMBIGUOUS_OSV_RANGE"
        return base
    base["applicability"] = INAPPLICABLE
    base["reason"] = "OSV_EXACT_VERSION_OUTSIDE_AFFECTED_INTERVAL"
    return base


def _reviewed(target: dict[str, str], identifiers: list[str]) -> dict[str, Any]:
    try:
        return evaluate_reviewed(target, identifiers)
    except Exception as error:  # frozen roster failure is uncertainty, not clearance
        return {"status": "FROZEN_ROSTER_UNAVAILABLE", "error_type": type(error).__name__,
                "coverage_is_complete": False, "security_clearance_granted": False}


def evaluate(response: Any, reference: Any, target: Any = TARGET) -> dict[str, Any]:
    target_value = _target(target)
    shape_status, shape = _provider_response(response)
    if not isinstance(reference, dict) or not isinstance(reference.get("vulns"), list):
        raise ValueError("OSV reference must contain a vulnerability list")
    vulns = reference["vulns"]
    if len(vulns) > 1000:
        raise ValueError("OSV reference is too large")
    decisions = [_osv_decision(row, target_value) for row in vulns]
    identifiers = [row["id"] for row in decisions if isinstance(row.get("id"), str)]
    counts = {label: sum(row["applicability"] == label for row in decisions)
              for label in (APPLICABLE, INAPPLICABLE, UNKNOWN)}
    reviewed = _reviewed(target_value, identifiers)
    reasons: list[str] = []
    if shape_status == "INVALID":
        status = "HOLD_SCHEMA_INVALID"
        reasons.append(shape["reason"])
    elif shape_status == "INCOMPLETE":
        status = "HOLD_SCHEMA_INCOMPLETE"
        reasons.append(shape["reason"])
    elif counts[APPLICABLE] > 0:
        status = "FLAG_FOR_REVIEW"
        reasons.append("OSV_EXACT_VERSION_HAS_APPLICABLE_ADVISORY")
    else:
        status = "REVIEW_REQUIRED"
    if counts[UNKNOWN] > 0:
        reasons.append("OSV_RANGE_OR_ADVISORY_APPLICABILITY_UNCERTAIN")
    if not vulns:
        reasons.append("OSV_RETURNED_NO_ADVISORIES")
    # The OSV response is a frozen snapshot, not a completeness proof.  Keep
    # this explicit even when the provider and snapshot agree.
    reasons.append("ADVISORY_FEED_COMPLETENESS_NOT_VERIFIED")
    reasons.append("PROVIDER_FRESHNESS_AND_CUSTODY_NOT_VERIFIED")
    return {
        "schema": "falsum.mission09.dependency-security-evaluation.v1",
        "status": status,
        "target": target_value,
        "provider_response": {"shape": shape_status, **shape},
        "osv_reference": {
            "advisory_count": len(vulns),
            "decisions": decisions,
            "decision_counts": counts,
            "current_feed_completeness": False,
            "completeness_reason": "OSV_snapshot_is_not_a_completeness_proof",
        },
        "frozen_reviewed_roster": reviewed,
        "reasons": reasons,
        "security_clearance": False,
        "payment_authorized": False,
        "automatic_action_allowed": False,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--response", required=True, type=Path)
    parser.add_argument("--reference", required=True, type=Path)
    parser.add_argument("--target", required=True)
    args = parser.parse_args(argv)
    try:
        target = json.loads(args.target)
        result = evaluate(_read_json(args.response), _read_json(args.reference), target)
        print(json.dumps(result, sort_keys=True, allow_nan=False))
        return 0
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as error:
        print(json.dumps({"schema": "falsum.mission09.dependency-security-evaluation.v1",
                          "status": "HOLD_EVALUATOR_INPUT", "reason": str(error),
                          "security_clearance": False, "payment_authorized": False}, sort_keys=True))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
