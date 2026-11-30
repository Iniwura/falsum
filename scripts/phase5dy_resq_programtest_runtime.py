#!/usr/bin/env python3
"""Run pinned ResQ ProgramTest suites plus a FALSUM-owned geofence probe."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import phase5dk_resq_anchor_build as dk

SOURCE_COMMIT = dk.SOURCE_COMMIT
EXPECTED_TEST_BLOBS = {
    "resq-airspace/tests/integration.rs": "2b8408f0f07f967b2181128b3b5bf191a65d1a58",
    "resq-airspace/tests/host_init_regression.rs": "de6ed23b588488e87dea79c68d55f5f3950f6068",
    "resq-delivery/tests/integration.rs": "8fe04ea6aabee11ce2956c19098de5fb9a032c32",
    "resq-gating/tests/integration.rs": "b589b82650df69aa6ba934499000793702fee131",
}
EXPECTED_TESTS = {
    "test_initialize_property_happy_path",
    "test_initialize_rejects_empty_property_id",
    "test_grant_permit_happy_path",
    "test_record_crossing_open_policy",
    "test_record_crossing_deny_policy",
    "test_update_policy",
    "test_close_permit_happy_path",
    "test_close_permit_rejects_non_owner",
    "test_update_treasury_happy_path",
    "test_update_treasury_rejects_zero_address",
    "test_transfer_ownership_happy_path",
    "test_transfer_ownership_rejects_zero_address",
    "test_grant_permit_rejects_zero_drone_pda",
    "test_record_crossing_rejects_old_timestamp",
    "test_record_crossing_rejects_future_timestamp",
    "test_record_crossing_rejects_altitude_out_of_bounds",
    "test_record_crossing_permit_policy_requires_permit",
    "test_record_delivery_happy_path",
    "test_rejects_all_zero_cid",
    "test_rejects_zero_timestamp",
    "test_rejects_latitude_out_of_range",
    "test_rejects_longitude_out_of_range",
    "test_duplicate_delivery_fails",
    "test_rejects_airspace_not_owned_by_airspace_program",
    "test_rejects_timestamp_too_old",
    "test_rejects_timestamp_in_future",
    "test_submit_attestation_happy_path",
    "test_wrong_permit_id_is_rejected",
    "test_stale_timestamp_is_rejected",
    "test_truncated_precompile_does_not_panic",
    "host_processor_can_initialize_property_account",
}
FALSUM_PROBE_TESTS = {
    "outside_polygon_crossing_is_accepted_characterization",
    "attestation_without_route_membership_proof_is_accepted_characterization",
    "delivery_record_accepted_outside_airspace_policy_characterization",
}
PHASE5DY_EXPECTED_TESTS = EXPECTED_TESTS | FALSUM_PROBE_TESTS
TEST_LINE = re.compile(r"^test ([A-Za-z0-9_:]+) \.\.\. (ok|FAILED|ignored)$", re.MULTILINE)
SUMMARY = re.compile(r"test result: (ok|FAILED)\. (\d+) passed; (\d+) failed; (\d+) ignored;")
TIMEOUT_SECONDS = 5400


def _checked(args: list[str], cwd: Path | None = None) -> str:
    result = subprocess.run(args, cwd=cwd, capture_output=True, text=True,
                             encoding="utf-8", errors="replace", check=False,
                             timeout=120)
    if result.returncode:
        raise RuntimeError(f"verification command failed: {args[0]}")
    return result.stdout.strip()


def verify_source(repo: Path) -> None:
    for path, expected in EXPECTED_TEST_BLOBS.items():
        actual = _checked(["git", "rev-parse", f"HEAD:{path}"], cwd=repo)
        if actual != expected:
            raise RuntimeError(f"pinned test source mismatch: {path}")
    if _checked(["git", "rev-parse", "HEAD"], cwd=repo) != SOURCE_COMMIT:
        raise RuntimeError("ResQ source commit mismatch")


def parse_test_output(log: str, expected_tests: set[str] = EXPECTED_TESTS) -> dict:
    tests = [{"name": name, "result": result}
             for name, result in TEST_LINE.findall(log)]
    summaries = [{"result": result, "passed": int(passed),
                  "failed": int(failed), "ignored": int(ignored)}
                 for result, passed, failed, ignored in SUMMARY.findall(log)]
    passed = sum(x["passed"] for x in summaries)
    failed = sum(x["failed"] for x in summaries)
    ignored = sum(x["ignored"] for x in summaries)
    by_name: dict[str, list[str]] = {}
    for test in tests:
        by_name.setdefault(test["name"], []).append(test["result"])
    names = set(by_name)
    expected_tests_passed = sum(by_name.get(name) == ["ok"] for name in expected_tests)
    expected_tests_failed = sum("FAILED" in by_name.get(name, []) for name in expected_tests)
    expected_tests_ignored = sum("ignored" in by_name.get(name, []) for name in expected_tests)
    duplicate_names = sorted(name for name in expected_tests
                             if len(by_name.get(name, [])) > 1)
    not_passed = sorted(name for name in expected_tests
                        if by_name.get(name) != ["ok"])
    return {
        "test_line_count": len(tests),
        "passed_test_lines": sum(x["result"] == "ok" for x in tests),
        "failed_test_lines": sum(x["result"] == "FAILED" for x in tests),
        "expected_test_count": len(expected_tests),
        "expected_tests_observed": len(expected_tests & names),
        "expected_tests_passed": expected_tests_passed,
        "expected_tests_failed": expected_tests_failed,
        "expected_tests_ignored": expected_tests_ignored,
        "expected_test_duplicate_names": duplicate_names,
        "expected_tests_not_passed": not_passed,
        "missing_expected_tests": sorted(expected_tests - names),
        "unexpected_test_names": sorted(names - expected_tests),
        "summaries": summaries,
        "passed": passed,
        "failed": failed,
        "ignored": ignored,
    }


def expected_suite_passed(parsed: dict, expected_tests: set[str] = EXPECTED_TESTS) -> bool:
    """Require the selected expected test set exactly once as ok, with no ignored tests."""
    return (
        parsed.get("expected_tests_observed") == len(expected_tests)
        and parsed.get("expected_tests_passed") == len(expected_tests)
        and parsed.get("expected_tests_failed", 0) == 0
        and parsed.get("expected_tests_ignored", 0) == 0
        and not parsed.get("expected_test_duplicate_names")
        and parsed.get("failed", 0) == 0
        and parsed.get("ignored", 0) == 0
        and parsed.get("passed", 0) >= len(expected_tests)
    )


def run(repo_parent: Path, output: Path) -> dict:
    with tempfile.TemporaryDirectory(prefix="falsum-resq-programtest-") as temp:
        work = Path(temp)
        repo = dk._clone_source(work, "programs")
        verify_source(repo)
        probe_fixtures = [
            (
                ROOT / "tests/fixtures/phase5ea_resq_geofence_probe.rs",
                "resq-airspace/tests/phase5ea_geofence_probe.rs",
                "outside_polygon_crossing_is_accepted_characterization",
            ),
            (
                ROOT / "tests/fixtures/phase5ea_resq_route_root_probe.rs",
                "resq-gating/tests/phase5ea_route_root_probe.rs",
                "attestation_without_route_membership_proof_is_accepted_characterization",
            ),
            (
                ROOT / "tests/fixtures/phase5ea_resq_delivery_policy_probe.rs",
                "resq-delivery/tests/phase5ea_delivery_policy_probe.rs",
                "delivery_record_accepted_outside_airspace_policy_characterization",
            ),
        ]
        probe_records = []
        probe_rels = []
        for fixture, probe_rel, test_name in probe_fixtures:
            probe_path = repo / probe_rel
            if not fixture.is_file():
                raise RuntimeError(f"FALSUM probe fixture is missing: {fixture.name}")
            if probe_path.exists():
                raise RuntimeError(f"unexpected probe path already exists in pinned source: {probe_rel}")
            fixture_sha256 = hashlib.sha256(fixture.read_bytes()).hexdigest()
            shutil.copyfile(fixture, probe_path)
            probe_rels.append(probe_rel)
            probe_records.append({
                "path": probe_rel,
                "fixture": fixture.relative_to(ROOT).as_posix(),
                "sha256": fixture_sha256,
                "test_name": test_name,
            })
        probe_rels.sort()
        lock_before = hashlib.sha256((repo / "Cargo.lock").read_bytes()).hexdigest()
        rustc = _checked(["rustc", "--version"])
        cargo = _checked(["cargo", "--version"])
        active = _checked(["rustup", "show", "active-toolchain"])
        if not rustc.startswith("rustc 1.100.1 ") or not cargo.startswith("cargo 1.100.1 "):
            raise RuntimeError("host Rust/Cargo must both be pinned to 1.100.1")
        if not active.startswith("1.100.1-"):
            raise RuntimeError("active Rust toolchain must be pinned to 1.100.1")
        env = os.environ.copy()
        env["CARGO_TERM_COLOR"] = "never"
        env["RUST_BACKTRACE"] = "0"
        env["CARGO_NET_RETRY"] = "2"
        command = ["cargo", "test", "--workspace", "--tests", "--locked",
                   "--", "--test-threads=1"]
        timed_out = False
        try:
            result = subprocess.run(command, cwd=repo, env=env, capture_output=True,
                                    text=True, encoding="utf-8", errors="replace",
                                    check=False, timeout=TIMEOUT_SECONDS)
            exit_code = result.returncode
            log = (result.stdout or "") + "\n" + (result.stderr or "")
        except subprocess.TimeoutExpired as exc:
            timed_out = True
            exit_code = None
            stdout = exc.stdout.decode("utf-8", "replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
            stderr = exc.stderr.decode("utf-8", "replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
            log = stdout + "\n" + stderr
        parsed = parse_test_output(log, expected_tests=PHASE5DY_EXPECTED_TESTS)
        lock_after = hashlib.sha256((repo / "Cargo.lock").read_bytes()).hexdigest()
        tracked_clean = _checked(["git", "diff", "--quiet", "HEAD", "--"], cwd=repo) == ""
        untracked = _checked(
            ["git", "ls-files", "--others", "--exclude-standard"], cwd=repo
        ).splitlines()
        probe_untracked_only = sorted(untracked) == probe_rels
        success = (
            exit_code == 0 and not timed_out and lock_before == lock_after
            and tracked_clean and probe_untracked_only and expected_suite_passed(parsed, PHASE5DY_EXPECTED_TESTS)
        )
        # Keep only normalized, bounded error diagnostics in the public receipt.
        diagnostics = []
        for line in log.splitlines():
            if re.search(r"(error(?:\[E\d+\])?:|FAILED|panicked at|could not compile|failed to)",
                         line, re.IGNORECASE):
                diagnostics.append(dk._normalise_error_line(line, work)[:240])
        report = {
            "status": "RESQ_PROGRAMTEST_RUNTIME_COMPLETED",
            "classification": "ALL_PINNED_AND_FALSUM_PROBES_PASSED" if success else
                              ("TIMEOUT" if timed_out else "TEST_FAILURE_OR_INCOMPLETE"),
            "source_repository": "resq-software/programs",
            "source_commit": SOURCE_COMMIT,
            "test_source_blobs": EXPECTED_TEST_BLOBS,
            "additional_falsum_probes": probe_records,
            "probe_untracked_only": probe_untracked_only,
            "untracked_files": untracked,
            "toolchain": {"rustc": rustc, "cargo": cargo, "active": active},
            "command": command,
            "exit_code": exit_code,
            "timed_out": timed_out,
            "test_results": parsed,
            "cargo_lock_unchanged": lock_before == lock_after,
            "tracked_source_unchanged": tracked_clean,
            "network_deployment": False,
            "rpc_transactions": False,
            "local_program_test_simulation": True,
            "original_declared_program_ids_used": True,
            "original_program_keypair_build_proven": False,
            "sbf_binary_build_proven": False,
            "security_audit_or_independent_reproduction": False,
            "diagnostics": diagnostics[-8:],
        }
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
        stream.write("\n")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists() or args.output.is_symlink():
        parser.error("output must be a fresh, non-symlink path")
    try:
        report = run(args.output.parent, args.output.absolute())
    except (RuntimeError, OSError, subprocess.SubprocessError) as exc:
        parser.exit(1, "Phase5DY fail-closed: " + str(exc)[:300] + "\n")
    print(json.dumps({
        "classification": report["classification"],
        "exit_code": report["exit_code"],
        "passed": report["test_results"]["passed"],
        "failed": report["test_results"]["failed"],
        "expected_tests_observed": report["test_results"]["expected_tests_observed"],
        "expected_tests_passed": report["test_results"]["expected_tests_passed"],
        "expected_tests_ignored": report["test_results"]["expected_tests_ignored"],
        "missing_expected_tests": report["test_results"]["missing_expected_tests"],
    }, sort_keys=True))
    return 0 if report["classification"] == "ALL_PINNED_AND_FALSUM_PROBES_PASSED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
