"""Reconcile Jito-Solana's pinned Cargo audit exceptions against source-bound lockfiles.

This is package-version applicability and project-policy compatibility evidence.
It is not a source reachability analysis or exploitability assessment.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import tomllib
from typing import Any
from urllib.request import urlopen

from .phase5aj_cross_app_evidence import git_blob
from .phase5bx_cargo_audit_resq_baseline import _cargo_audit_json
from .phase5by_resq_rustsec_advisory_expansion import (
    APPLICABLE, INAPPLICABLE, UNKNOWN, _candidate_status,
)
from .phase5ck_resq_full_lockfile_matrix import (
    parse_advisory, semver_reference_statuses,
)
from .phase5m_real_source_sensitive_model import ROOT

PROTOCOL_BLOB = "1676002943fa5d351dc825d75ca4667b11ca8a87"
STATUS = "PHASE5CL_JITO_SOLANA_AUDIT_POLICY_RECONCILIATION"
REGISTRY = "registry+https://github.com/rust-lang/crates.io-index"
VALID = {APPLICABLE, INAPPLICABLE, UNKNOWN}
MAX_JITO_SOURCE_BYTES = 512 * 1024


class JitoPolicyError(RuntimeError):
    """The frozen Jito source/policy replay cannot be reproduced safely."""


def need(condition: bool, message: str) -> None:
    if not condition:
        raise JitoPolicyError(message)


def fetch_jito_source_bytes(spec: dict[str, str]) -> bytes:
    """Fetch one pinned Jito source with a larger, still bounded lockfile cap.

    The shared cross-app fixture reader intentionally caps sources at 200 KB.
    Jito's largest frozen Cargo.lock is 326,971 bytes, so this adapter uses a
    512 KiB cap and continues to verify the exact Git blob in fetch_sources().
    """
    url = ("https://raw.githubusercontent.com/" + spec["repo"] + "/" +
           spec["commit"] + "/" + spec["path"])
    with urlopen(url, timeout=30) as response:
        raw = response.read(MAX_JITO_SOURCE_BYTES + 1)
    need(len(raw) <= MAX_JITO_SOURCE_BYTES,
         "Jito source exceeds bounded 512 KiB limit: " + spec["key"])
    return raw


def load_protocol(root: Path = ROOT) -> dict[str, Any]:
    raw = (root / "data/phase5cl-jito-solana-audit-policy-protocol.json").read_bytes()
    need(git_blob(raw) == PROTOCOL_BLOB, "Phase5CL frozen protocol blob changed")
    protocol = json.loads(raw.decode("utf-8", "strict"))
    need(protocol.get("status") == "PHASE5CL_JITO_SOLANA_AUDIT_POLICY_FROZEN",
         "unexpected Phase5CL protocol status")
    need(protocol.get("frozen_before_candidate_implementation") is True,
         "Jito source roster was not frozen before candidate implementation")
    need(protocol["counts"] == {
        "lockfiles": 4,
        "registry_package_records": 2877,
        "relevant_package_records": 27,
        "advisory_files": 7,
        "lockfile_pair_occurrences": 27,
        "unique_package_advisory_pairs": 10,
    }, "frozen Phase5CL source counts changed")
    need(protocol["selection"]["previously_used_unique_pairs"] == 2
         and protocol["selection"]["previously_unused_unique_pairs"] == 8,
         "Phase5CL prior-use split changed")
    need(len(protocol["pair_occurrences"]) == 27
         and len(protocol["unique_pairs"]) == 10,
         "Phase5CL pair roster changed")
    return protocol


def git_output(db_dir: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(db_dir), *args],
        text=True, capture_output=True, check=False,
    )
    need(result.returncode == 0,
         "RustSec git verification failed: " + result.stderr[-500:])
    return result.stdout.strip()


def verify_database(db_dir: Path, protocol: dict[str, Any]) -> dict[str, str]:
    db_dir = db_dir.resolve()
    need(db_dir.is_dir() and (db_dir / ".git").exists(),
         "RustSec database must be a local git checkout")
    expected = protocol["advisory_database"]["commit"]
    need(git_output(db_dir, "rev-parse", "HEAD") == expected,
         "RustSec database commit differs from frozen protocol")
    verified = {}
    for item in protocol["advisory_database"]["advisories"]:
        actual = git_output(db_dir, "rev-parse", "HEAD:" + item["path"])
        need(actual == item["blob"],
             "RustSec advisory blob differs from frozen protocol: " + item["id"])
        verified[item["id"]] = actual
    need(len(verified) == 7, "not all seven frozen advisory blobs were verified")
    return verified


def fetch_sources(protocol: dict[str, Any]) -> dict[str, bytes]:
    app = protocol["application"]
    repo, commit = app["repository"], app["commit"]
    specs = []
    for item in app["lockfiles"]:
        specs.append({
            "key": item["path"], "repo": repo, "commit": commit,
            "path": item["path"], "blob": item["blob"],
        })
    policy = app["policy_source"]
    specs.append({
        "key": policy["path"], "repo": repo, "commit": commit,
        "path": policy["path"], "blob": policy["blob"],
    })
    for item in app["manifest_sources"]:
        specs.append({
            "key": item["path"], "repo": repo, "commit": commit,
            "path": item["path"], "blob": item["blob"],
        })
    for item in app.get("policy_context_sources", []):
        specs.append({
            "key": item["path"], "repo": repo, "commit": commit,
            "path": item["path"], "blob": item["blob"],
        })
    result = {}
    for spec in specs:
        raw = fetch_jito_source_bytes(spec)
        need(git_blob(raw) == spec["blob"],
             "Jito source bytes differ from frozen blob: " + spec["key"])
        result[spec["key"]] = raw
    return result


def parse_lockfile(raw: bytes) -> dict[tuple[str, str], dict[str, Any]]:
    try:
        parsed = tomllib.loads(raw.decode("utf-8", "strict"))
    except (UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
        raise JitoPolicyError("pinned Cargo.lock is malformed") from exc
    packages = {}
    for row in parsed.get("package", []):
        if not isinstance(row, dict) or row.get("source") != REGISTRY:
            continue
        name, version, checksum = row.get("name"), row.get("version"), row.get("checksum")
        need(isinstance(name, str) and isinstance(version, str)
             and isinstance(checksum, str) and checksum,
             "registry package identity/checksum is incomplete")
        key = (name, version)
        need(key not in packages, "duplicate registry package/version in lockfile")
        packages[key] = {
            "name": name, "version": version, "checksum": checksum,
            "dependencies": row.get("dependencies", []),
        }
    return packages


def parse_policy_ids(policy_text: str) -> list[tuple[str, str]]:
    result = []
    for variable, scope in (
        ("default_cargo_audit_extra_args", "default"),
        ("xtask_cargo_audit_extra_args", "ci/xtask"),
    ):
        match = re.search(
            r"(?m)^" + re.escape(variable) + r"=\(\s*([\s\S]*?)^\)",
            policy_text,
        )
        need(match is not None, "Jito audit policy array is missing: " + variable)
        for advisory_id in re.findall(r"(?m)^\s*--ignore\s+(RUSTSEC-\d{4}-\d+)", match.group(1)):
            result.append((scope, advisory_id))
    return result


def _audit_data(raw: str) -> dict[str, Any]:
    return _cargo_audit_json(raw)


def run_cargo_audit(
    lock_bytes: bytes, lockfile_path: str, db_dir: Path,
    *, ignore_ids: list[str] | None = None,
) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="falsum-phase5cl-") as temp:
        lock_path = Path(temp) / "Cargo.lock"
        lock_path.write_bytes(lock_bytes)
        command = [
            "cargo", "audit", "--no-fetch", "--stale", "--no-yanked",
            "--db", str(db_dir.resolve()), "--file", str(lock_path), "--json",
        ]
        for advisory_id in ignore_ids or []:
            command.extend(["--ignore", advisory_id])
        result = subprocess.run(
            command, text=True, capture_output=True, check=False,
            env={**os.environ, "CARGO_TERM_COLOR": "never"},
        )
        need(result.returncode in (0, 1),
             "cargo-audit failed for " + lockfile_path + ": " + result.stderr[-1000:])
        data = _audit_data(result.stdout)
        rows = []
        for finding in data["vulnerabilities"]["list"]:
            advisory, package = finding["advisory"], finding["package"]
            rows.append({
                "advisory_id": advisory["id"],
                "package": package["name"],
                "version": package["version"],
            })
        return {
            "exit_code": result.returncode,
            "dependency_count": data["lockfile"]["dependency-count"],
            "advisory_count": data["database"]["advisory-count"],
            "findings": rows,
            "finding_count": len(rows),
        }


def _policy_scope(lockfile_path: str) -> str:
    return "ci/xtask" if lockfile_path == "ci/xtask/Cargo.lock" else "default"


def parse_clippy_controls(clippy_text: str) -> dict[str, str]:
    try:
        config = tomllib.loads(clippy_text)
    except tomllib.TOMLDecodeError as exc:
        raise JitoPolicyError("pinned clippy.toml is malformed") from exc
    rows = config.get("disallowed-methods", [])
    need(isinstance(rows, list), "Clippy disallowed-methods must be an array")
    methods = {}
    for row in rows:
        need(isinstance(row, dict) and isinstance(row.get("path"), str)
             and isinstance(row.get("reason"), str),
             "Clippy disallowed-method entry is malformed")
        methods[row["path"]] = row["reason"]
    return methods


def parse_affected_functions(raw: bytes) -> dict[str, list[str]]:
    text = raw.decode("utf-8", "strict")
    match = re.search(r"(?s)\A```toml\s*\n(.*?)\n```", text)
    need(match is not None, "RustSec frontmatter missing while reading affected functions")
    metadata = tomllib.loads(match.group(1))
    affected = metadata.get("affected", {})
    functions = affected.get("functions", {}) if isinstance(affected, dict) else {}
    need(isinstance(functions, dict), "RustSec affected.functions must be a table")
    output = {}
    for name, ranges in functions.items():
        need(isinstance(name, str) and isinstance(ranges, list)
             and all(isinstance(value, str) for value in ranges),
             "RustSec affected function range is malformed")
        output[name] = ranges
    return output


def cargo_audit_version() -> str:
    result = subprocess.run(
        ["cargo", "audit", "--version"], text=True, capture_output=True, check=False
    )
    version = (result.stdout + " " + result.stderr).strip()
    need(result.returncode == 0 and re.search(r"\b0\.22\.2\b", version) is not None,
         "cargo-audit must be exactly 0.22.2; observed: " + version[:200])
    return version


def _confusion(rows: list[dict[str, Any]], prediction_key: str,
               reference_key: str) -> dict[str, Any]:
    tp = fp = fn = tn = abstain = 0
    positives = negatives = 0
    for row in rows:
        pred, ref = row[prediction_key], row[reference_key]
        if ref == APPLICABLE:
            positives += 1
        elif ref == INAPPLICABLE:
            negatives += 1
        else:
            raise JitoPolicyError("invalid reference status")
        if pred == UNKNOWN:
            abstain += 1
        elif pred == APPLICABLE and ref == APPLICABLE:
            tp += 1
        elif pred == APPLICABLE and ref == INAPPLICABLE:
            fp += 1
        elif pred == INAPPLICABLE and ref == APPLICABLE:
            fn += 1
        elif pred == INAPPLICABLE and ref == INAPPLICABLE:
            tn += 1
        else:
            raise JitoPolicyError("invalid candidate status")
    total = len(rows)
    covered = total - abstain
    return {
        "sample_size": total, "reference_positive": positives,
        "reference_negative": negatives, "coverage": covered,
        "abstentions": abstain, "true_positives": tp,
        "false_acceptances": fp, "false_rejections": fn,
        "true_negatives": tn, "agreement_on_covered": tp + tn,
        "false_acceptance_denominator": negatives,
        "false_rejection_denominator": positives,
        "false_acceptance_rate": fp / negatives if negatives else None,
        "false_rejection_rate": fn / positives if positives else None,
        "covered_agreement_rate": (tp + tn) / covered if covered else None,
    }


def _policy_reconciliation(protocol: dict[str, Any],
                           lock_inventory: dict[str, dict[tuple[str, str], dict[str, Any]]],
                           parsed_advisories: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    output = []
    for item in protocol["policy_ignores"]:
        crate = re.search(r"(?m)^\s*# Crate:\s*(\S+)", item["comment_block"])
        version = re.search(r"(?m)^\s*# Version:\s*(\S+)", item["comment_block"])
        package = crate.group(1) if crate else None
        declared_version = version.group(1) if version else None
        actual = []
        for lockfile, packages in lock_inventory.items():
            versions = sorted(v for (name, v) in packages if name == package)
            if versions:
                actual.append({"lockfile": lockfile, "versions": versions})
        actual_versions = sorted({v for row in actual for v in row["versions"]})
        advisory = parsed_advisories.get(item["advisory_id"], {})
        output.append({
            "scope": item["scope"], "advisory_id": item["advisory_id"],
            "package": package, "policy_note_version": declared_version,
            "actual_lockfile_versions": actual,
            "policy_note_version_present": declared_version in actual_versions,
            "package_present_in_frozen_lockfiles": bool(actual_versions),
            "actual_versions_candidate_status": {
                version: _candidate_status(version, advisory.get("versions") or {})
                for version in actual_versions
            },
            "has_function_scoped_advisory": bool(advisory.get("affected_functions")),
        })
    return output


def evaluate(protocol: dict[str, Any], lock_inventory: dict[str, dict[tuple[str, str], dict[str, Any]]],
             full_audits: dict[str, dict[str, Any]],
             policy_audits: dict[str, dict[str, Any]],
             parsed_advisories: dict[str, dict[str, Any]],
             precompiles_text: str, clippy_text: str,
             audit_version: str) -> tuple[dict[str, Any], dict[str, Any]]:
    advisory_by_id = {
        item["id"]: item for item in protocol["advisory_database"]["advisories"]
    }
    policy_ids = {
        scope: {item["advisory_id"] for item in protocol["policy_ignores"] if item["scope"] == scope}
        for scope in ("default", "ci/xtask")
    }
    occurrence_rows = []
    unique_rows = []
    full_by_lock = {}
    filtered_by_lock = {}
    out_of_scope = {}
    for lock in protocol["application"]["lockfiles"]:
        path = lock["path"]
        full = full_audits[path]
        filtered = policy_audits[path]
        full_set = {(r["package"], r["version"], r["advisory_id"]) for r in full["findings"]}
        filtered_set = {(r["package"], r["version"], r["advisory_id"]) for r in filtered["findings"]}
        need(filtered_set.issubset(full_set), "policy-filtered cargo-audit added findings")
        full_by_lock[path] = full_set
        filtered_by_lock[path] = filtered_set
        out_of_scope[path] = [
            row for row in full["findings"]
            if row["advisory_id"] not in advisory_by_id
        ]
    prior_keys = {
        (row["package"], row["version"], row["advisory"])
        for row in protocol["prior_use_calibration"]
    }
    for occurrence in protocol["pair_occurrences"]:
        path = occurrence["lockfile"]
        key = (occurrence["package"], occurrence["version"], occurrence["advisory"])
        cargo_status = APPLICABLE if key in full_by_lock[path] else INAPPLICABLE
        policy_scope = _policy_scope(path)
        policy_ignored = occurrence["advisory"] in policy_ids[policy_scope]
        filtered_status = APPLICABLE if key in filtered_by_lock[path] else INAPPLICABLE
        need(not (policy_ignored and filtered_status == APPLICABLE and cargo_status == APPLICABLE),
             "cargo-audit did not suppress a selected project-policy ignore")
        occurrence_rows.append({
            **occurrence,
            "falsum_candidate": None,
            "cargo_audit_reference": cargo_status,
            "project_policy_ignored": policy_ignored,
            "cargo_audit_after_project_ignores": filtered_status,
            "policy_suppressed_finding": cargo_status == APPLICABLE and filtered_status == INAPPLICABLE,
        })
    unique_keys = [
        (row["package"], row["version"], row["advisory"])
        for row in protocol["unique_pairs"]
    ]
    semver_inputs = []
    for name, version, advisory_id in unique_keys:
        advisory = parsed_advisories[advisory_id]
        need(advisory.get("metadata_valid") is True and not advisory.get("excluded_reason"),
             "selected advisory metadata is not usable: " + advisory_id)
        ranges = advisory["versions"]["patched"] + advisory["versions"]["unaffected"]
        semver_inputs.append({"version": version, "ranges": ranges})
    semver_statuses = semver_reference_statuses(semver_inputs)
    for index, (name, version, advisory_id) in enumerate(unique_keys):
        advisory = parsed_advisories[advisory_id]
        candidate = _candidate_status(version, advisory["versions"])
        semver = semver_statuses[index]
        need(candidate in VALID and semver in VALID, "invalid applicability result")
        occurrences = [
            row for row in occurrence_rows
            if (row["package"], row["version"], row["advisory"]) == (name, version, advisory_id)
        ]
        refs = {row["cargo_audit_reference"] for row in occurrences}
        need(len(refs) == 1, "same package/version/advisory has inconsistent cargo-audit results")
        for row in occurrences:
            row["falsum_candidate"] = candidate
        unique_rows.append({
            "package": name, "version": version, "advisory": advisory_id,
            "prior_use_calibration_only": (name, version, advisory_id) in prior_keys,
            "lockfiles": sorted({row["lockfile"] for row in occurrences}),
            "falsum_candidate": candidate,
            "cargo_audit_reference": next(iter(refs)),
            "semver_reference": semver,
            "project_policy_suppressed_occurrences": sum(
                row["policy_suppressed_finding"] for row in occurrences
            ),
        })
    new_rows = [row for row in unique_rows if not row["prior_use_calibration_only"]]
    metrics_all = {
        "cargo_audit_0_22_2": _confusion(unique_rows, "falsum_candidate", "cargo_audit_reference"),
        "semver_7_8_6": _confusion(unique_rows, "falsum_candidate", "semver_reference"),
    }
    metrics_new = {
        "cargo_audit_0_22_2": _confusion(new_rows, "falsum_candidate", "cargo_audit_reference"),
        "semver_7_8_6": _confusion(new_rows, "falsum_candidate", "semver_reference"),
    }
    manifest_section = re.search(
        r"(?ms)^\[dev-dependencies\]\s*(.*?)(?=^\[|\Z)", precompiles_text
    )
    ed25519_dev_dependency = bool(
        manifest_section and re.search(
            r'(?m)^ed25519-dalek\s*=\s*"=1\.0\.1"\s*$', manifest_section.group(1)
        )
    )
    need(ed25519_dev_dependency,
         "pinned precompiles manifest no longer declares ed25519-dalek 1.0.1 as dev-only")
    clippy_methods = parse_clippy_controls(clippy_text)
    required_url_methods = ("url::Url::origin", "url::quirks::origin")
    need(all(method in clippy_methods
             and "RUSTSEC-2026-0592" in clippy_methods[method]
             for method in required_url_methods),
         "pinned Clippy policy no longer disallows both RustSec 2026-0592 functions")
    policy_reconciliation = _policy_reconciliation(
        protocol, lock_inventory, parsed_advisories
    )
    report = {
        "status": STATUS,
        "cargo_audit_version": audit_version,
        "application": {
            "repository": protocol["application"]["repository"],
            "commit": protocol["application"]["commit"],
            "lockfiles": [
                {"path": item["path"], "git_blob": item["blob"],
                 "registry_package_records": item["registry_package_records"]}
                for item in protocol["application"]["lockfiles"]
            ],
            "policy_source_blob": protocol["application"]["policy_source"]["blob"],
            "ed25519_dalek_dev_dependency_confirmed": ed25519_dev_dependency,
            "url_function_scoped_advisory_context": {
                "rustsec_affected_functions": parsed_advisories["RUSTSEC-2026-0592"]["affected_functions"],
                "jito_clippy_disallowed_methods": {
                    method: clippy_methods[method] for method in required_url_methods
                },
            },
        },
        "advisory_database": {
            "repository": protocol["advisory_database"]["repository"],
            "commit": protocol["advisory_database"]["commit"],
            "verified_advisory_blobs": {
                item["id"]: item["blob"] for item in protocol["advisory_database"]["advisories"]
            },
        },
        "sample_sizes": {
            "lockfile_occurrences": len(occurrence_rows),
            "unique_package_advisory_pairs": len(unique_rows),
            "previously_used_calibration_pairs": len(unique_rows) - len(new_rows),
            "previously_unused_pairs": len(new_rows),
            "previously_unused_positive_pairs_vs_cargo_audit": sum(
                row["cargo_audit_reference"] == APPLICABLE for row in new_rows
            ),
            "previously_unused_negative_pairs_vs_cargo_audit": sum(
                row["cargo_audit_reference"] == INAPPLICABLE for row in new_rows
            ),
        },
        "metrics_all_unique_pairs": metrics_all,
        "metrics_previously_unused_pairs": metrics_new,
        "policy_reconciliation": policy_reconciliation,
        "policy_suppressed_finding_occurrences": sum(
            row["policy_suppressed_finding"] for row in occurrence_rows
        ),
        "policy_suppressed_unique_pairs": sum(
            row["project_policy_suppressed_occurrences"] > 0 for row in unique_rows
        ),
        "out_of_scope_cargo_audit_findings_by_lockfile": {
            path: rows for path, rows in out_of_scope.items()
        },
        "scope_limits": protocol["scope_limits"],
        "score_effect": "NO_CHANGE",
    }
    baseline = {
        "status": "PHASE5CL_JITO_CARGO_AUDIT_BASELINES",
        "cargo_audit_version": audit_version,
        "full_audits": full_audits,
        "project_policy_audits": policy_audits,
        "occurrence_rows": occurrence_rows,
        "unique_pair_rows": unique_rows,
        "prior_use_pair_keys": sorted("|".join(key) for key in prior_keys),
        "frozen_policy_ignores": protocol["policy_ignores"],
    }
    return report, baseline


def run(db_dir: Path, root: Path = ROOT) -> tuple[dict[str, Any], dict[str, Any]]:
    protocol = load_protocol(root)
    verify_database(db_dir, protocol)
    sources = fetch_sources(protocol)
    lock_inventory = {}
    lock_bytes = {}
    for lock in protocol["application"]["lockfiles"]:
        raw = sources[lock["path"]]
        packages = parse_lockfile(raw)
        need(len(packages) == lock["registry_package_records"],
             "registry package record count differs: " + lock["path"])
        need(len({name for name, _ in packages}) == lock["unique_registry_package_names"],
             "unique registry package-name count differs: " + lock["path"])
        expected = {
            (item["name"], item["version"]): {
                "checksum": item["checksum"], "dependencies": item["dependencies"]
            }
            for item in lock["packages"]
        }
        relevant_names = {
            advisory["package"] for advisory in protocol["advisory_database"]["advisories"]
        }
        actual = {
            key: {"checksum": value["checksum"], "dependencies": value["dependencies"]}
            for key, value in packages.items() if key[0] in relevant_names
        }
        need(actual == expected,
             "relevant package/version/checksum/dependency inventory differs: " + lock["path"])
        lock_inventory[lock["path"]] = packages
        lock_bytes[lock["path"]] = raw
    policy_text = sources[protocol["application"]["policy_source"]["path"]].decode("utf-8", "strict")
    parsed_policy = parse_policy_ids(policy_text)
    frozen_policy = [
        (row["scope"], row["advisory_id"]) for row in protocol["policy_ignores"]
    ]
    need(sorted(parsed_policy) == sorted(frozen_policy),
         "Jito CI audit ignore IDs differ from frozen protocol")
    parsed_advisories = {}
    for item in protocol["advisory_database"]["advisories"]:
        raw_advisory = (db_dir / item["path"]).read_bytes()
        parsed_advisories[item["id"]] = parse_advisory(
            raw_advisory, item["id"], item["package"]
        )
        parsed_advisories[item["id"]]["affected_functions"] = parse_affected_functions(raw_advisory)
    audit_version = cargo_audit_version()
    full_audits, policy_audits = {}, {}
    for lock in protocol["application"]["lockfiles"]:
        path = lock["path"]
        scope = _policy_scope(path)
        ignores = sorted(
            row["advisory_id"] for row in protocol["policy_ignores"]
            if row["scope"] == scope
        )
        full_audits[path] = run_cargo_audit(
            lock_bytes[path], path, db_dir, ignore_ids=[]
        )
        policy_audits[path] = run_cargo_audit(
            lock_bytes[path], path, db_dir, ignore_ids=ignores
        )
    return evaluate(
        protocol, lock_inventory, full_audits, policy_audits,
        parsed_advisories, sources["precompiles/Cargo.toml"].decode("utf-8", "strict"),
        sources["clippy.toml"].decode("utf-8", "strict"), audit_version,
    )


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
            "metrics_previously_unused_pairs": report["metrics_previously_unused_pairs"],
            "policy_suppressed_finding_occurrences": report["policy_suppressed_finding_occurrences"],
            "policy_suppressed_unique_pairs": report["policy_suppressed_unique_pairs"],
        }, sort_keys=True))
        return 0
    except (RuntimeError, OSError, ValueError, KeyError, TypeError,
            subprocess.SubprocessError) as exc:
        print("Phase5CL error: " + str(exc)[:1200], file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
