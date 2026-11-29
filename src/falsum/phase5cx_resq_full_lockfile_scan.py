"""Full pinned ResQ Cargo.lock × RustSec package-version compatibility audit.

This is a source-bound application replay, not exploitability or reachability
analysis. The selection roster is derived only from the frozen lockfile and
RustSec database commit, never from candidate output.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tomllib

from .phase5aj_cross_app_evidence import git_blob
from .phase5by_resq_rustsec_advisory_expansion import (
    APPLICABLE,
    INAPPLICABLE,
    UNKNOWN,
    _candidate_range_matches,
    _load_lockfile,
)
from .phase5m_real_source_sensitive_model import ROOT

PROTOCOL_BLOB = "3938f952a6617f239642809412496ae746fd82ca"
BASELINE_REPORT_SHA256 = "fcd77ef9fd48c0ba2380b785d93e54761f9746ed9658711f5acf7b977abbb135"
FRONTMATTER = re.compile(r"(?s)\A`{3}toml\s*\n(.*?)\n`{3}\s*(?:\n|\Z)")
ADVISORY_PATH = re.compile(r"^crates/([^/]+)/(RUSTSEC-\d{4}-\d{4})\.md$")


class FullLockfileScanError(RuntimeError):
    """Frozen source, roster or replay integrity failure."""


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise FullLockfileScanError(message)


def _load_protocol(root: Path = ROOT) -> dict:
    raw = (root / "data/phase5cx-resq-full-lockfile-scan-protocol.json").read_bytes()
    _require(git_blob(raw) == PROTOCOL_BLOB, "Phase5CX frozen protocol changed")
    protocol = json.loads(raw.decode("utf-8", "strict"))
    _require(protocol.get("status") == "PHASE5CX_RESQ_FULL_LOCKFILE_SCAN_FROZEN",
             "unexpected Phase5CX protocol status")
    _require(protocol.get("frozen_before_candidate_implementation") is True,
             "Phase5CX protocol was not frozen before candidate implementation")
    _require(protocol.get("selection", {}).get("candidate_dependent_filtering") is False,
             "candidate-dependent source selection is forbidden")
    _require(protocol.get("selection", {}).get("baseline_dependent_filtering") is False,
             "baseline-dependent source selection is forbidden")
    return protocol


def _git(db_dir: Path, *args: str, binary: bool = False):
    result = subprocess.run(
        ["git", "-C", str(db_dir), *args],
        capture_output=True,
        check=False,
    )
    _require(result.returncode == 0,
             "RustSec git command failed: " + result.stderr.decode("utf-8", "replace")[-600:])
    return result.stdout if binary else result.stdout.decode("utf-8", "strict").strip()


def _parse_advisory(raw: bytes, *, expected_id: str, expected_package: str) -> dict:
    text = raw.decode("utf-8", "strict")
    match = FRONTMATTER.match(text)
    _require(match is not None, "RustSec TOML frontmatter missing: " + expected_id)
    metadata = tomllib.loads(match.group(1))
    advisory = metadata.get("advisory")
    _require(isinstance(advisory, dict), "RustSec advisory identity missing: " + expected_id)
    _require(advisory.get("id") == expected_id, "RustSec advisory ID mismatch: " + expected_id)
    _require(advisory.get("package") == expected_package,
             "RustSec package/path mismatch: " + expected_id)
    versions = metadata.get("versions", {})
    if versions is None:
        versions = {}
    _require(isinstance(versions, dict), "RustSec versions table malformed: " + expected_id)
    normalized = {}
    for field in ("patched", "unaffected"):
        values = versions.get(field, [])
        _require(isinstance(values, list) and all(isinstance(x, str) and x for x in values),
                 "RustSec versions." + field + " malformed: " + expected_id)
        normalized[field] = values
    informational = metadata.get("informational") or advisory.get("informational")
    withdrawn = metadata.get("withdrawn") or advisory.get("withdrawn")
    return {
        "id": expected_id,
        "package": expected_package,
        "versions": normalized,
        "informational": informational,
        "withdrawn": withdrawn,
    }


def _tree_advisories(db_dir: Path, protocol: dict, root: Path = ROOT) -> tuple[list[dict], dict]:
    db_dir = db_dir.resolve()
    _require(db_dir.is_dir() and (db_dir / ".git").exists(),
             "RustSec database must be a local git checkout")
    actual_commit = _git(db_dir, "rev-parse", "HEAD")
    expected_commit = protocol["advisory_database"]["commit"]
    _require(actual_commit == expected_commit,
             "RustSec database commit differs from the frozen protocol")
    raw_tree = _git(db_dir, "ls-tree", "-r", "-z", "HEAD", "--", "crates", binary=True)
    package_versions_raw, package_map = _load_lockfile(root, protocol)
    _require(git_blob(package_versions_raw) == protocol["application"]["lockfile_git_blob"],
             "ResQ Cargo.lock differs from the frozen Git blob")
    package_occurrences = {
        key: len(rows) for key, rows in package_map.items()
    }
    package_names = {name for name, _ in package_map}
    package_version_count = len(package_map)
    lockfile_registry_occurrences = sum(package_occurrences.values())

    advisories = []
    excluded_informational = 0
    excluded_withdrawn = 0
    for record in raw_tree.split(b"\0"):
        if not record:
            continue
        meta, raw_path = record.split(b"\t", 1)
        mode, kind, blob = meta.decode("ascii").split(" ")
        path = raw_path.decode("utf-8", "strict")
        match = ADVISORY_PATH.fullmatch(path)
        if kind != "blob" or match is None:
            continue
        expected_package, expected_id = match.groups()
        raw = (db_dir / path).read_bytes()
        actual_blob = git_blob(raw)
        _require(actual_blob == blob, "RustSec working-tree bytes differ from pinned Git blob: " + path)
        parsed = _parse_advisory(raw, expected_id=expected_id, expected_package=expected_package)
        if parsed["withdrawn"]:
            excluded_withdrawn += 1
            continue
        if parsed["informational"]:
            excluded_informational += 1
            continue
        if parsed["package"] not in package_names:
            continue
        advisories.append({
            "id": parsed["id"],
            "package": parsed["package"],
            "path": path,
            "blob": blob,
            "versions": parsed["versions"],
        })
    advisories.sort(key=lambda x: (x["package"], x["id"]))
    package_versions = [
        {"package": name, "version": version, "lockfile_occurrences": package_occurrences[(name, version)]}
        for name, version in sorted(package_map)
    ]
    pairs = []
    advisories_by_package = {}
    for advisory in advisories:
        advisories_by_package.setdefault(advisory["package"], []).append(advisory)
    prior_ids = set(protocol["prior_used_advisory_ids"])
    for package_row in package_versions:
        for advisory in advisories_by_package.get(package_row["package"], []):
            pairs.append({
                "package": package_row["package"],
                "version": package_row["version"],
                "advisory_id": advisory["id"],
                "advisory_path": advisory["path"],
                "advisory_blob": advisory["blob"],
                "versions": advisory["versions"],
                "lockfile_occurrences": package_row["lockfile_occurrences"],
                "prior_used_calibration": advisory["id"] in prior_ids,
            })
    roster = {
        "status": "PHASE5CX_SOURCE_ROSTER",
        "protocol_blob": PROTOCOL_BLOB,
        "application_commit": protocol["application"]["commit"],
        "lockfile_git_blob": protocol["application"]["lockfile_git_blob"],
        "rustsec_commit": actual_commit,
        "lockfile_registry_occurrences": lockfile_registry_occurrences,
        "unique_registry_package_versions": package_version_count,
        "unique_registry_packages": len(package_names),
        "matched_active_security_advisories": len(advisories),
        "excluded_informational_advisories": excluded_informational,
        "excluded_withdrawn_advisories": excluded_withdrawn,
        "selected_package_advisory_pairs": len(pairs),
        "prior_used_calibration_pair_count": sum(x["prior_used_calibration"] for x in pairs),
        "novel_pair_count": sum(not x["prior_used_calibration"] for x in pairs),
        "advisories": advisories,
        "package_versions": package_versions,
        "pairs": pairs,
    }
    manifest = {
        "rustsec_commit": actual_commit,
        "advisory_file_count": sum(
            1 for record in raw_tree.split(b"\0")
            if record and ADVISORY_PATH.fullmatch(record.split(b"\t", 1)[1].decode("utf-8", "strict"))
        ),
        "matched_advisory_count": len(advisories),
        "unique_registry_package_versions": package_version_count,
        "selected_pair_count": len(pairs),
    }
    roster["manifest"] = manifest
    canonical = json.dumps(roster, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    roster["sha256"] = hashlib.sha256(canonical).hexdigest()
    return pairs, roster


def build_roster(db_dir: Path, root: Path = ROOT) -> dict:
    protocol = _load_protocol(root)
    _, roster = _tree_advisories(db_dir, protocol, root)
    return roster


def _write_once(path: Path, payload: dict) -> None:
    _require(path.suffix == ".json" and not path.exists() and not path.is_symlink(),
             "output must be a fresh write-once JSON file")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(payload, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")


def _range_status(version: str, ranges: list[str], evaluator) -> str:
    if not ranges:
        return APPLICABLE
    matched = False
    unsupported = False
    for requirement in ranges:
        result = evaluator(version, requirement)
        if result is None:
            unsupported = True
        elif result:
            matched = True
    if matched:
        return INAPPLICABLE
    if unsupported:
        return UNKNOWN
    return APPLICABLE


def _node_batch(checks: list[dict]) -> list[bool | None]:
    node_path = os.environ.get("FALSUM_PHASE5BO_NODE_PATH")
    _require(bool(node_path), "pinned semver@7.8.6 NODE_PATH is required")
    script = r"""
const semver = require("semver");
let raw = "";
process.stdin.on("data", chunk => raw += chunk);
process.stdin.on("end", () => {
  try {
    const rows = JSON.parse(raw);
    const results = rows.map(row => {
      try {
        const range = semver.validRange(row.requirement, { includePrerelease: true });
        if (range === null) return null;
        return semver.satisfies(row.version, range, { includePrerelease: true });
      } catch (_) {
        return null;
      }
    });
    process.stdout.write(JSON.stringify(results));
  } catch (_) {
    process.exitCode = 2;
  }
});
"""
    result = subprocess.run(
        ["node", "-e", script],
        input=json.dumps(checks, separators=(",", ":")),
        text=True,
        capture_output=True,
        env={**os.environ, "NODE_PATH": node_path},
        check=False,
    )
    _require(result.returncode == 0, "semver batch reference failed: " + result.stderr[-600:])
    values = json.loads(result.stdout)
    _require(isinstance(values, list) and len(values) == len(checks),
             "semver batch reference returned the wrong number of rows")
    _require(all(value is None or isinstance(value, bool) for value in values),
             "semver batch reference returned an invalid status")
    return values


def _metrics(rows: list[dict], method: str) -> dict:
    baseline_key = "cargo_audit"
    accepted = sum(row[method] == APPLICABLE for row in rows)
    rejected = sum(row[method] == INAPPLICABLE for row in rows)
    abstentions = sum(row[method] == UNKNOWN for row in rows)
    false_acceptances = sum(
        row[method] == APPLICABLE and row[baseline_key] == INAPPLICABLE for row in rows
    )
    false_rejections = sum(
        row[method] == INAPPLICABLE and row[baseline_key] == APPLICABLE for row in rows
    )
    decided = accepted + rejected
    return {
        "sample_size": len(rows),
        "baseline_positive_pairs": sum(row[baseline_key] == APPLICABLE for row in rows),
        "accepted": accepted,
        "rejected": rejected,
        "abstentions": abstentions,
        "coverage": round(decided / len(rows), 6) if rows else 0.0,
        "agreement_with_cargo_audit": sum(row[method] == row[baseline_key] for row in rows),
        "false_acceptances_vs_cargo_audit": false_acceptances,
        "false_rejections_vs_cargo_audit": false_rejections,
        "false_acceptance_rate_among_accepted": round(false_acceptances / accepted, 6) if accepted else None,
        "false_rejection_rate_among_rejected": round(false_rejections / rejected, 6) if rejected else None,
        "selective_accuracy": round((decided - false_acceptances - false_rejections) / decided, 6) if decided else None,
    }


def _load_baseline_report(path: Path, protocol: dict) -> tuple[dict, dict, str]:
    baseline_bytes = path.read_bytes()
    baseline_sha256 = hashlib.sha256(baseline_bytes).hexdigest()
    _require(baseline_sha256 == BASELINE_REPORT_SHA256,
             "pinned prior cargo-audit report JSON hash mismatch")
    report = json.loads(baseline_bytes.decode("utf-8", "strict"))
    baseline = report.get("baseline", {})
    execution = report.get("execution", {})
    interpretation = report.get("interpretation", {})
    command = execution.get("command", [])
    _require(report.get("status") == "PHASE5BX_RESQ_CARGO_AUDIT_BASELINE",
             "pinned prior cargo-audit artifact has an unexpected status")
    _require(report.get("application", {}).get("commit") == protocol["application"]["commit"] and
             report.get("application", {}).get("lockfile_git_blob") == protocol["application"]["lockfile_git_blob"],
             "pinned cargo-audit artifact does not match the frozen ResQ application")
    _require(report.get("advisory_database", {}).get("commit") == protocol["advisory_database"]["commit"],
             "pinned cargo-audit artifact does not match the frozen RustSec database")
    _require(baseline.get("tool") == protocol["baseline"]["cargo_audit"]["tool"] and
             baseline.get("version") == protocol["baseline"]["cargo_audit"]["version"],
             "pinned cargo-audit artifact uses an unexpected tool/version")
    _require(baseline.get("lockfile_dependency_count") == protocol["application"]["prior_cargo_audit_dependency_count"] and
             baseline.get("full_lockfile_vulnerability_count") == protocol["baseline"]["cargo_audit"]["expected_prior_findings"],
             "pinned cargo-audit artifact sample sizes differ from the frozen protocol")
    _require(execution.get("working_directory") == "temporary directory outside the pinned application repository",
             "pinned cargo-audit baseline was not executed in its recorded temporary directory")
    _require(isinstance(command, list) and command[:2] == ["cargo", "audit"] and
             all(flag in command for flag in ("--no-fetch", "--stale", "--no-yanked", "--db", "--file", "--json")),
             "pinned baseline command is not the expected offline full-lockfile cargo-audit invocation")
    _require(interpretation.get("program_source_analysis") is False and
             interpretation.get("full_lockfile_scan_is_falsum") is False and
             interpretation.get("cargo_audit_is_human_appsec_gold") is False,
             "pinned baseline does not preserve its package-only, non-gold limitations")
    findings = baseline.get("full_lockfile_findings", [])
    finding_keys = {
        (row["package"], row["version"], row["advisory_id"])
        for row in findings
    }
    _require(len(finding_keys) == baseline.get("full_lockfile_vulnerability_count"),
             "pinned cargo-audit finding list is incomplete or duplicated")
    return report, baseline, baseline_sha256


def evaluate(db_dir: Path, roster: dict, baseline_report_path: Path, root: Path = ROOT) -> dict:
    protocol = _load_protocol(root)
    provided_sha = roster.get("sha256")
    unhashed_roster = {key: value for key, value in roster.items() if key != "sha256"}
    canonical_roster = json.dumps(
        unhashed_roster, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode()
    _require(isinstance(provided_sha, str) and
             hashlib.sha256(canonical_roster).hexdigest() == provided_sha,
             "pre-candidate source roster hash is invalid")
    _, current_roster = _tree_advisories(db_dir, protocol, root)
    _require(current_roster == roster,
             "source roster differs from the pre-candidate frozen roster")
    _require(roster.get("status") == "PHASE5CX_SOURCE_ROSTER", "invalid Phase5CX roster status")
    pairs = roster["pairs"]
    _require(len(pairs) == roster["selected_package_advisory_pairs"],
             "Phase5CX roster pair count changed")

    baseline_report, baseline_meta, baseline_sha256 = _load_baseline_report(
        baseline_report_path, protocol
    )
    baseline_findings = {
        (row["package"], row["version"], row["advisory_id"])
        for row in baseline_meta["full_lockfile_findings"]
    }
    _require(len(baseline_findings) == baseline_meta.get("full_lockfile_vulnerability_count"),
             "pinned cargo-audit finding list is incomplete or duplicated")
    pair_keys = {(row["package"], row["version"], row["advisory_id"]) for row in pairs}
    unmatched_findings = sorted(baseline_findings - pair_keys)
    _require(not unmatched_findings,
             "cargo-audit produced findings outside the frozen advisory/package roster")

    checks = []
    check_index = {}
    for row in pairs:
        for requirement in row["versions"]["patched"] + row["versions"]["unaffected"]:
            key = (row["version"], requirement)
            if key not in check_index:
                check_index[key] = len(checks)
                checks.append({"version": row["version"], "requirement": requirement})
    reference_values = _node_batch(checks)
    range_reference = {
        key: reference_values[index] for key, index in check_index.items()
    }

    rows = []
    for item in pairs:
        ranges = item["versions"]["patched"] + item["versions"]["unaffected"]
        candidate = _range_status(item["version"], ranges, _candidate_range_matches)
        reference = _range_status(
            item["version"], ranges,
            lambda version, requirement: range_reference[(version, requirement)],
        )
        key = (item["package"], item["version"], item["advisory_id"])
        baseline_status = APPLICABLE if key in baseline_findings else INAPPLICABLE
        rows.append({
            "package": item["package"],
            "version": item["version"],
            "advisory_id": item["advisory_id"],
            "advisory_blob": item["advisory_blob"],
            "prior_used_calibration": item["prior_used_calibration"],
            "falsum_candidate": candidate,
            "semver_7_8_6_reference": reference,
            "cargo_audit": baseline_status,
        })

    novel = [row for row in rows if not row["prior_used_calibration"]]
    calibration = [row for row in rows if row["prior_used_calibration"]]
    for method in ("falsum_candidate", "semver_7_8_6_reference"):
        for row in rows:
            row[method.replace("_candidate", "") + "_vs_cargo_audit"] = (
                row[method] == row["cargo_audit"]
            )
    return {
        "status": "PHASE5CX_RESQ_FULL_LOCKFILE_SCAN_COMPLETED",
        "protocol_blob": PROTOCOL_BLOB,
        "roster_sha256": roster["sha256"],
        "source_manifest": roster["manifest"],
        "application": {
            **protocol["application"],
            "registry_package_versions": roster["unique_registry_package_versions"],
            "registry_dependency_occurrences": roster["lockfile_registry_occurrences"],
        },
        "advisory_database": {
            **protocol["advisory_database"],
            "matched_active_advisories": roster["matched_active_security_advisories"],
            "excluded_informational": roster["excluded_informational_advisories"],
            "excluded_withdrawn": roster["excluded_withdrawn_advisories"],
        },
        "sample_sizes": {
            "applications": 1,
            "unique_registry_package_versions": roster["unique_registry_package_versions"],
            "matched_active_advisories": roster["matched_active_security_advisories"],
            "package_advisory_pairs": len(rows),
            "novel_pairs": len(novel),
            "prior_used_calibration_pairs": len(calibration),
            "cargo_audit_full_lockfile_dependencies": baseline_meta["lockfile_dependency_count"],
            "cargo_audit_full_lockfile_findings": baseline_meta["full_lockfile_vulnerability_count"],
        },
        "methods": {
            "falsum_source_bound": {
                "all_pairs": _metrics(rows, "falsum_candidate"),
                "novel_pairs": _metrics(novel, "falsum_candidate"),
                "prior_calibration": _metrics(calibration, "falsum_candidate"),
            },
            "semver_7_8_6": {
                "all_pairs": _metrics(rows, "semver_7_8_6_reference"),
                "novel_pairs": _metrics(novel, "semver_7_8_6_reference"),
                "prior_calibration": _metrics(calibration, "semver_7_8_6_reference"),
            },
        },
        "baseline_execution": {
            "working_directory": baseline_report["execution"]["working_directory"],
            "command": baseline_report["execution"]["command"],
            "program_source_analysis": baseline_report["interpretation"]["program_source_analysis"],
            "full_lockfile_scan_is_falsum": baseline_report["interpretation"]["full_lockfile_scan_is_falsum"],
        },
        "baseline": {
            "tool": baseline_meta["tool"],
            "version": baseline_meta["version"],
            "dependency_count": baseline_meta["lockfile_dependency_count"],
            "finding_count": baseline_meta["full_lockfile_vulnerability_count"],
            "findings": baseline_meta["full_lockfile_findings"],
            "source_run": "https://github.com/Iniwura/falsum/actions/runs/46129715492",
            "source_artifact_id": 15256809981,
            "source_artifact_zip_sha256": "42b2b8e6b51787afdba97b50c1cd34d7e6e2c5783e15989ffbe0a03ba383e593",
            "source_report_sha256": baseline_sha256,
        },
        "unmatched_baseline_findings": unmatched_findings,
        "rows": rows,
        "limitations": [
            "One ResQ Solana application and one RustSec database commit; not an independent source-family holdout.",
            "The application and RustSec database were already used by Phase5BY; this is a broader full-lockfile replay, not a blind holdout.",
            "cargo-audit and semver@7.8.6 are tool references, not human AppSec gold.",
            "Package-version applicability does not establish source reachability, function use, runtime behavior, exploitability or deployed-binary risk.",
            "Unsupported Cargo VersionReq syntax abstains; no post-result parser tuning or case exclusion occurred.",
            "No ResQ maintainer adoption, independent developer reproduction, Anjoman acceptance, Telegraph ranking change or network improvement is inferred.",
        ],
        "interpretation": {
            "full_application_dependency_security_clearance": False,
            "program_source_analysis": False,
            "function_reachability_analysis": False,
            "exploitability_assessed": False,
            "independent_source_family_holdout": False,
            "human_appsec_gold": False,
            "independent_developer_adoption": False,
            "telegraph_material_acceptance": False,
            "telegraph_ranking_change": False,
            "paid_calls": False,
            "wallet_or_signature_actions": False,
            "external_writes": False,
            "official_submission": False,
            "demo_publication": False,
        },
    }


def _write_once(path: Path, payload: dict) -> None:
    _require(path.suffix == ".json" and not path.exists() and not path.is_symlink(),
             "output must be a fresh write-once JSON file")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(payload, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db-dir", required=True, type=Path)
    parser.add_argument("--roster-out", type=Path)
    parser.add_argument("--roster", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--baseline-report", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.roster_out is not None:
            _write_once(args.roster_out, build_roster(args.db_dir))
            print(json.dumps({"status": "PHASE5CX_SOURCE_ROSTER_FROZEN"}, sort_keys=True))
            return 0
        _require(args.roster is not None and args.out is not None and args.baseline_report is not None,
                 "provide --roster-out or --roster, --out and --baseline-report")
        roster = json.loads(args.roster.read_text(encoding="utf-8"))
        report = evaluate(args.db_dir, roster, args.baseline_report)
        _write_once(args.out, report)
        print(json.dumps({
            "status": report["status"],
            "sample_sizes": report["sample_sizes"],
            "falsum": report["methods"]["falsum_source_bound"]["all_pairs"],
            "semver": report["methods"]["semver_7_8_6"]["all_pairs"],
        }, sort_keys=True))
        return 0
    except (FullLockfileScanError, OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        parser.exit(1, "PHASE5CX FAIL-CLOSED FULL LOCKFILE SCAN: " + str(exc)[:500] + "\n")


if __name__ == "__main__":
    raise SystemExit(main())
