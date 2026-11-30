#!/usr/bin/env python3
"""Fail-closed provenance audit for the pinned Touchstone public corpus.

This phase authenticates source bytes and checks aggregate metadata. It does not
copy raw provider answers into FALSUM, run provider inference, or calculate a
FALSUM benchmark score.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PROTOCOL = ROOT / "data" / "phase5du-touchstone-provenance-protocol.json"


class AuditError(RuntimeError):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AuditError(message)


def git_blob_sha1(data: bytes) -> str:
    header = b"blob " + str(len(data)).encode("ascii") + b"\0"
    return hashlib.sha1(header + data).hexdigest()


def read_pinned(repo: Path, spec: dict[str, Any]) -> bytes:
    relative = Path(spec["path"])
    require(not relative.is_absolute() and ".." not in relative.parts, f"unsafe source path: {relative}")
    candidate = repo / relative
    require(candidate.is_file() and not candidate.is_symlink(), f"missing or unsafe source file: {relative}")
    data = candidate.read_bytes()
    actual = git_blob_sha1(data)
    require(actual == spec["git_blob_sha1"], f"Git blob mismatch for {relative}: {actual}")
    return data


def current_commit(repo: Path) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def authority_scores(metrics: dict[str, Any]) -> dict[str, list[float]]:
    """Return v3 scores split by NVD-primary versus every secondary metric."""
    result = {"nvd_primary": [], "secondary": []}
    for family, entries in metrics.items():
        if not family.startswith("cvssMetricV3"):
            continue
        if not isinstance(entries, list):
            raise AuditError(f"malformed metrics family: {family}")
        for entry in entries:
            if not isinstance(entry, dict) or not isinstance(entry.get("cvssData"), dict):
                raise AuditError(f"malformed metric entry in {family}")
            score = entry["cvssData"].get("baseScore")
            if not isinstance(score, (int, float)) or isinstance(score, bool):
                raise AuditError(f"malformed base score in {family}")
            if entry.get("source") == "nvd@nist.gov" and entry.get("type") == "Primary":
                result["nvd_primary"].append(float(score))
            else:
                result["secondary"].append(float(score))
    for values in result.values():
        values.sort()
    return result


def audit(
    repo: Path,
    protocol_path: Path = DEFAULT_PROTOCOL,
) -> dict[str, Any]:
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    source = protocol["external_source"]
    expected_commit = source["commit"]
    actual_commit = current_commit(repo)
    require(actual_commit == expected_commit, f"Touchstone commit mismatch: {actual_commit}")

    contents: dict[str, bytes] = {}
    source_hashes = []
    for spec in source["audited_files"]:
        contents[spec["path"]] = read_pinned(repo, spec)
        source_hashes.append({"path": spec["path"], "git_blob_sha1": spec["git_blob_sha1"]})
    truth_specs = source["nvd_truth_files"]
    for spec in truth_specs:
        contents[spec["path"]] = read_pinned(repo, spec)
        source_hashes.append({"path": spec["path"], "git_blob_sha1": spec["git_blob_sha1"]})

    labels = json.loads(contents["results/reality_labels.json"])
    require(isinstance(labels, dict), "published labels are not a JSON object")
    triage = [row for row in labels.values() if row.get("intent") == "VULNERABILITY_TRIAGE_GENERAL"]
    require(len(labels) == protocol["published_corpus"]["label_records"], "label-record count changed")
    require(len(triage) == protocol["published_corpus"]["vulnerability_triage_records"], "triage-record count changed")
    require(len({json.dumps(row.get("params"), sort_keys=True) for row in triage}) == protocol["published_corpus"]["vulnerability_triage_parameter_groups"], "triage parameter-group count changed")
    label_counts: dict[str, int] = {}
    for row in triage:
        label = row.get("label")
        label_counts[label] = label_counts.get(label, 0) + 1
    require(label_counts == protocol["published_corpus"]["vulnerability_triage_labels"], f"triage labels changed: {label_counts}")

    report = json.loads(contents["results/reality_v1.json"])
    triage_report = report["intents"]["VULNERABILITY_TRIAGE_GENERAL"]
    require(triage_report["n_answers"] == len(triage), "aggregate report answer count disagrees with labels")
    require(triage_report["n_correct"] == label_counts["correct"], "aggregate report correct count disagrees with labels")

    reality_source = contents["bench/reality.py"].decode("utf-8")
    required_markers = (
        "def nvd_scores(cve):",
        "for k in m if k.startswith(\"cvssMetricV3\")",
        "x[\"cvssData\"][\"baseScore\"]",
        "def check_vuln(params, ans):",
    )
    for marker in required_markers:
        require(marker in reality_source, f"Touchstone vulnerability parser contract changed: missing {marker}")

    authority_rows = []
    disagreement_cases = []
    no_primary_cases = []
    secondary_cases = []
    for spec in truth_specs:
        document = json.loads(contents[spec["path"]])
        vulnerabilities = document.get("vulnerabilities")
        require(isinstance(vulnerabilities, list) and len(vulnerabilities) == 1, f"unexpected NVD shape for {spec['cve']}")
        metrics = vulnerabilities[0]["cve"]["metrics"]
        split = authority_scores(metrics)
        secondary = split["secondary"]
        if split["nvd_primary"]:
            primary = split["nvd_primary"]
        else:
            primary = []
            no_primary_cases.append(spec["cve"])
        if split["secondary"]:
            secondary_cases.append(spec["cve"])
        if primary and secondary and set(primary) != set(secondary):
            disagreement_cases.append(spec["cve"])
        authority_rows.append({"cve": spec["cve"], "nvd_primary_v3_scores": primary, "secondary_v3_scores": split["secondary"]})

    expected_policy = protocol["cvss_authority_policy"]
    require(len(no_primary_cases) == len(expected_policy["cases_without_nvd_primary_v31"]), "NVD-primary case count changed")
    require(sorted(no_primary_cases) == sorted(expected_policy["cases_without_nvd_primary_v31"]), "NVD-primary case roster changed")
    require(sorted(disagreement_cases) == sorted(expected_policy["cases_with_authority_score_disagreement"]), "authority-disagreement roster changed")

    return {
        "schema_version": 1,
        "status": "PHASE5DU_TOUCHSTONE_PROVENANCE_AUDIT_OK",
        "external_source": {
            "repository": source["repository"],
            "commit": actual_commit,
            "license": source["license_file"]["declared_license"],
            "authenticated_file_count": len(source_hashes),
            "source_files": source_hashes,
        },
        "published_corpus": {
            "label_records": len(labels),
            "vulnerability_triage_records": len(triage),
            "vulnerability_triage_parameter_groups": len({json.dumps(row.get("params"), sort_keys=True) for row in triage}),
            "labels": label_counts,
            "blind_holdout": False,
            "private_anjoman_overlap": "UNKNOWN",
        },
        "cvss_authority": {
            "cases": len(authority_rows),
            "cases_with_nvd_primary_v31": len(authority_rows) - len(no_primary_cases),
            "cases_without_nvd_primary_v31": no_primary_cases,
            "cases_with_secondary_v3_metrics": len(secondary_cases),
            "cases_with_authority_score_disagreement": disagreement_cases,
            "touchstone_score_filter_is_authority_agnostic": True,
            "rows": authority_rows,
        },
        "decision": protocol["decision"],
        "interpretation": {
            "security_review_general_reuse": False,
            "raw_provider_answers_reused": False,
            "accuracy_or_error_rate_calculated": False,
            "provider_identity_independently_attested": False,
            "independent_appsec_gold": False,
            "telegraph_ranking_improvement": False,
            "telegraph_material_acceptance": False,
            "external_adoption": False,
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--protocol", type=Path, default=DEFAULT_PROTOCOL)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        require(args.repo.is_dir(), "Touchstone checkout directory does not exist")
        require(args.out.suffix == ".json" and not args.out.exists() and not args.out.is_symlink(), "output must be a fresh JSON path")
        result = audit(args.repo, args.protocol)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("x", encoding="utf-8", newline="\n") as handle:
            json.dump(result, handle, indent=2, sort_keys=True, allow_nan=False)
            handle.write("\n")
        print(json.dumps({
            "status": result["status"],
            "label_records": result["published_corpus"]["label_records"],
            "triage_records": result["published_corpus"]["vulnerability_triage_records"],
            "nvd_primary_cases": result["cvss_authority"]["cases_with_nvd_primary_v31"],
            "authority_disagreement_cases": len(result["cvss_authority"]["cases_with_authority_score_disagreement"]),
            "raw_payload_reuse": result["interpretation"]["raw_provider_answers_reused"],
        }, sort_keys=True))
        return 0
    except (OSError, ValueError, TypeError, KeyError, subprocess.CalledProcessError, AuditError) as exc:
        parser.exit(1, "PHASE5DU FAIL-CLOSED TOUCHSTONE AUDIT: " + str(exc)[:300] + "\n")


if __name__ == "__main__":
    raise SystemExit(main())
