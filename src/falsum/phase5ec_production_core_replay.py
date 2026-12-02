"""Phase5EC: offline production-core replay of the frozen Phase5BO cohort.

This is a retrospective cross-implementation check. It uses the immutable
Phase5BO advisory/registry snapshots and the production osv.version_status
resolver; it does not create a new holdout or human AppSec gold.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from .osv import version_status
from .phase5bo_ecosystem_semantics import (
    _is_prerelease_target as _phase5bo_is_prerelease_target,
    _load_evidence,
    _load_protocol,
)

ROOT = Path(__file__).resolve().parents[2]
PHASE5EC_PROTOCOL_PATH = "data/phase5ec-production-core-replay-protocol.json"
PHASE5BO_PROTOCOL_PATH = "data/phase5bo-ecosystem-semantics-protocol.json"
PHASE5BO_RESULT_PATH = "data/phase5bo-ecosystem-semantics-result.json"

PINNED_BLOBS = {
    PHASE5EC_PROTOCOL_PATH: "460c50b0d57037fc110a7d879ff315328b7a2a71",
    PHASE5BO_PROTOCOL_PATH: "f574aceaaad0fe3de14dae389ae89b74c021c675",
    PHASE5BO_RESULT_PATH: "bd0c7ea214d76b09767deeba89b32401a5874da1",
    "src/falsum/osv.py": "b5bde26f2e38d97941d3f238e795dbfe4aec003b",
    "src/falsum/phase5bo_ecosystem_semantics.py": "8f2676ef73042fc54ea1de0597daaf25c091f8ec",
}

STATUS_MAP = {
    "affected": "APPLICABLE",
    "unaffected": "INAPPLICABLE",
    "unknown": "UNKNOWN_OR_INSUFFICIENT",
}


class ProductionCoreReplayError(ValueError):
    """Raised when frozen Phase5BO evidence or policy cannot be verified."""


def need(condition: bool, message: str) -> None:
    if not condition:
        raise ProductionCoreReplayError(message)


def git_blob_sha(raw: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()


def _read_pinned_json(path: str) -> dict[str, Any]:
    raw = (ROOT / path).read_bytes()
    expected = PINNED_BLOBS[path]
    need(expected != "TO_BE_PINNED", "Phase5EC protocol blob pin is not set")
    need(git_blob_sha(raw) == expected, f"pinned Git blob changed: {path}")
    value = json.loads(raw.decode("utf-8", "strict"))
    need(isinstance(value, dict), f"expected JSON object: {path}")
    return value


def production_decision(advisory: dict[str, Any], target: dict[str, str]) -> str:
    status = version_status(
        advisory,
        target.get("ecosystem", ""),
        target.get("package", ""),
        target.get("version", ""),
    )
    need(status in STATUS_MAP, "production resolver returned an unsupported status")
    return STATUS_MAP[status]


def _is_prerelease_target(target: dict[str, str]) -> bool:
    # Reuse Phase5BO's PEP 440 / strict SemVer parser so the coverage count
    # cannot drift from the ecosystem-native parser used by the candidate.
    return _phase5bo_is_prerelease_target(target)


def run_replay() -> dict[str, Any]:
    phase5ec = _read_pinned_json(PHASE5EC_PROTOCOL_PATH)
    need(phase5ec.get("status") == "PHASE5EC_PRODUCTION_CORE_RETROSPECTIVE_REPLAY_PROTOCOL_FROZEN",
         "Phase5EC protocol status changed")
    need(phase5ec.get("scope", {}).get("cases") == 14
         and phase5ec.get("scope", {}).get("advisories") == 6
         and phase5ec.get("scope", {}).get("registry_snapshots") == 6,
         "Phase5EC frozen scope changed")
    need(phase5ec.get("pinned_inputs", {}).get("phase5bo_protocol_git_blob_sha1") == PINNED_BLOBS[PHASE5BO_PROTOCOL_PATH]
         and phase5ec.get("pinned_inputs", {}).get("phase5bo_result_git_blob_sha1") == PINNED_BLOBS[PHASE5BO_RESULT_PATH]
         and phase5ec.get("pinned_inputs", {}).get("production_osv_module_git_blob_sha1") == PINNED_BLOBS["src/falsum/osv.py"]
         and phase5ec.get("pinned_inputs", {}).get("phase5bo_module_git_blob_sha1") == PINNED_BLOBS["src/falsum/phase5bo_ecosystem_semantics.py"],
         "Phase5EC pinned input contract changed")

    phase5bo_protocol = _read_pinned_json(PHASE5BO_PROTOCOL_PATH)
    phase5bo_result = _read_pinned_json(PHASE5BO_RESULT_PATH)
    need(phase5bo_protocol.get("status") == "PHASE5BO_ECOSYSTEM_SEMANTICS_FROZEN",
         "Phase5BO protocol status changed")
    need(phase5bo_result.get("protocol") == PHASE5BO_PROTOCOL_PATH,
         "Phase5BO result no longer points to the frozen protocol")
    need(phase5bo_result.get("policies", {}).get("frozen_external_reference", {}).get("correct") == 14
         and phase5bo_result.get("policies", {}).get("improved_candidate", {}).get("correct") == 14,
         "historical Phase5BO result changed; preserve it")

    protocol = _load_protocol(ROOT)
    advisories, registries = _load_evidence(ROOT, protocol)
    need(len(advisories) == 6 and len(registries) == 6, "Phase5BO snapshot coverage changed")
    historical_by_case = {case["case_id"]: case for case in phase5bo_result["cases"]}
    need(len(historical_by_case) == 14, "Phase5BO historical case count changed")

    cases = []
    for case in protocol["cases"]:
        target = case["target"]
        advisory_id = case["advisory_id"]
        reference = case["reference"]["label"]
        need(advisory_id in advisories, f"missing pinned advisory: {advisory_id}")
        need(reference in ("APPLICABLE", "INAPPLICABLE"), "invalid Phase5BO reference label")
        decision = production_decision(advisories[advisory_id], target)
        historical = historical_by_case.get(case["case_id"])
        need(historical is not None, "Phase5BO historical case identity missing")
        need(historical["target"] == target and historical["reference_label"] == reference,
             "Phase5BO historical case mapping changed")
        cases.append({
            "case_id": case["case_id"],
            "target": target,
            "advisory_id": advisory_id,
            "reference_label": reference,
            "production_core_decision": decision,
            "production_core_correct": decision == reference,
            "phase5bo_candidate_decision": historical["candidate_decision"],
            "phase5bo_candidate_correct": historical["candidate_correct"],
        })

    correct = sum(row["production_core_correct"] for row in cases)
    candidate_correct = sum(row["phase5bo_candidate_correct"] for row in cases)
    improvements = [
        row["case_id"] for row in cases
        if row["phase5bo_candidate_correct"] is False and row["production_core_correct"] is True
    ]
    regressions = [
        row["case_id"] for row in cases
        if row["phase5bo_candidate_correct"] is True and row["production_core_correct"] is False
    ]
    unknown = [row["case_id"] for row in cases if row["production_core_decision"] == "UNKNOWN_OR_INSUFFICIENT"]
    recomputed_prerelease_cases = sum(1 for case in cases if _is_prerelease_target(case["target"]))
    historical_prerelease_cases = phase5bo_result.get("coverage", {}).get("prerelease_cases")
    original_prerelease_cases = phase5bo_result.get("metadata_correction", {}).get(
        "previous_prerelease_cases", historical_prerelease_cases
    )

    return {
        "status": "PHASE5EC_PRODUCTION_CORE_RETROSPECTIVE_REPLAY",
        "protocol": PHASE5EC_PROTOCOL_PATH,
        "inputs": {
            "phase5bo_protocol_git_blob_sha1": PINNED_BLOBS[PHASE5BO_PROTOCOL_PATH],
            "phase5bo_result_git_blob_sha1": PINNED_BLOBS[PHASE5BO_RESULT_PATH],
            "phase5bo_module_git_blob_sha1": PINNED_BLOBS["src/falsum/phase5bo_ecosystem_semantics.py"],
            "production_osv_module_git_blob_sha1": PINNED_BLOBS["src/falsum/osv.py"],
            "advisory_snapshots_sha256_verified": len(advisories),
            "registry_snapshots_sha256_verified": len(registries),
            "frozen_cases_replayed": len(cases),
        },
        "coverage": {
            "cases": len(cases),
            "additional_unseen_cases_in_original_phase5bo": protocol["dataset"]["additional_cases"],
            "regression_cases_in_original_phase5bo": protocol["dataset"]["regression_cases"],
            "ecosystems": protocol["registries"] and {
                "PyPI": sum(1 for c in cases if c["target"]["ecosystem"] == "PyPI"),
                "npm": sum(1 for c in cases if c["target"]["ecosystem"] == "npm"),
            },
            "prerelease_cases": recomputed_prerelease_cases,
            "phase5bo_reported_prerelease_cases": historical_prerelease_cases,
            "phase5bo_original_prerelease_cases_before_metadata_correction": original_prerelease_cases,
        },
        "policies": {
            "phase5bo_historical_candidate": {
                "correct": candidate_correct, "incorrect": len(cases) - candidate_correct, "denominator": len(cases)
            },
            "production_osv_core": {
                "correct": correct, "incorrect": len(cases) - correct, "denominator": len(cases)
            },
        },
        "diagnostics": {
            "phase5bo_prerelease_count_metadata_correction": {
                "historical_reported_count": original_prerelease_cases,
                "corrected_reported_count": recomputed_prerelease_cases,
                "recomputed_pep440_semver_count": recomputed_prerelease_cases,
                "missed_case_ids": [
                    c["case_id"] for c in cases
                    if c["target"]["ecosystem"] == "PyPI"
                    and c["target"]["version"] == "0.6c11"
                ],
                "reason": "The Phase5BO count predicate did not recognize the PEP 440 'c' prerelease alias used by setuptools@0.6c11. This corrects coverage metadata only; it does not alter case labels or decisions."
            },
            "historical_candidate_misses_corrected": improvements,
            "historical_candidate_correct_cases_regressed": regressions,
            "production_core_unknown_cases": unknown,
        },
        "cases": cases,
        "interpretation": {
            "retrospective_same_cohort": True,
            "new_independent_holdout": False,
            "independent_human_appsec_gold": False,
            "historical_phase5bo_result_modified": False,
            "production_core_exercised": True,
            "live_registry_reads": False,
            "summary": (
                "This offline replay applies FALSUM's production osv.version_status resolver to the "
                "same 14 frozen Phase5BO cases. It is a cross-implementation retrospective check, "
                "not a new holdout or human AppSec gold."
            ),
        },
        "limits": [
            "The 14 Phase5BO cases were already evaluated by the separate improved candidate; this is a retrospective cross-implementation check.",
            "The 12 additional cases are unseen relative to the Phase5BN cohort but not unseen to the Phase5BO project evaluation.",
            "Reference labels are source-derived external version-applicability labels, not human semantic AppSec gold.",
            "No exploitability, deployment safety, security clearance, customer adoption or superiority claim is inferred.",
            "The historical Phase5BO 14/14 result remains unchanged.",
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        report = run_replay()
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    except Exception as exc:
        parser.exit(1, f"PHASE5EC PRODUCTION CORE REPLAY FAILED CLOSED: {str(exc)[:400]}\n")
    print(f"PHASE5EC production core replay: {report['policies']['production_osv_core']['correct']}/14")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
