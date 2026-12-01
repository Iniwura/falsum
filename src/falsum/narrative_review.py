"""Source-bound narrative review intake. Not an automated semantic judge.

A reviewer supplies an explicit disposition and source passage for each claim.
The gate verifies identity, exact spans, and accounting; it cannot verify the
reviewer's judgment, independence, or whether the claim inventory is exhaustive.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any
from .osv import parse_osv, version_status, SourceError

MAX_REPORT = 200_000
MAX_SOURCE = 3_000_000
MAX_CLAIMS = 100
KINDS = frozenset({"root_cause", "impact", "remediation", "other"})
DISPOSITIONS = frozenset({"supported", "contradicted", "insufficient_evidence"})


def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def review_narrative(
    report_raw: bytes,
    advisory_raw: bytes,
    *,
    advisory_id: str,
    expected_source_sha256: str,
    ecosystem: str,
    package: str,
    version: str,
    review: dict[str, Any],
) -> dict[str, Any]:
    """Bind an explicit review to a caller-pinned advisory and exact report bytes.

    The pin must come from a trusted caller, not the report/provider. No
    reviewed disposition can yield automatic ACCEPT or security clearance.
    """
    result = {
        "classification": "NARRATIVE_REVIEW_ACCOUNTING_ONLY",
        "decision": "HOLD",
        "applicability": "unknown",
        "reasons": [],
        "claim_counts": {k: 0 for k in sorted(DISPOSITIONS)},
        "reviewer_identity_verified": False,
        "reviewer_independence_verified": False,
        "semantic_correctness_verified": False,
        "inventory_completeness_verified": False,
        "security_clearance": False,
    }

    def hold(reason: str):
        result["reasons"].append(reason)
        return result

    if not isinstance(report_raw, bytes) or not 0 < len(report_raw) <= MAX_REPORT:
        return hold("INVALID_REPORT_BYTES")
    if not isinstance(advisory_raw, bytes) or not 0 < len(advisory_raw) <= MAX_SOURCE:
        return hold("INVALID_SOURCE_BYTES")
    if sha256(advisory_raw) != expected_source_sha256:
        return hold("SOURCE_DIGEST_MISMATCH")
    try:
        report = report_raw.decode("utf-8")
        record = parse_osv(advisory_raw, advisory_id)
        if record.get("database_specific", {}).get("github_reviewed") is not True:
            return hold("SOURCE_NOT_GITHUB_REVIEWED")
        result["applicability"] = version_status(record, ecosystem, package, version)
    except (UnicodeError, SourceError, TypeError, AttributeError, ValueError):
        return hold("SOURCE_OR_TARGET_INVALID")
    if result["applicability"] == "unknown":
        return hold("TARGET_APPLICABILITY_UNRESOLVED")
    if not isinstance(review, dict) or review.get("schema") != "falsum.narrative.review.v1":
        return hold("INVALID_REVIEW")
    target = {"advisory": record["id"], "ecosystem": ecosystem, "package": package, "version": version}
    if review.get("target") != target:
        return hold("REVIEW_TARGET_MISMATCH")
    if review.get("report_sha256") != sha256(report_raw) or review.get("source_sha256") != expected_source_sha256:
        return hold("REVIEW_DIGEST_MISMATCH")
    claims = review.get("claims")
    if not isinstance(claims, list) or not 0 < len(claims) <= MAX_CLAIMS:
        return hold("NO_BOUNDED_REVIEW_INVENTORY")
    spans = []
    seen_kinds = set()
    counts = {k: 0 for k in sorted(DISPOSITIONS)}
    for claim in claims:
        if not isinstance(claim, dict):
            return hold("INVALID_CLAIM")
        start, end = claim.get("start"), claim.get("end")
        quote, kind, disposition = claim.get("quote"), claim.get("kind"), claim.get("disposition")
        if type(start) is not int or type(end) is not int or not 0 <= start < end <= len(report):
            return hold("INVALID_REPORT_SPAN")
        if not isinstance(quote, str) or not quote.strip() or report[start:end] != quote:
            return hold("REPORT_QUOTE_MISMATCH")
        if any(start < b and a < end for a, b in spans):
            return hold("OVERLAPPING_OR_DUPLICATE_CLAIMS")
        if not isinstance(kind, str) or kind not in KINDS or not isinstance(disposition, str) or disposition not in DISPOSITIONS:
            return hold("INVALID_CLAIM_CLASSIFICATION")
        rationale = claim.get("rationale")
        if not isinstance(rationale, str) or not 1 <= len(rationale.strip()) <= 2000:
            return hold("MISSING_REVIEW_RATIONALE")
        passage = claim.get("source_quote")
        field = claim.get("source_field")
        if disposition in {"supported", "contradicted"} or passage is not None or field is not None:
            if field not in ("summary", "details"):
                return hold("INVALID_SOURCE_FIELD")
            source = record.get(field)
            if not isinstance(passage, str) or not 1 <= len(passage.strip()) <= 4000 or not isinstance(source, str) or passage not in source:
                return hold("SOURCE_QUOTE_MISMATCH")
        spans.append((start, end))
        seen_kinds.add(kind)
        counts[disposition] += 1
    result["claim_counts"] = counts
    # A contradiction is a reviewer-reported flag, not an automated finding.
    if counts["contradicted"]:
        result["decision"] = "REVIEW"
        return hold("REVIEWER_REPORTED_CONTRADICTION")
    if counts["insufficient_evidence"] or not {"root_cause", "impact", "remediation"} <= seen_kinds:
        return hold("MATERIAL_NARRATIVE_REVIEW_INCOMPLETE")
    result["decision"] = "REVIEW"
    return hold("REVIEW_ACCOUNTING_COMPLETE_SEMANTIC_JUDGMENT_NOT_VERIFIED")


def main(argv=None) -> int:
    """Read-only command-line intake for an explicitly supplied review."""
    import argparse
    from pathlib import Path
    import re

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, required=True, help="Exact UTF-8 narrative text, not the outer JSON envelope")
    parser.add_argument("--source", type=Path, required=True, help="Trusted, pinned reviewed OSV JSON")
    parser.add_argument("--source-sha256", required=True, help="Independently obtained SHA-256 pin")
    parser.add_argument("--review", type=Path, required=True)
    parser.add_argument("--advisory", required=True)
    parser.add_argument("--ecosystem", required=True)
    parser.add_argument("--package", required=True)
    parser.add_argument("--version", required=True)
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[0-9a-f]{64}", args.source_sha256):
        parser.error("source SHA-256 must be 64 lowercase hex characters")

    def read_bounded(p: Path, limit: int) -> bytes:
        if p.is_symlink() or not p.is_file():
            raise ValueError("input must be a regular non-symlink file")
        with p.open("rb") as stream:
            raw = stream.read(limit + 1)
        if not 0 < len(raw) <= limit:
            raise ValueError("input size outside allowed range")
        return raw

    try:
        report_raw = read_bounded(args.report, MAX_REPORT)
        source_raw = read_bounded(args.source, MAX_SOURCE)
        review_raw = read_bounded(args.review, 2_000_000)
        review = json.loads(review_raw)
        result = review_narrative(
            report_raw, source_raw, advisory_id=args.advisory,
            expected_source_sha256=args.source_sha256,
            ecosystem=args.ecosystem, package=args.package,
            version=args.version, review=review,
        )
    except (OSError, ValueError, UnicodeError, RecursionError):
        print(json.dumps({"classification": "NARRATIVE_REVIEW_ACCOUNTING_ONLY",
                          "decision": "HOLD", "reasons": ["INVALID_OR_UNREADABLE_INPUT"],
                          "security_clearance": False, "semantic_correctness_verified": False}))
        return 2
    print(json.dumps(result, sort_keys=True))
    # REVIEW is not clearance: zero only means structurally processed accounting.
    return 0 if result["decision"] == "REVIEW" else 2


if __name__ == "__main__":
    raise SystemExit(main())
