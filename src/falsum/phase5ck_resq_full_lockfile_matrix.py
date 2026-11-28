"""Full source-bound RustSec applicability matrix for the pinned ResQ lockfile.

This is package-version compatibility evidence only. It is not a source scanner,
reachability analysis, exploitability assessment, or human AppSec gold benchmark.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Any

from .phase5aj_cross_app_evidence import git_blob
from .phase5bx_cargo_audit_resq_baseline import run as run_phase5bx
from .phase5by_resq_rustsec_advisory_expansion import (
    APPLICABLE,
    INAPPLICABLE,
    UNKNOWN,
    _candidate_status,
    _load_lockfile,
)
from .phase5m_real_source_sensitive_model import ROOT

PROTOCOL_BLOB = "3f3556f04a4ca8e99c75b7e0826e1b8ea853a4f5"
STATUS = "PHASE5CK_RESQ_FULL_LOCKFILE_MATRIX"
FRONTMATTER = re.compile(
    r"(?s)\A" + re.escape(chr(96) * 3) + r"toml\s*\n(.*?)\n"
    + re.escape(chr(96) * 3) + r"\s*(?:\n|\Z)"
)
VALID_STATUSES = {APPLICABLE, INAPPLICABLE, UNKNOWN}


class ResQMatrixError(RuntimeError):
    """The frozen ResQ matrix cannot be safely reproduced."""


def need(condition: bool, message: str) -> None:
    if not condition:
        raise ResQMatrixError(message)


def load_protocol(root: Path = ROOT) -> dict[str, Any]:
    path = root / "data/phase5ck-resq-full-lockfile-matrix-protocol.json"
    raw = path.read_bytes()
    need(git_blob(raw) == PROTOCOL_BLOB, "Phase5CK protocol blob changed")
    protocol = json.loads(raw.decode("utf-8", "strict"))
    need(protocol.get("status") == "PHASE5CK_RESQ_FULL_LOCKFILE_MATRIX_FROZEN",
         "unexpected Phase5CK protocol status")
    need(protocol.get("frozen_before_candidate_implementation") is True,
         "Phase5CK source roster was not frozen before candidate implementation")
    app = protocol["application"]
    advisories = protocol["advisory_database"]["advisories"]
    need(len(app["packages"]) == 799, "frozen registry package inventory count changed")
    need(len(advisories) == 210, "frozen RustSec advisory inventory count changed")
    need(protocol["selection"]["pair_count"] == 234, "frozen pair count changed")
    need(protocol["selection"]["previously_used_pair_count"] == 6,
         "prior-use calibration count changed")
    need(protocol["selection"]["previously_unused_pair_count"] == 228,
         "previously unused pair count changed")
    package_keys = [(row["name"], row["version"]) for row in app["packages"]]
    need(len(package_keys) == len(set(package_keys)),
         "frozen registry package/version inventory contains duplicates")
    advisory_keys = [(row["package"], row["id"]) for row in advisories]
    need(len(advisory_keys) == len(set(advisory_keys)),
         "frozen advisory inventory contains duplicates")
    return protocol


def git_output(db_dir: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(db_dir), *args],
        text=True,
        capture_output=True,
        check=False,
    )
    need(result.returncode == 0,
         "RustSec database git command failed: " + result.stderr[-500:])
    return result.stdout.strip()


def verify_database(db_dir: Path, protocol: dict[str, Any]) -> dict[str, str]:
    db_dir = db_dir.resolve()
    need(db_dir.is_dir() and (db_dir / ".git").exists(),
         "RustSec database must be a local git checkout")
    actual = git_output(db_dir, "rev-parse", "HEAD")
    expected = protocol["advisory_database"]["commit"]
    need(actual == expected, "RustSec database commit differs from frozen protocol")
    verified: dict[str, str] = {}
    for item in protocol["advisory_database"]["advisories"]:
        actual_blob = git_output(db_dir, "rev-parse", "HEAD:" + item["path"])
        need(actual_blob == item["blob"],
             "RustSec advisory blob differs from frozen protocol: " + item["id"])
        verified[item["id"]] = actual_blob
    need(len(verified) == 210, "not every frozen RustSec advisory blob was verified")
    return verified


def parse_advisory(raw: bytes, expected_id: str, expected_package: str) -> dict[str, Any]:
    """Parse only the pinned TOML frontmatter; never use prose as version truth."""
    try:
        text = raw.decode("utf-8", "strict")
        match = FRONTMATTER.search(text)
        need(match is not None, "RustSec TOML frontmatter is missing")
        metadata = tomllib.loads(match.group(1))
    except (UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
        return {
            "metadata_valid": False,
            "metadata_error": type(exc).__name__,
            "excluded_reason": None,
            "versions": None,
        }
    advisory = metadata.get("advisory")
    if not isinstance(advisory, dict):
        return {
            "metadata_valid": False,
            "metadata_error": "advisory_table_missing",
            "excluded_reason": None,
            "versions": None,
        }
    need(advisory.get("id") == expected_id,
         "RustSec advisory ID does not match frozen path: " + expected_id)
    need(advisory.get("package") == expected_package,
         "RustSec package does not match frozen directory: " + expected_package)

    if advisory.get("withdrawn") or metadata.get("withdrawn"):
        return {
            "metadata_valid": True,
            "metadata_error": None,
            "excluded_reason": "withdrawn",
            "versions": None,
        }
    if advisory.get("informational") or metadata.get("informational"):
        return {
            "metadata_valid": True,
            "metadata_error": None,
            "excluded_reason": "informational",
            "versions": None,
        }

    versions = metadata.get("versions")
    if not isinstance(versions, dict):
        return {
            "metadata_valid": False,
            "metadata_error": "versions_table_missing",
            "excluded_reason": None,
            "versions": None,
        }
    normalized: dict[str, list[str]] = {}
    for field in ("patched", "unaffected"):
        value = versions.get(field, [])
        if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
            return {
                "metadata_valid": False,
                "metadata_error": "versions_" + field + "_must_be_string_array",
                "excluded_reason": None,
                "versions": None,
            }
        normalized[field] = value
    return {
        "metadata_valid": True,
        "metadata_error": None,
        "excluded_reason": None,
        "versions": normalized,
    }



def semver_reference_statuses(inputs: list[dict[str, Any]]) -> list[str]:
    """Evaluate full RustSec comparator sets with pinned semver@7.8.6 in one process."""
    if not inputs:
        return []
    node_path = os.environ.get("FALSUM_PHASE5BO_NODE_PATH")
    need(bool(node_path), "FALSUM_PHASE5BO_NODE_PATH is required for semver@7.8.6 reference")
    script = r"""
const fs = require('fs');
const semver = require('semver');
if (require('semver/package.json').version !== '7.8.6') {
  throw new Error('semver reference version mismatch');
}
const inputs = JSON.parse(fs.readFileSync(0, 'utf8'));
const output = inputs.map((item) => {
  if (!item || typeof item.version !== 'string' || !Array.isArray(item.ranges)
      || item.ranges.some((value) => typeof value !== 'string')) {
    return 'INSUFFICIENT_EVIDENCE';
  }
  if (item.ranges.length === 0) return 'APPLICABLE';
  let unsupported = false;
  let matched = false;
  for (const requirement of item.ranges) {
    let range;
    try {
      range = semver.validRange(requirement, { includePrerelease: true });
    } catch (_) {
      range = null;
    }
    if (range === null) {
      unsupported = true;
      continue;
    }
    if (semver.satisfies(item.version, range, { includePrerelease: true })) {
      matched = true;
    }
  }
  if (matched) return 'INAPPLICABLE';
  if (unsupported) return 'INSUFFICIENT_EVIDENCE';
  return 'APPLICABLE';
});
process.stdout.write(JSON.stringify(output));
"""
    env = {
        **os.environ,
        "NODE_PATH": str(Path(node_path).resolve()),
    }
    result = subprocess.run(
        ["node", "-e", script],
        input=json.dumps(inputs),
        text=True,
        capture_output=True,
        env=env,
        check=False,
    )
    need(result.returncode == 0,
         "semver@7.8.6 full-range reference failed: " + result.stderr[-500:])
    try:
        statuses = json.loads(result.stdout)
    except (TypeError, ValueError) as exc:
        raise ResQMatrixError("semver@7.8.6 returned invalid JSON") from exc
    need(isinstance(statuses, list) and len(statuses) == len(inputs),
         "semver@7.8.6 returned a mismatched result count")
    need(all(value in VALID_STATUSES for value in statuses),
         "semver@7.8.6 returned an invalid applicability status")
    return statuses

def frozen_pairs(protocol: dict[str, Any]) -> list[tuple[dict[str, Any], dict[str, Any]]]:
    by_package: dict[str, list[dict[str, Any]]] = {}
    for advisory in protocol["advisory_database"]["advisories"]:
        by_package.setdefault(advisory["package"], []).append(advisory)
    pairs = []
    for package in protocol["application"]["packages"]:
        for advisory in by_package.get(package["name"], []):
            pairs.append((package, advisory))
    pairs.sort(key=lambda pair: (
        pair[0]["name"], pair[0]["version"], pair[1]["id"]
    ))
    need(len(pairs) == protocol["selection"]["pair_count"],
         "derived package/advisory pair count differs from frozen protocol")
    return pairs


def prior_use_keys(protocol: dict[str, Any]) -> set[tuple[str, str, str]]:
    return {
        (item["package"], item["version"], item["advisory"])
        for item in protocol["prior_use"]
    }


def _confusion(rows: list[dict[str, Any]], prediction_key: str,
               reference_key: str) -> dict[str, Any]:
    tp = fp = fn = tn = abstain = 0
    reference_positive = reference_negative = 0
    for row in rows:
        predicted, reference = row[prediction_key], row[reference_key]
        if reference == APPLICABLE:
            reference_positive += 1
        elif reference == INAPPLICABLE:
            reference_negative += 1
        else:
            raise ResQMatrixError("invalid reference status in confusion matrix")

        if predicted == UNKNOWN:
            abstain += 1
        elif predicted == APPLICABLE and reference == APPLICABLE:
            tp += 1
        elif predicted == APPLICABLE and reference == INAPPLICABLE:
            fp += 1
        elif predicted == INAPPLICABLE and reference == APPLICABLE:
            fn += 1
        elif predicted == INAPPLICABLE and reference == INAPPLICABLE:
            tn += 1
        else:
            raise ResQMatrixError("invalid candidate/reference status in confusion matrix")

    total = len(rows)
    covered = total - abstain
    covered_positive = tp + fn
    covered_negative = fp + tn
    return {
        "sample_size": total,
        "reference_positive": reference_positive,
        "reference_negative": reference_negative,
        "coverage": covered,
        "abstentions": abstain,
        "true_positives": tp,
        "false_acceptances": fp,
        "false_rejections": fn,
        "true_negatives": tn,
        "agreement_on_covered": tp + tn,
        "false_acceptance_denominator": reference_negative,
        "false_rejection_denominator": reference_positive,
        "covered_false_acceptance_denominator": covered_negative,
        "covered_false_rejection_denominator": covered_positive,
        "false_acceptance_rate": (fp / reference_negative) if reference_negative else None,
        "false_rejection_rate": (fn / reference_positive) if reference_positive else None,
        "covered_false_acceptance_rate": (fp / covered_negative) if covered_negative else None,
        "covered_false_rejection_rate": (fn / covered_positive) if covered_positive else None,
        "covered_agreement_rate": ((tp + tn) / covered) if covered else None,
    }


def metrics(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Return exact-denominator tool-reference metrics; not human gold rates."""
    cargo = _confusion(rows, "falsum_candidate", "cargo_audit_reference")
    semver_rows = [
        row for row in rows
        if row["semver_reference"] in (APPLICABLE, INAPPLICABLE)
    ]
    semver = _confusion(semver_rows, "falsum_candidate", "semver_reference")
    semver["reference_coverage"] = len(semver_rows)
    semver["reference_abstentions"] = len(rows) - len(semver_rows)
    return {
        "cargo_audit": cargo,
        "semver_7_8_6": semver,
        "citation_only_false_applicables_vs_cargo_audit": cargo["reference_negative"],
    }


def package_inventory(lock_packages: dict, protocol: dict[str, Any]) -> None:
    expected_by_key = {}
    for item in protocol["application"]["packages"]:
        need(type(item) is dict
             and isinstance(item.get("name"), str)
             and isinstance(item.get("version"), str)
             and isinstance(item.get("checksum"), str)
             and item["checksum"],
             "frozen registry package record is malformed")
        key = (item["name"], item["version"])
        need(key not in expected_by_key,
             "frozen registry package/version inventory contains duplicates")
        expected_by_key[key] = item["checksum"]

    actual_by_key = {}
    for (name, version), rows in lock_packages.items():
        need(len(rows) == 1,
             "registry package/version is not unique in Cargo.lock: " + name + " " + version)
        checksum = rows[0].get("checksum")
        need(isinstance(checksum, str) and checksum,
             "registry package checksum is missing from Cargo.lock: " + name + " " + version)
        actual_by_key[(name, version)] = checksum

    # Package ordering is not semantic. Compare exact name/version/checksum
    # identities so a different, valid sort order cannot reject the same lockfile.
    need(actual_by_key == expected_by_key,
         "registry package/version/checksum inventory differs from frozen protocol")


def evaluate(protocol: dict[str, Any], db_dir: Path, baseline_report: dict[str, Any],
             lock_packages: dict, verified_blobs: dict[str, str]) -> dict[str, Any]:
    package_inventory(lock_packages, protocol)
    findings = baseline_report["baseline"]["full_lockfile_findings"]
    finding_keys = set()
    for item in findings:
        key = (item["package"], item["version"], item["advisory_id"])
        need(key not in finding_keys, "cargo-audit emitted a duplicate package/advisory finding")
        finding_keys.add(key)

    pairs = frozen_pairs(protocol)
    pair_keys = {
        (package["name"], package["version"], advisory["id"])
        for package, advisory in pairs
    }
    unmapped_findings = sorted(finding_keys - pair_keys)
    need(not unmapped_findings,
         "cargo-audit reported findings outside the frozen registry/advisory matrix: "
         + repr(unmapped_findings[:5]))

    prior = prior_use_keys(protocol)
    parsed_advisories: dict[str, dict[str, Any]] = {}
    for advisory in protocol["advisory_database"]["advisories"]:
        raw = (db_dir / advisory["path"]).read_bytes()
        need(git_blob(raw) == advisory["blob"],
             "RustSec advisory bytes differ from frozen blob: " + advisory["id"])
        parsed_advisories[advisory["id"]] = parse_advisory(
            raw, advisory["id"], advisory["package"]
        )

    rows = []
    for package, advisory in pairs:
        key = (package["name"], package["version"], advisory["id"])
        parsed = parsed_advisories[advisory["id"]]
        cargo_status = APPLICABLE if key in finding_keys else INAPPLICABLE
        excluded_reason = parsed["excluded_reason"]
        if excluded_reason:
            need(cargo_status == INAPPLICABLE,
                 "cargo-audit reported an advisory excluded by frozen metadata: " + advisory["id"])
            candidate = "NOT_EVALUATED"
            semver = "NOT_EVALUATED"
        elif not parsed["metadata_valid"]:
            candidate = UNKNOWN
            semver = UNKNOWN
        else:
            candidate = _candidate_status(package["version"], parsed["versions"])
            semver = UNKNOWN
        need(candidate in VALID_STATUSES or candidate == "NOT_EVALUATED",
             "candidate returned an invalid status")
        need(semver in VALID_STATUSES or semver == "NOT_EVALUATED",
             "SemVer reference returned an invalid status")
        rows.append({
            "package": package["name"],
            "version": package["version"],
            "advisory": advisory["id"],
            "advisory_blob": verified_blobs[advisory["id"]],
            "cargo_audit_reference": cargo_status,
            "semver_reference": semver,
            "falsum_candidate": candidate,
            "metadata_valid": parsed["metadata_valid"],
            "metadata_error": parsed["metadata_error"],
            "excluded_reason": excluded_reason,
            "primary_metric_eligible": excluded_reason is None,
            "prior_use_calibration_only": key in prior,
            "patched_ranges": parsed["versions"]["patched"] if parsed["versions"] else [],
            "unaffected_ranges": parsed["versions"]["unaffected"] if parsed["versions"] else [],
        })

    reference_rows = [
        row for row in rows
        if row["primary_metric_eligible"] and row["metadata_valid"]
    ]
    reference_inputs = [
        {
            "version": row["version"],
            "ranges": row["patched_ranges"] + row["unaffected_ranges"],
        }
        for row in reference_rows
    ]
    for row, status in zip(reference_rows, semver_reference_statuses(reference_inputs)):
        row["semver_reference"] = status

    primary = [row for row in rows if row["primary_metric_eligible"]]
    new_primary = [row for row in primary if not row["prior_use_calibration_only"]]
    prior_primary = [row for row in primary if row["prior_use_calibration_only"]]
    withdrawn = sum(row["excluded_reason"] == "withdrawn" for row in rows)
    informational = sum(row["excluded_reason"] == "informational" for row in rows)
    metadata_invalid = sum(not row["metadata_valid"] for row in rows)

    baseline = baseline_report["baseline"]
    need(baseline["version"] == "0.22.2", "cargo-audit version differs from frozen baseline")
    need(baseline["lockfile_dependency_count"] == 805,
         "cargo-audit lockfile dependency count differs from frozen source baseline")
    need(baseline["full_lockfile_vulnerability_count"] == len(findings),
         "cargo-audit finding count differs from full finding list")

    return {
        "status": STATUS,
        "protocol_blob": PROTOCOL_BLOB,
        "application": {
            "repository": protocol["application"]["repository"],
            "commit": protocol["application"]["commit"],
            "lockfile_git_blob": protocol["application"]["lockfile_git_blob"],
            "cargo_audit_dependency_count": baseline["lockfile_dependency_count"],
            "registry_package_records": len(protocol["application"]["packages"]),
            "unique_registry_package_names": protocol["application"]["unique_registry_package_name_count"],
        },
        "advisory_database": {
            "repository": protocol["advisory_database"]["repository"],
            "commit": protocol["advisory_database"]["commit"],
            "tree": protocol["advisory_database"]["git_tree"],
            "verified_advisory_blobs": len(verified_blobs),
        },
        "baseline": {
            "tool": "cargo-audit",
            "version": baseline["version"],
            "full_lockfile_finding_count": baseline["full_lockfile_vulnerability_count"],
            "full_lockfile_findings": findings,
        },
        "sample_sizes": {
            "registry_package_records": len(protocol["application"]["packages"]),
            "matched_advisory_files": len(protocol["advisory_database"]["advisories"]),
            "package_advisory_pairs": len(rows),
            "previously_used_pairs": sum(row["prior_use_calibration_only"] for row in rows),
            "previously_unused_pairs": sum(not row["prior_use_calibration_only"] for row in rows),
            "primary_metric_pairs": len(primary),
            "primary_new_pairs": len(new_primary),
            "primary_prior_calibration_pairs": len(prior_primary),
            "withdrawn_pairs": withdrawn,
            "informational_pairs": informational,
            "metadata_invalid_pairs": metadata_invalid,
            "cargo_audit_positive_pairs": sum(row["cargo_audit_reference"] == APPLICABLE for row in primary),
            "cargo_audit_negative_pairs": sum(row["cargo_audit_reference"] == INAPPLICABLE for row in primary),
        },
        "metrics": {
            "all_primary_pairs": metrics(primary),
            "previously_unused_pairs": metrics(new_primary),
            "prior_calibration_only": metrics(prior_primary),
        },
        "rows": rows,
        "interpretation": {
            "cargo_audit_is_human_appsec_gold": False,
            "semver_is_human_appsec_gold": False,
            "false_acceptance_and_rejection_are_human_gold_rates": False,
            "new_pairs_are_blind_holdout": False,
            "new_pairs_are_independent_source_family_holdout": False,
            "full_lockfile_scan_is_falsum": False,
            "full_dependency_security_clearance": False,
            "program_source_analysis": False,
            "function_reachability_analysis": False,
            "exploitability_assessed": False,
            "independent_application_adoption": False,
            "telegraph_network_improvement": False,
            "scope": "Source-bound package-version applicability for every matched registry package/advisory pair in one pinned ResQ Solana lockfile.",
            "baseline": "cargo-audit 0.22.2 and full-range semver@7.8.6 are tool references over the same frozen sources, not human adjudication.",
            "semver_reference_engine": "semver@7.8.6 validRange/satisfies with includePrerelease=true over complete RustSec comparator sets.",
            "citation_only_control": "Always-applicable control is descriptive only and receives no measured-improvement credit.",
        },
    }


def run(db_dir: Path, root: Path = ROOT) -> tuple[dict[str, Any], dict[str, Any]]:
    protocol = load_protocol(root)
    verified_blobs = verify_database(db_dir, protocol)
    lock_bytes, lock_packages = _load_lockfile(root, protocol)
    need(git_blob(lock_bytes) == protocol["application"]["lockfile_git_blob"],
         "downloaded ResQ Cargo.lock differs from frozen protocol")
    package_inventory(lock_packages, protocol)
    baseline_report = run_phase5bx(db_dir, root)
    report = evaluate(protocol, db_dir, baseline_report, lock_packages, verified_blobs)
    return report, baseline_report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db-dir", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--baseline-out", type=Path, required=True)
    args = parser.parse_args()
    try:
        report, baseline = run(args.db_dir)
        for path, payload in ((args.out, report), (args.baseline_out, baseline)):
            with path.open("x", encoding="utf-8", newline="\n") as handle:
                json.dump(payload, handle, indent=2, sort_keys=True, allow_nan=False)
                handle.write("\n")
        print(json.dumps({
            "status": report["status"],
            "sample_sizes": report["sample_sizes"],
            "metrics": report["metrics"],
            "baseline_findings": report["baseline"]["full_lockfile_finding_count"],
        }, sort_keys=True))
        return 0
    except (ResQMatrixError, OSError, ValueError, KeyError, TypeError,
            subprocess.SubprocessError) as exc:
        print("Phase5CK error: " + str(exc)[:1000], file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
