#!/usr/bin/env python3
"""Replay one public, source-pinned axios fixed-version counterexample."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

from falsum.answer_claims import verify_version_claims
from falsum.osv import SourceError, parse_osv

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_PATH = ROOT / "data/phase5feedback-axios-version-boundary-protocol.json"
PROTOCOL_GIT_BLOB_SHA1 = "4846078d9a53aeb15eba198947aaa087bddc2967"
STATUS = "PHASE5FEEDBACK_AXIOS_VERSION_BOUNDARY_REPRODUCED"

# Public developer counterexample from the linked FALSUM issue comment.
# It is processed transiently and is never copied into the aggregate report.
COUNTEREXAMPLE = (
    "Correct answer: No. axios 1.7.4 is the first fixed release, "
    "and 1.7.2 is affected (GHSA-8hc4-vh64-cxmj)."
)


def git_blob(raw: bytes) -> str:
    header = f"blob {len(raw)}\0".encode("ascii")
    return hashlib.sha1(header + raw).hexdigest()


def need(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-file", type=Path, required=True)
    parser.add_argument("--source-commit", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)

    protocol_raw = PROTOCOL_PATH.read_bytes()
    need(git_blob(protocol_raw) == PROTOCOL_GIT_BLOB_SHA1,
         "frozen Phase5Feedback protocol blob changed")
    protocol = json.loads(protocol_raw)
    need(protocol["status"] ==
         "PHASE5FEEDBACK_AXIOS_VERSION_BOUNDARY_FROZEN_BEFORE_IMPLEMENTATION",
         "invalid frozen Phase5Feedback protocol")

    source = protocol["source"]
    need(args.source_commit == source["commit"],
         "advisory source commit differs from frozen protocol")
    raw = args.source_file.read_bytes()
    actual_blob = git_blob(raw)
    need(actual_blob == source["git_blob_sha1"],
         "pinned advisory Git blob differs from frozen protocol")
    record = parse_osv(raw, source["advisory_id"])

    result = verify_version_claims(
        COUNTEREXAMPLE,
        record,
        source["package"]["ecosystem"],
        source["package"]["name"],
    )
    expected = source["expected_versions"]
    observed = {
        row["version"]: row["source_status"]
        for row in result["claims"]
    }
    need(result["status"] == "consistent",
         "outside counterexample was not fully source-consistent")
    need(observed == expected,
         "exact affected/fixed version boundary differs from frozen expectation")

    negative_id = protocol["negative_control"]["requested_advisory_id"]
    try:
        parse_osv(raw, negative_id)
    except SourceError:
        source_identity_rejected = True
    else:
        raise ValueError("unrelated advisory record was accepted for unknown ID")
    unresolved_citation = verify_version_claims(
        f"axios 1.7.4 is fixed under {negative_id}",
        record,
        source["package"]["ecosystem"],
        source["package"]["name"],
    )
    need(
        unresolved_citation["status"] == "unknown"
        and unresolved_citation["unresolved_advisory_ids"] == [negative_id.upper()],
        "answer with an unresolved advisory citation was not kept unknown",
    )
    negative_control = (
        "FAIL_CLOSED_SOURCE_ID_AND_UNRESOLVED_ANSWER_CITATION"
        if source_identity_rejected else "FAILED"
    )

    report = {
        "status": STATUS,
        "source": {
            "repository": source["repository"],
            "commit": args.source_commit,
            "path": source["path"],
            "git_blob_sha1": actual_blob,
            "advisory_id": record["id"],
        },
        "package": source["package"],
        "explicit_claim_count": len(result["claims"]),
        "claims": result["claims"],
        "claim_check": result["status"],
        "cited_advisory_ids": result["cited_advisory_ids"],
        "unresolved_advisory_ids": result["unresolved_advisory_ids"],
        "negative_control": negative_control,
        "interpretation": (
            "One externally supplied counterexample matches the pinned OSV "
            "fixed boundary. This is a compatibility regression, not an "
            "accuracy benchmark, blind holdout, security clearance, or adoption."
        ),
        "raw_advisory_uploaded": False,
        "answer_text_uploaded": False,
        "provider_response_or_payment_data_used": False,
        "independent_review": False,
        "adoption": False,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, SourceError) as exc:
        print(f"PHASE5FEEDBACK ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
