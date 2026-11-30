"""Phase5EB: retrospective replay through FALSUM's production OSV resolver.

This replays the already-frozen Phase5BN cohort. It does not create a new
holdout, alter Phase5BN labels, or claim independent human AppSec gold.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

from .osv import version_status

ROOT = Path(__file__).resolve().parents[2]
PROTOCOL_PATH = "data/phase5bn-corrected-independent-holdout-protocol.json"
HISTORICAL_RESULT_PATH = "data/phase5bn-corrected-independent-holdout-result.json"
PHASE5EB_PROTOCOL_PATH = "data/phase5eb-production-core-replay-protocol.json"
ADVISORY_BASE = "https://raw.githubusercontent.com/github/advisory-database/76955defc62d048f8f7cc68bc39a2f6dd1899ebe/"
MAX_BYTES = 8_000_000

PINNED_BLOBS = {
    PROTOCOL_PATH: "7473089995aafcbe41c3ffbf351202f6302bb648",
    PHASE5EB_PROTOCOL_PATH: "b3e383eee078fd94599b3b61a7add6ce245f0048",
    HISTORICAL_RESULT_PATH: "1a693a7449e083e654b4dec7f0764e09166ad777",
    "src/falsum/osv.py": "b5bde26f2e38d97941d3f238e795dbfe4aec003b",
    "src/falsum/phase5bm_independent_balanced_holdout.py": "10f02391da3cb945cd63285bfdd88b634cebc090",
    "src/falsum/phase5bn_corrected_independent_holdout.py": "33069a49c7d9aea5b40a62ad89af63564c2de0ad",
}

APPLICABLE = "APPLICABLE"
INAPPLICABLE = "INAPPLICABLE"
UNKNOWN = "UNKNOWN_OR_INSUFFICIENT"
STATUS_MAP = {"affected": APPLICABLE, "unaffected": INAPPLICABLE, "unknown": UNKNOWN}


class ProductionCoreReplayError(ValueError):
    """Raised when pinned retrospective evidence cannot be verified."""


def need(condition: bool, message: str) -> None:
    if not condition:
        raise ProductionCoreReplayError(message)


def git_blob_sha(raw: bytes) -> str:
    header = b"blob " + str(len(raw)).encode("ascii") + b"\0"
    return hashlib.sha1(header + raw).hexdigest()


def _unique_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    output: dict[str, object] = {}
    for key, value in pairs:
        need(key not in output, "duplicate JSON key")
        output[key] = value
    return output


def strict_json(raw: bytes, label: str) -> Any:
    try:
        return json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=_unique_pairs)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ProductionCoreReplayError(f"invalid JSON: {label}") from exc


def _read_pinned_json(path: str) -> dict[str, Any]:
    raw = (ROOT / path).read_bytes()
    expected = PINNED_BLOBS[path]
    need(git_blob_sha(raw) == expected, f"pinned Git blob changed: {path}")
    value = strict_json(raw, path)
    need(isinstance(value, dict), f"expected JSON object: {path}")
    return value


def _fetch_advisory(record: dict[str, Any]) -> dict[str, Any]:
    path = record.get("advisory_path")
    need(isinstance(path, str) and path.startswith("advisories/github-reviewed/"),
         "invalid pinned advisory path")
    url = ADVISORY_BASE + path
    request = Request(
        url,
        headers={"Accept": "application/json", "User-Agent": "FALSUM-phase5eb-production-core/1.0"},
    )
    try:
        with urlopen(request, timeout=40) as response:
            need(response.status == 200 and response.geturl() == url,
                 f"pinned advisory unavailable or redirected: {record.get('id')}")
            raw = response.read(MAX_BYTES + 1)
    except Exception as exc:
        raise ProductionCoreReplayError(f"pinned advisory fetch failed: {record.get('id')}") from exc
    need(0 < len(raw) <= MAX_BYTES, "pinned advisory exceeds byte cap")
    need(hashlib.sha256(raw).hexdigest() == record.get("advisory_sha256"),
         f"pinned advisory SHA-256 mismatch: {record.get('id')}")
    advisory = strict_json(raw, str(record.get("id")))
    need(advisory.get("id") == record.get("id"), "advisory identity mismatch")
    need(advisory.get("database_specific", {}).get("github_reviewed") is True,
         "advisory is not GitHub-reviewed")
    matches = [
        row for row in advisory.get("affected", [])
        if isinstance(row, dict)
        and isinstance(row.get("package"), dict)
        and row["package"].get("ecosystem") == record.get("ecosystem")
        and row["package"].get("name") == record.get("package")
    ]
    need(bool(matches), f"advisory package identity mismatch: {record.get('id')}")
    return advisory


def production_decision(advisory: dict[str, Any], target: dict[str, str]) -> str:
    status = version_status(
        advisory,
        target.get("ecosystem", ""),
        target.get("package", ""),
        target.get("version", ""),
    )
    need(status in STATUS_MAP, "production resolver returned an unknown status value")
    return STATUS_MAP[status]


def _load_inputs() -> tuple[dict[str, Any], dict[str, Any]]:
    phase5eb_protocol = _read_pinned_json(PHASE5EB_PROTOCOL_PATH)
    need(phase5eb_protocol.get("status") == "PHASE5EB_PRODUCTION_CORE_RETROSPECTIVE_REPLAY_PROTOCOL_FROZEN",
         "Phase5EB replay protocol status changed")
    need(phase5eb_protocol.get("scope", {}).get("cases") == 24
         and phase5eb_protocol.get("scope", {}).get("advisories") == 12,
         "Phase5EB replay scope changed")
    need(phase5eb_protocol.get("pinned_inputs", {}).get("phase5bn_protocol_git_blob_sha1") == PINNED_BLOBS[PROTOCOL_PATH]
         and phase5eb_protocol.get("pinned_inputs", {}).get("phase5bn_result_git_blob_sha1") == PINNED_BLOBS[HISTORICAL_RESULT_PATH]
         and phase5eb_protocol.get("pinned_inputs", {}).get("production_osv_module_git_blob_sha1") == PINNED_BLOBS["src/falsum/osv.py"],
         "Phase5EB pinned input contract changed")
    protocol = _read_pinned_json(PROTOCOL_PATH)
    historical = _read_pinned_json(HISTORICAL_RESULT_PATH)
    need(protocol.get("status") == "PHASE5BN_CORRECTED_INDEPENDENT_LABEL_HOLDOUT_FROZEN",
         "Phase5BN protocol status changed")
    need(protocol.get("schema_version") == 2, "unexpected Phase5BN protocol schema")
    need(protocol.get("dataset", {}).get("advisory_commit") == ADVISORY_BASE.split("/")[-2],
         "Phase5BN advisory commit changed")
    need(historical.get("protocol") == PROTOCOL_PATH, "historical result protocol pointer changed")
    need(historical.get("package_versions_verified_from_pinned_registry_metadata") is True,
         "historical registry-version verification is missing")
    need(len(protocol.get("records", [])) == 12, "Phase5BN source record count changed")
    need(len(historical.get("cases", [])) == 24, "Phase5BN case count changed")
    return protocol, historical


def run_replay() -> dict[str, Any]:
    protocol, historical = _load_inputs()
    records_by_target: dict[tuple[str, str, str], dict[str, Any]] = {}
    for record in protocol["records"]:
        need(isinstance(record.get("verified_versions"), list)
             and len(record["verified_versions"]) == 2,
             "invalid frozen package version pair")
        for version in record["verified_versions"]:
            key = (record["ecosystem"], record["package"], version)
            need(key not in records_by_target, "duplicate frozen target mapping")
            records_by_target[key] = record

    advisories = {record["id"]: _fetch_advisory(record) for record in protocol["records"]}
    cases = []
    for case in historical["cases"]:
        target = case.get("target")
        need(isinstance(target, dict), "historical case has no target")
        key = (target.get("ecosystem"), target.get("package"), target.get("version"))
        record = records_by_target.get(key)
        need(record is not None, f"target not found in frozen source roster: {key}")
        decision = production_decision(advisories[record["id"]], target)
        reference = case.get("reference_label")
        need(reference in (APPLICABLE, INAPPLICABLE), "invalid frozen reference label")
        cases.append({
            "case_id": case["case_id"],
            "target": target,
            "advisory_id": record["id"],
            "reference_label": reference,
            "production_core_decision": decision,
            "production_core_correct": decision == reference,
            "historical_phase5bn_decision": case.get("falsum_decision"),
            "historical_phase5bn_correct": case.get("falsum_correct"),
        })

    correct = sum(row["production_core_correct"] for row in cases)
    historical_policy = historical.get("policies", {}).get("falsum", {})
    historical_correct = historical_policy.get("correct")
    historical_denominator = historical_policy.get("denominator")
    need(historical_correct == 22 and historical_denominator == 24,
         "historical Phase5BN result changed; preserve the original negative result")
    improved = [
        row["case_id"] for row in cases
        if row["historical_phase5bn_correct"] is False and row["production_core_correct"] is True
    ]
    regressions = [
        row["case_id"] for row in cases
        if row["historical_phase5bn_correct"] is True and row["production_core_correct"] is False
    ]
    unknown = [row["case_id"] for row in cases if row["production_core_decision"] == UNKNOWN]

    return {
        "status": "PHASE5EB_PRODUCTION_CORE_RETROSPECTIVE_REPLAY",
        "protocol": PHASE5EB_PROTOCOL_PATH,
        "historical_phase5bn_inputs": {
            "protocol_path": PROTOCOL_PATH,
            "protocol_git_blob_sha1": PINNED_BLOBS[PROTOCOL_PATH],
            "result_path": HISTORICAL_RESULT_PATH,
            "result_git_blob_sha1": PINNED_BLOBS[HISTORICAL_RESULT_PATH],
            "production_osv_module_git_blob_sha1": PINNED_BLOBS["src/falsum/osv.py"],
            "historical_candidate_module_git_blob_sha1": PINNED_BLOBS["src/falsum/phase5bm_independent_balanced_holdout.py"],
            "historical_phase5bn_module_git_blob_sha1": PINNED_BLOBS["src/falsum/phase5bn_corrected_independent_holdout.py"],
            "advisory_commit": protocol["dataset"]["advisory_commit"],
            "advisories_sha256_verified": len(advisories),
            "frozen_cases_replayed": len(cases),
        },
        "policies": {
            "historical_phase5bn_candidate": {
                "correct": historical_correct,
                "incorrect": historical_denominator - historical_correct,
                "denominator": historical_denominator,
            },
            "production_osv_core": {
                "correct": correct,
                "incorrect": len(cases) - correct,
                "denominator": len(cases),
            },
        },
        "diagnostics": {
            "historical_misses_corrected_by_production_core": improved,
            "historical_correct_cases_regressed_by_production_core": regressions,
            "production_core_unknown_cases": unknown,
        },
        "cases": cases,
        "interpretation": {
            "retrospective_same_cohort": True,
            "new_independent_holdout": False,
            "independent_human_appsec_gold": False,
            "historical_phase5bn_result_modified": False,
            "production_core_exercised": True,
            "summary": (
                "This is a retrospective replay of the same 24 frozen Phase5BN cases using "
                "FALSUM's production osv.version_status resolver. It diagnoses whether the "
                "historical candidate adapter, rather than the production resolver, caused "
                "the two prerelease abstentions. It is not a new holdout or human AppSec gold."
            ),
        },
        "limits": [
            "The 24 cases were already observed in Phase5BN; this replay is diagnostic, not independent holdout evidence.",
            "Reference labels are external registry/version applicability labels, not human semantic AppSec gold.",
            "No exploitability, deployment safety, security clearance, customer adoption or superiority claim is inferred.",
            "The historical Phase5BN 22/24 result remains unchanged and must continue to be reported as originally recorded.",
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
        parser.exit(1, f"PHASE5EB PRODUCTION CORE REPLAY FAILED CLOSED: {str(exc)[:400]}\\n")
    print(f"PHASE5EB production core replay: {report['policies']['production_osv_core']['correct']}/24")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
