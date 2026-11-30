#!/usr/bin/env python3
"""Replay real PR Guard routed fixtures through FALSUM's fail-closed response gate.

This is a retrospective compatibility check, not a vulnerability benchmark.
Only aggregate metadata is emitted; raw advisory bodies are never copied.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from falsum.phase5ar_response_integrity import assess


def git_blob_sha1(raw: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("external_repo", type=Path)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("--protocol", type=Path, default=Path("data/phase5eg_pr_guard_routed_fixture_protocol.json"))
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    protocol = json.loads(args.protocol.read_text(encoding="utf-8"))
    pinned = protocol["external_app"]["commit"]
    actual = subprocess.check_output(
        ["git", "-C", str(args.external_repo), "rev-parse", "HEAD"], text=True
    ).strip()
    if actual != pinned:
        raise SystemExit(f"external PR Guard checkout mismatch: {actual} != {pinned}")

    baseline = json.loads(args.baseline.read_text(encoding="utf-8"))
    baseline_by_name = {item["name"]: item for item in baseline}
    report = {
        "schema": "falsum.phase5eg.pr_guard_replay_report.v1",
        "external_repo": protocol["external_app"]["repository"],
        "external_commit": pinned,
        "official_issue": protocol["external_app"]["official_issue"],
        "retrospective": True,
        "benchmark_eligible": False,
        "comparison_scope": "raw-route-stage-only; PR Guard direct fallback and final app decision are recorded separately by the Node pipeline replay.",
        "cases": [],
        "claims": {
            "human_gold": False,
            "independent_reproduction": False,
            "adoption": False,
            "ranking_use": False,
            "security_clearance": False,
        },
    }

    for spec in protocol["fixtures"]:
        path = args.external_repo / spec["path"]
        raw = path.read_bytes()
        actual_blob = git_blob_sha1(raw)
        if actual_blob != spec["git_blob_sha1"]:
            raise SystemExit(f"{spec['name']}: fixture blob mismatch {actual_blob}")
        capture = json.loads(raw)
        request = capture.get("request") or {}
        body = capture.get("body") or {}
        target = (request.get("params") or {}).get("target")
        if request.get("intent") != spec["request_intent"]:
            raise SystemExit(f"{spec['name']}: request intent drift")
        if body.get("miner_id") != spec["miner_id"] or body.get("result_shape") != spec["result_shape"]:
            raise SystemExit(f"{spec['name']}: miner/shape drift")
        if not isinstance(body.get("result"), list) or len(body["result"]) != spec["advisory_count"]:
            raise SystemExit(f"{spec['name']}: advisory count drift")

        if "target_exact" in spec and target != spec["target_exact"]:
            raise SystemExit(f"{spec['name']}: exact target drift")
        if "target_length" in spec and (not isinstance(target, str) or len(target) != spec["target_length"]):
            raise SystemExit(f"{spec['name']}: target length drift")

        advisories = body["result"]
        baseline_case = baseline_by_name.get(spec["name"])
        if not baseline_case:
            raise SystemExit(f"{spec['name']}: missing PR Guard baseline result")
        if baseline_case.get("reject") != spec["expected_pr_guard_reject"] or baseline_case.get("systematic") is not True:
            raise SystemExit(f"{spec['name']}: PR Guard routed rejection drift")

        falsum = assess(advisories)
        expected = protocol["expected_decisions"]["falsum"]
        if (
            falsum.get("decision") != expected["decision"]
            or expected["reason"] not in falsum.get("reasons", [])
            or falsum.get("security_clearance") is not False
        ):
            raise SystemExit(f"{spec['name']}: FALSUM did not fail closed: {falsum}")

        both_withheld = (
            baseline_case["systematic"] is True
            and falsum["decision"] == "REVIEW"
            and falsum["security_clearance"] is False
        )
        if not both_withheld:
            raise SystemExit(f"{spec['name']}: raw-route clearance was not withheld by both systems")

        case = {
            "name": spec["name"],
            "fixture_path": spec["path"],
            "fixture_git_blob_sha1": actual_blob,
            "intent": request["intent"],
            "target_kind": spec["target_kind"],
            "target_length": len(target) if isinstance(target, str) else None,
            "miner_id": body["miner_id"],
            "result_shape": body["result_shape"],
            "advisory_count": len(advisories),
            "pr_guard": {
                "decision": "REJECT_ROUTED_ANSWER",
                "systematic": baseline_case["systematic"],
                "reason": baseline_case["reject"],
            },
            "falsum": {
                "decision": falsum["decision"],
                "reasons": falsum["reasons"],
                "security_clearance": falsum["security_clearance"],
            },
            "both_withheld_clearance_on_raw_route": both_withheld,
        }

        if "expected_advisory_matches" in spec:
            terms = spec["expected_advisory_matches"]
            counts = {
                term: sum(term.casefold() in json.dumps(item, ensure_ascii=False).casefold() for item in advisories)
                for term in terms
            }
            if counts != terms:
                raise SystemExit(f"{spec['name']}: package target-match counts drifted: {counts}")
            case["target_term_matches"] = counts

        if "expected_keyword_overlap_ids" in spec:
            hits = [
                item for item in advisories
                if any(term in json.dumps(item, ensure_ascii=False).casefold() for term in ("sql injection", "eval("))
            ]
            ids = sorted(item.get("ghsa_id") for item in hits if isinstance(item.get("ghsa_id"), str))
            expected_ids = sorted(spec["expected_keyword_overlap_ids"])
            if ids != expected_ids:
                raise SystemExit(f"{spec['name']}: keyword-overlap advisory IDs drifted: {ids}")
            case["keyword_overlap_count"] = len(hits)
            case["keyword_overlap_ids"] = ids
            case["keyword_overlap_products"] = [
                (item.get("description") or item.get("summary") or "").split(".")[0][:140]
                for item in hits
            ]
            case["target_specific_path_hits"] = {
                term: sum(term.casefold() in json.dumps(item, ensure_ascii=False).casefold() for item in advisories)
                for term in ("src/users.js", "req.query.id")
            }

        report["cases"].append(case)

    report["summary"] = {
        "fixture_count": len(report["cases"]),
        "pr_guard_rejected": sum(x["pr_guard"]["decision"] == "REJECT_ROUTED_ANSWER" for x in report["cases"]),
        "falsum_review": sum(x["falsum"]["decision"] == "REVIEW" for x in report["cases"]),
        "both_withheld_clearance_on_raw_route": sum(x["both_withheld_clearance_on_raw_route"] for x in report["cases"]),
        "held_out_accuracy": None,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report["summary"], sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
