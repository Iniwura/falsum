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

PROGRAMS = {
    "resq_airspace": "A1rSpAcE1111111111111111111111111111111111111",
    "resq_delivery": "DeL1v3ry111111111111111111111111111111111111",
    "resq_gating": "GaT1ngA1rSpAcE111111111111111111111111111111",
}
TIMEOUT_SECONDS = 3600


def _checked(args: list[str], cwd: Path, env: dict[str, str], timeout: int = 120) -> str:
    result = subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True,
                            encoding="utf-8", errors="replace", check=False,
                            timeout=timeout)
    if result.returncode:
        raise RuntimeError("verification command failed: " + args[0])
    return result.stdout.strip()


def classify(exit_code: int | None, timed_out: bool, audit: dict[str, Any],
             binary_count: int, keypair_count: int, tracked_clean: bool,
             lock_unchanged: bool) -> str:
    if timed_out:
        return "TIMEOUT"
    if not audit.get("program_ids_match_source"):
        return "SOURCE_AND_CONFIG_ID_MISMATCH"
    if not audit.get("workspace_members_match_cargo"):
        return "WORKSPACE_MEMBERS_MISMATCH"
    if exit_code != 0:
        return "ANCHOR_BUILD_FAILED"
    if keypair_count:
        return "UNEXPECTED_KEYPAIR_GENERATED"
    if binary_count != len(PROGRAMS):
        return "EXPECTED_SBF_OUTPUT_MISSING"
    if not tracked_clean or not lock_unchanged:
        return "SOURCE_OR_LOCK_MODIFIED"
    return "ORIGINAL_DECLARED_ID_SBF_BUILD_SUCCEEDED"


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
        for name in PROGRAMS:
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
        classification = classify(exit_code, timed_out, audit, len(binaries),
                                  len(keypairs), tracked_clean, lock_before == lock_after)
        report = {
            "status": "PHASE5DZ_ORIGINAL_DECLARED_ID_SBF_BUILD_COMPLETED",
            "classification": classification,
            "source_repository": "resq-software/programs",
            "source_commit": dk.SOURCE_COMMIT,
            "toolchain": toolchain,
            "command": command,
            "exit_code": exit_code,
            "timed_out": timed_out,
            "anchor_key_mismatch_check_bypassed": True,
            "idl_generation_disabled": True,
            "original_declared_program_ids": PROGRAMS,
            "source_config_audit": audit,
            "source_config_audit_after_build": audit_after,
            "expected_tracked_diff_paths": ["Anchor.toml"],
            "actual_tracked_diff_paths": diff_paths,
            "verified_elf_count": len(binaries),
            "expected_elf_count": len(PROGRAMS),
            "binaries": binaries,
            "keypair_file_count": len(keypairs),
            "keypair_files_generated": bool(keypairs),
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
                "The binaries are compiled with the original source declare_id values, but no matching original program keypair is supplied or proven.",
                "This is an SBF compilation result only, not an SBF runtime, deployment, security audit or independent reproduction.",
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
        "verified_elf_count": report["verified_elf_count"],
        "keypair_file_count": report["keypair_file_count"],
        "tracked_source_unchanged": report["tracked_source_unchanged"],
    }, sort_keys=True))
    return 0 if report["classification"] == "ORIGINAL_DECLARED_ID_SBF_BUILD_SUCCEEDED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
