"""Bounded offline evidence gate for caller-scheduled agent workflows.

The caller digest is a local custody check, never a receipt or origin proof.
No output authorizes a transaction, deployment, remediation or clearance.
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import re
import sys

from .phase5ar_response_integrity import assess
from .phase5ag_reviewed_reference_evaluator import evaluate, APPLICABLE

MAX_BYTES = 65536
MAX_REFERENCES = 100
INTENT = "SECURITY_REVIEW_GENERAL"
PACKET_KEYS = {"intent", "target", "references", "response"}
TARGET_KEYS = {"ecosystem", "package", "version"}
RESPONSE_KEYS = {"verdict", "vulnerability_count", "issues", "summary"}


def limits():
    return {
        "security_clearance": False,
        "automated_action_allowed": False,
        "receipt_verified": False,
        "freshness_verified": False,
        "independent_adoption": False,
    }


def reject():
    return {"schema_version": 1, "decision": "INVALID_INPUT",
            "reasons": ["PACKET_OR_SOURCE_VALIDATION_FAILED"], **limits()}


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result


def invalid_constant(_):
    raise ValueError("non-JSON number")


def nonempty_text(value, maximum=128):
    return type(value) is str and 0 < len(value) <= maximum and bool(value.strip())


def assess_packet(raw: bytes, expected_sha256: str) -> dict:
    if (type(raw) is not bytes or len(raw) > MAX_BYTES or
            type(expected_sha256) is not str or
            not re.fullmatch(r"[0-9a-f]{64}", expected_sha256)):
        return reject()
    digest = hashlib.sha256(raw).hexdigest()
    if not hmac.compare_digest(digest, expected_sha256):
        return reject()
    try:
        packet = json.loads(raw.decode("utf-8", "strict"),
                            object_pairs_hook=unique_pairs,
                            parse_constant=invalid_constant)
        if type(packet) is not dict or set(packet) != PACKET_KEYS or packet["intent"] != INTENT:
            return reject()
        target, references, response = packet["target"], packet["references"], packet["response"]
        if (type(target) is not dict or set(target) != TARGET_KEYS or
                not all(nonempty_text(v) for v in target.values())):
            return reject()
        if (type(references) is not list or len(references) > MAX_REFERENCES or
                not all(nonempty_text(v) for v in references)):
            return reject()
        if type(response) is not dict or set(response) != RESPONSE_KEYS:
            return reject()
        if (not nonempty_text(response["verdict"]) or
                (response["vulnerability_count"] is not None and
                 (type(response["vulnerability_count"]) is not int or response["vulnerability_count"] < 0)) or
                (response["issues"] is not None and
                 (type(response["issues"]) is not list or len(response["issues"]) > 100 or
                  not all(nonempty_text(v, 12000) for v in response["issues"]))) or
                not nonempty_text(response["summary"], 12000)):
            return reject()
        # The existing integrity and frozen-source checks are bounded and local.
        structural = assess(response)
        source = evaluate(target, references)
    except (ValueError, TypeError, KeyError, OSError, RecursionError, OverflowError):
        # Never leak raw data, exception messages or caller-controlled text.
        return reject()
    counts = source["decision_counts"]
    reasons = list(structural["reasons"])
    if not references:
        reasons.append("NO_REFERENCES_PROVIDED")
    if counts[APPLICABLE]:
        reasons.append("FROZEN_ADVISORY_APPLIES")
    if any(row["decision"] != APPLICABLE for row in source["reference_decisions"]):
        reasons.append("OTHER_REFERENCES_REQUIRE_REVIEW")
    # The caller supplied the projection; this tool does not bind claims to an
    # original request or receipt, authenticate the producer, or prove completeness.
    reasons.append("FRESHNESS_OR_PROVIDER_CUSTODY_NOT_VERIFIED")
    flagged = structural["decision"] == "FLAG" or bool(counts[APPLICABLE])
    return {
        "schema_version": 1,
        "intent": INTENT,
        "decision": "FLAG_FOR_REVIEW" if flagged else "REVIEW_REQUIRED",
        "reasons": reasons,
        "packet_sha256": digest,
        "packet_digest_matched": True,
        "reference_decision_counts": counts,
        "source_commit": source["source_commit"],
        "coverage_is_complete": False,
        **limits(),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected-sha256", required=True,
                        help="Digest supplied by a separately trusted caller")
    args = parser.parse_args(argv)
    try:
        result = assess_packet(sys.stdin.buffer.read(MAX_BYTES + 1), args.expected_sha256)
    except OSError:
        result = reject()
    print(json.dumps(result, sort_keys=True, allow_nan=False))
    return 2 if result["decision"] == "INVALID_INPUT" else 0


if __name__ == "__main__":
    raise SystemExit(main())
