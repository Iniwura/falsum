#!/usr/bin/env python3
"""Compile the original ResQ declared IDs with Anchor's documented --ignore-keys mode."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import phase5dk_resq_anchor_build as dk
from scripts import phase5dl_resq_anchor_workspace_build as dl
from scripts import phase5dm_resq_anchor_rust100_build as dm
from scripts import phase5dn_resq_anchor_rc4_build as dn
from scripts import phase5dy_resq_programtest_runtime as dy

PROGRAM_NAMES = (
    "resq_airspace",
    "resq_delivery",
    "resq_gating",
)
TIMEOUT_SECONDS = 3600
SBF_RUNTIME_TIMEOUT_SECONDS = 5400


def _checked(args: list[str], cwd: Path, env: dict[str, str], timeout: int = 120) -> str:
    result = subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True,
                            encoding="utf-8", errors="replace", check=False,
                            timeout=timeout)
    if result.returncode:
        raise RuntimeError("verification command failed: " + args[0])
    return result.stdout.strip()


def classify(exit_code: int | None, timed_out: bool, audit: dict[str, Any],
             binary_count: int, keypair_count: int, ephemeral_keypairs_safe: bool,
             tracked_clean: bool, lock_unchanged: bool) -> str:
    if timed_out:
        return "TIMEOUT"
    if not audit.get("program_ids_match_source"):
        return "SOURCE_AND_CONFIG_ID_MISMATCH"
    if not audit.get("workspace_members_match_cargo"):
        return "WORKSPACE_MEMBERS_MISMATCH"
    if exit_code != 0:
        return "ANCHOR_BUILD_FAILED"
    if keypair_count != len(PROGRAM_NAMES) or not ephemeral_keypairs_safe:
        return "UNEXPECTED_OR_UNSAFE_KEYPAIR_GENERATED"
    if binary_count != len(PROGRAM_NAMES):
        return "EXPECTED_SBF_OUTPUT_MISSING"
    if not tracked_clean or not lock_unchanged:
        return "SOURCE_OR_LOCK_MODIFIED"
    return "ORIGINAL_DECLARED_ID_SBF_BUILD_SUCCEEDED"


def inspect_and_remove_ephemeral_keypairs(
    deploy: Path, env: dict[str, str], declared_ids: dict[str, str]
) -> tuple[bool, list[dict[str, str]], list[str]]:
    paths = sorted(deploy.glob("*-keypair.json")) if deploy.exists() else []
    if not isinstance(declared_ids, dict) or set(declared_ids) != set(PROGRAM_NAMES):
        return False, [], []
    source_ids = [declared_ids[name] for name in PROGRAM_NAMES]
    if (any(not isinstance(value, str) or not value for value in source_ids)
            or len(set(source_ids)) != len(PROGRAM_NAMES)):
        return False, [], []
    original_ids = set(source_ids)
    expected_names = {f"{name}-keypair.json" for name in PROGRAM_NAMES}
    actual_names = {path.name for path in paths}
    records: list[dict[str, str]] = []
    safe = actual_names == expected_names and len(paths) == len(PROGRAM_NAMES)
    if safe:
        for name in PROGRAM_NAMES:
            path = deploy / f"{name}-keypair.json"
            if path.is_symlink() or not path.is_file():
                safe = False
                break
            try:
                secret = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                safe = False
                break
            if (not isinstance(secret, list) or len(secret) != 64
                    or any(type(value) is not int or value < 0 or value > 255
                           for value in secret)):
                safe = False
                break
            public_key = _checked(["solana-keygen", "pubkey", str(path)], deploy, env)
            if not public_key or public_key in original_ids:
                safe = False
                break
            records.append({"file": path.name, "public_key": public_key,
                            "matches_any_original_declared_id": "false"})
    removed: list[str] = []
    if safe:
        for path in paths:
            path.unlink()
            removed.append(path.name)
        safe = not list(deploy.glob("*-keypair.json"))
    return safe, records, removed


def classify_runtime(exit_code: int | None, timed_out: bool, tests: dict[str, Any],
                     source_clean: bool, lock_unchanged: bool) -> str:
    if timed_out:
        return "SBF_RUNTIME_TIMEOUT"
    if exit_code != 0:
        return "SBF_RUNTIME_TESTS_FAILED"
    if tests.get("expected_tests_observed") != tests.get("expected_test_count"):
        return "SBF_RUNTIME_EXPECTED_TESTS_MISSING"
    if not dy.expected_suite_passed(tests):
        return "SBF_RUNTIME_EXPECTED_TESTS_NOT_PASSED"
    if not source_clean or not lock_unchanged:
        return "SBF_RUNTIME_SOURCE_OR_LOCK_MODIFIED"
    return "ORIGINAL_ID_SBF_RUNTIME_PASSED"


def run(output: Path) -> dict[str, Any]:
    toolchain = dn.verify_toolchain()
    if toolchain["sbf_platform_tools"] != "1.52":
        raise RuntimeError("SBF platform-tools version differs from frozen 1.52")
    with tempfile.TemporaryDirectory(prefix="falsum-resq-original-id-sbf-") as temp:
        work = Path(temp)
        repo = dk._clone_source(work, "original-ids")
        patch = ROOT / dn.WORKSPACE_PATCH_PATH
        dl._apply_combined_patch(repo, patch)
        audit = dl._audit_config(repo)
        if not audit.get("program_ids_match_source") or not audit.get("workspace_members_match_cargo"):
            raise RuntimeError("original source/config ID or workspace audit failed")
        lock_before = hashlib.sha256((repo / "Cargo.lock").read_bytes()).hexdigest()
        tracked_inputs = [
            "Anchor.toml", "Cargo.lock",
            "resq-airspace/src/lib.rs",
            "resq-delivery/src/lib.rs",
            "resq-gating/src/lib.rs",
        ]
        inputs_before = {
            name: hashlib.sha256((repo / name).read_bytes()).hexdigest()
            for name in tracked_inputs
        }
        env = os.environ.copy()
        env["CARGO_TERM_COLOR"] = "never"
        env["RUST_BACKTRACE"] = "0"
        env["ANCHOR_WALLET"] = str(work / "no-anchor-wallet.json")
        config = work / "empty-solana-config.yml"
        config.write_text("", encoding="utf-8")
        env["SOLANA_CONFIG_FILE"] = str(config)
        command = ["anchor", "build", "--ignore-keys", "--no-idl"]
        try:
            result = subprocess.run(command, cwd=repo, env=env, capture_output=True,
                                    text=True, encoding="utf-8", errors="replace",
                                    check=False, timeout=TIMEOUT_SECONDS)
            exit_code: int | None = result.returncode
            timed_out = False
            log = (result.stdout or "") + "\n" + (result.stderr or "")
        except subprocess.TimeoutExpired as exc:
            exit_code = None
            timed_out = True
            def decode(value):
                return value.decode("utf-8", "replace") if isinstance(value, bytes) else (value or "")
            log = decode(exc.stdout) + "\n" + decode(exc.stderr)
        deploy = repo / "target" / "deploy"
        binaries = {}
        for name in PROGRAM_NAMES:
            path = deploy / f"{name}.so"
            if path.is_file() and not path.is_symlink():
                with path.open("rb") as stream:
                    magic = stream.read(4)
                if magic == b"\x7fELF" and path.stat().st_size > 64:
                    binaries[name] = {
                        "size_bytes": path.stat().st_size,
                        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                    }
        keypairs = sorted(deploy.glob("*-keypair.json")) if deploy.exists() else []
        ephemeral_keypairs_safe, keypair_records, removed_keypairs = (
            inspect_and_remove_ephemeral_keypairs(deploy, env, audit["source_program_ids"])
        )
        lock_after = hashlib.sha256((repo / "Cargo.lock").read_bytes()).hexdigest()
        inputs_after = {
            name: hashlib.sha256((repo / name).read_bytes()).hexdigest()
            for name in tracked_inputs
        }
        diff_paths = _checked(["git", "diff", "--name-only", "HEAD"], repo, env).splitlines()
        audit_after = dl._audit_config(repo)
        tracked_clean = (
            inputs_before == inputs_after
            and diff_paths == ["Anchor.toml"]
            and audit_after.get("program_ids_match_source")
            and audit_after.get("workspace_members_match_cargo")
        )
        build_classification = classify(
            exit_code, timed_out, audit, len(binaries), len(keypairs),
            ephemeral_keypairs_safe, tracked_clean, lock_before == lock_after
        )
        sbf_runtime = {
            "classification": "NOT_RUN_BUILD_PREREQUISITE_FAILED",
            "exit_code": None,
            "timed_out": False,
            "test_results": None,
            "source_unchanged_after_tests": None,
            "cargo_lock_unchanged_after_tests": None,
            "bpf_out_dir": str(deploy),
            "program_test_version": "3.1.10",
            "program_test_source_ref": "anza-xyz/agave:v3.1.10",
            "program_test_source_blob": "d5d13977d5ef7faa844ed60e36da1edbc541f5e3",
            "bpf_preferred_by_program_test": True,
            "native_processor_fallback_allowed": False,
        }
        if build_classification == "ORIGINAL_DECLARED_ID_SBF_BUILD_SUCCEEDED":
            runtime_env = env.copy()
            runtime_env["BPF_OUT_DIR"] = str(deploy.resolve())
            runtime_command = ["cargo", "test", "--workspace", "--tests", "--locked",
                               "--", "--test-threads=1"]
            try:
                runtime_result = subprocess.run(
                    runtime_command, cwd=repo, env=runtime_env,
                    capture_output=True, text=True, encoding="utf-8",
                    errors="replace", check=False,
                    timeout=SBF_RUNTIME_TIMEOUT_SECONDS,
                )
                runtime_exit: int | None = runtime_result.returncode
                runtime_timed_out = False
                runtime_log = (runtime_result.stdout or "") + "\n" + (runtime_result.stderr or "")
            except subprocess.TimeoutExpired as exc:
                runtime_exit = None
                runtime_timed_out = True
                def decode_runtime(value):
                    return value.decode("utf-8", "replace") if isinstance(value, bytes) else (value or "")
                runtime_log = decode_runtime(exc.stdout) + "\n" + decode_runtime(exc.stderr)
            runtime_tests = dy.parse_test_output(runtime_log)
            lock_after_runtime = hashlib.sha256((repo / "Cargo.lock").read_bytes()).hexdigest()
            inputs_after_runtime = {
                name: hashlib.sha256((repo / name).read_bytes()).hexdigest()
                for name in tracked_inputs
            }
            diff_paths_after_runtime = _checked(
                ["git", "diff", "--name-only", "HEAD"], repo, runtime_env
            ).splitlines()
            audit_after_runtime = dl._audit_config(repo)
            source_clean_after_runtime = (
                inputs_before == inputs_after_runtime
                and diff_paths_after_runtime == ["Anchor.toml"]
                and audit_after_runtime.get("program_ids_match_source")
                and audit_after_runtime.get("workspace_members_match_cargo")
            )
            runtime_classification = classify_runtime(
                runtime_exit, runtime_timed_out, runtime_tests,
                source_clean_after_runtime, lock_after_runtime == lock_before,
            )
            sbf_runtime = {
                **sbf_runtime,
                "classification": runtime_classification,
                "command": runtime_command,
                "exit_code": runtime_exit,
                "timed_out": runtime_timed_out,
                "test_results": runtime_tests,
                "source_unchanged_after_tests": source_clean_after_runtime,
                "cargo_lock_unchanged_after_tests": lock_after_runtime == lock_before,
                "actual_tracked_diff_paths": diff_paths_after_runtime,
                "source_config_audit_after_tests": audit_after_runtime,
                "diagnostics": dm._diagnostics(runtime_log, work)[-8:],
            }
        classification = (
            "ORIGINAL_DECLARED_ID_SBF_BUILD_AND_RUNTIME_PASSED"
            if build_classification == "ORIGINAL_DECLARED_ID_SBF_BUILD_SUCCEEDED"
            and sbf_runtime["classification"] == "ORIGINAL_ID_SBF_RUNTIME_PASSED"
            else "ORIGINAL_DECLARED_ID_SBF_BUILD_SUCCEEDED_RUNTIME_NOT_PASSED"
            if build_classification == "ORIGINAL_DECLARED_ID_SBF_BUILD_SUCCEEDED"
            else build_classification
        )
        report = {
            "status": "PHASE5DZ_ORIGINAL_DECLARED_ID_SBF_BUILD_COMPLETED",
            "classification": classification,
            "build_classification": build_classification,
            "sbf_runtime": sbf_runtime,
            "source_repository": "resq-software/programs",
            "source_commit": dk.SOURCE_COMMIT,
            "toolchain": toolchain,
            "command": command,
            "exit_code": exit_code,
            "timed_out": timed_out,
            "anchor_key_mismatch_check_bypassed": True,
            "idl_generation_disabled": True,
            "original_declared_program_ids": audit["source_program_ids"],
            "source_config_audit": audit,
            "source_config_audit_after_build": audit_after,
            "expected_tracked_diff_paths": ["Anchor.toml"],
            "actual_tracked_diff_paths": diff_paths,
            "verified_elf_count": len(binaries),
            "expected_elf_count": len(PROGRAM_NAMES),
            "binaries": binaries,
            "keypair_file_count": len(keypairs),
            "keypair_files_generated": bool(keypairs),
            "ephemeral_keypairs_verified": ephemeral_keypairs_safe,
            "ephemeral_keypair_public_records": keypair_records,
            "ephemeral_keypair_files_removed_before_runtime": removed_keypairs,
            "no_keypair_files_remain_for_runtime": not list(deploy.glob("*-keypair.json")),
            "tracked_source_unchanged": tracked_clean,
            "cargo_lock_unchanged": lock_before == lock_after,
            "deployment": False,
            "rpc_requests": False,
            "transactions": False,
            "wallet_or_signature": False,
            "original_program_keypair_proven": False,
            "runtime_correctness_proven": False,
            "independent_reproduction": False,
            "diagnostics": dm._diagnostics(log, work)[-8:],
            "limitations": [
                "Anchor --ignore-keys bypasses only the keypair-versus-declare_id check; no deployment or signing is performed.",
                "Anchor generated disposable local keypairs; their public keys were checked not to match original declared IDs, and the files were deleted before SBF runtime tests.",
                "No matching original program keypair is supplied or proven; generated local keypairs do not establish deployment authority.",
                "A passing local SBF runtime is not public-cluster deployment, a security audit or independent reproduction.",
            ],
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
        report = run(args.output.absolute())
    except (RuntimeError, OSError, subprocess.SubprocessError) as exc:
        parser.exit(1, "Phase5DZ fail-closed: " + str(exc)[:300] + "\n")
    print(json.dumps({
        "classification": report["classification"],
        "exit_code": report["exit_code"],
        "build_classification": report["build_classification"],
        "runtime_classification": report["sbf_runtime"]["classification"],
        "runtime_passed": (report["sbf_runtime"]["test_results"] or {}).get("passed"),
        "runtime_failed": (report["sbf_runtime"]["test_results"] or {}).get("failed"),
        "verified_elf_count": report["verified_elf_count"],
        "keypair_file_count": report["keypair_file_count"],
        "tracked_source_unchanged": report["tracked_source_unchanged"],
    }, sort_keys=True))
    return 0 if report["classification"] == "ORIGINAL_DECLARED_ID_SBF_BUILD_AND_RUNTIME_PASSED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
