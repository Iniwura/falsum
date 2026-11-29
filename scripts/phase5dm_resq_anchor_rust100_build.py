#!/usr/bin/env python3
"""Run the frozen Phase5DM three-arm ResQ Anchor build under host Rust 1.100.1.

Only aggregate metadata is written. Raw command output, temporary clones,
generated keypair paths and target trees are removed with TemporaryDirectory.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from scripts import phase5dk_resq_anchor_build as dk
from scripts import phase5dl_resq_anchor_workspace_build as dl

HOST_RUST_VERSION = "1.100.1"
ANCHOR_CLI_BUILD_RUST = "1.79.0"
ANCHOR_CLI_VERSION = "0.30.1"
SOLANA_CLI_VERSION = "2.1.0"
ID_ONLY_PATCH_SHA256 = "4b1f254cc33d7168dc4dfb21ab604e3585d4b9fd3c617b498fdde2fc3f31a2b8"
ID_ONLY_PATCH_PATH = "patches/phase5dc-resq-airspace-program-id.patch"
COMBINED_PATCH_SHA256 = "d3e099315e447612370f1333a91aa5a093aaee9cc66e2d58a69632d65892ee82"
COMBINED_PATCH_PATH = "patches/phase5dl-resq-anchor-workspace-members.patch"
PROTOCOL_PATH = "data/phase5dm-resq-anchor-rust100-protocol.json"
BUILD_TIMEOUT_SECONDS = 3600
METADATA_TIMEOUT_SECONDS = 180
DIAGNOSTIC_LIMIT = 8
DIAGNOSTIC_LINE_LIMIT = 240

DIAGNOSTIC_RE = re.compile(
    r"(error(?:\[E\d+\])?:|failed to|could not|cannot find|no such command|"
    r"invalid|unsupported|updating crates\.io index|caused by:)",
    re.IGNORECASE,
)


class Phase5DMError(RuntimeError):
    pass


def _checked(args: list[str], *, cwd: Path | None = None, timeout: int = 120) -> str:
    result = subprocess.run(
        args,
        cwd=cwd,
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    if result.returncode != 0:
        raise Phase5DMError(f"verification command failed: {args[0]}")
    return result.stdout.strip()


def verify_toolchain() -> dict[str, str]:
    versions = {
        "rustc": _checked(["rustc", "--version"]),
        "cargo": _checked(["cargo", "--version"]),
        "rustup_active_toolchain": _checked(["rustup", "show", "active-toolchain"]),
        "anchor": _checked(["anchor", "--version"]),
        "solana": _checked(["solana", "--version"]),
        "cargo_build_sbf": _checked(["cargo", "build-sbf", "--version"], timeout=60),
    }
    if not versions["rustc"].startswith(f"rustc {HOST_RUST_VERSION} "):
        raise Phase5DMError("host rustc is not exactly 1.100.1")
    if not versions["cargo"].startswith(f"cargo {HOST_RUST_VERSION} "):
        raise Phase5DMError("host Cargo is not exactly 1.100.1")
    if not versions["rustup_active_toolchain"].startswith(f"{HOST_RUST_VERSION}-"):
        raise Phase5DMError("active host Rust toolchain is not exactly 1.100.1")
    if not versions["anchor"].startswith(f"anchor-cli {ANCHOR_CLI_VERSION}"):
        raise Phase5DMError("Anchor CLI is not exactly 0.30.1")
    if not versions["solana"].startswith(f"solana-cli {SOLANA_CLI_VERSION}"):
        raise Phase5DMError("Solana CLI is not exactly 2.1.0")
    if not versions["cargo_build_sbf"].startswith("solana-cargo-build-sbf 2.1.0"):
        raise Phase5DMError("cargo-build-sbf is not exactly 2.1.0")
    platform_match = re.search(r"platform-tools v([0-9.]+)", versions["cargo_build_sbf"])
    if not platform_match or platform_match.group(1) != "1.43":
        raise Phase5DMError("SBF platform-tools is not exactly 1.43")

    expected_env = {
        "FALSUM_ANCHOR_CLI_BUILD_RUST": ANCHOR_CLI_BUILD_RUST,
        "FALSUM_ANCHOR_CLI_SOURCE_COMMIT": "e6d7dafe12da661a36ad1b4f3b5970e8986e5321",
        "FALSUM_ANCHOR_CLI_TIME_VERSION": "0.3.36",
    }
    for name, expected in expected_env.items():
        if os.environ.get(name) != expected:
            raise Phase5DMError(f"missing or incorrect pinned environment: {name}")
    lock_sha = os.environ.get("FALSUM_ANCHOR_CLI_LOCK_SHA256", "")
    if not re.fullmatch(r"[0-9a-f]{64}", lock_sha):
        raise Phase5DMError("temporary Anchor CLI Cargo.lock SHA-256 is missing or invalid")
    versions["anchor_cli_build_host_rust"] = ANCHOR_CLI_BUILD_RUST
    versions["anchor_cli_source_commit"] = expected_env["FALSUM_ANCHOR_CLI_SOURCE_COMMIT"]
    versions["anchor_cli_installer_time_dependency"] = expected_env["FALSUM_ANCHOR_CLI_TIME_VERSION"]
    versions["anchor_cli_cargo_lock_sha256"] = lock_sha
    versions["sbf_platform_tools"] = platform_match.group(1)
    return versions


def _diagnostics(output: str, work_root: Path) -> list[str]:
    selected = [line for line in output.splitlines() if DIAGNOSTIC_RE.search(line)]
    return [dk._normalise_error_line(line, work_root)[:DIAGNOSTIC_LINE_LIMIT] for line in selected[-DIAGNOSTIC_LIMIT:]]


def _run_metadata(repo: Path, work_root: Path, env: dict[str, str]) -> dict[str, Any]:
    try:
        result = subprocess.run(
            ["cargo", "metadata", "--no-deps", "--format-version", "1", "--locked"],
            cwd=repo,
            env=env,
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=METADATA_TIMEOUT_SECONDS,
        )
        combined = (result.stdout or "") + "\n" + (result.stderr or "")
        diagnostics = _diagnostics(combined, work_root)
        if result.returncode == 0:
            try:
                payload = json.loads(result.stdout)
            except json.JSONDecodeError:
                return {
                    "exit_code": result.returncode,
                    "workspace_member_count": None,
                    "package_count": None,
                    "diagnostic_count": 1,
                    "diagnostics": ["cargo metadata returned invalid JSON"],
                }
            return {
                "exit_code": 0,
                "workspace_member_count": len(payload.get("workspace_members", [])),
                "package_count": len(payload.get("packages", [])),
                "diagnostic_count": len(diagnostics),
                "diagnostics": diagnostics,
            }
        return {
            "exit_code": result.returncode,
            "workspace_member_count": None,
            "package_count": None,
            "diagnostic_count": len(diagnostics),
            "diagnostics": diagnostics,
        }
    except subprocess.TimeoutExpired:
        return {
            "exit_code": None,
            "timed_out": True,
            "workspace_member_count": None,
            "package_count": None,
            "diagnostic_count": 0,
            "diagnostics": [],
        }
    except OSError:
        return {
            "exit_code": 127,
            "workspace_member_count": None,
            "package_count": None,
            "diagnostic_count": 0,
            "diagnostics": [],
        }


def _observe(repo: Path, work_root: Path, env: dict[str, str]) -> dict[str, Any]:
    config_audit = dl._audit_config(repo)
    metadata = _run_metadata(repo, work_root, env)
    try:
        result = subprocess.run(
            ["anchor", "build"],
            cwd=repo,
            env=env,
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=BUILD_TIMEOUT_SECONDS,
        )
        log = (result.stdout or "") + "\n" + (result.stderr or "")
        exit_code: int | None = result.returncode
        timed_out = False
    except subprocess.TimeoutExpired as exc:
        stdout = exc.stdout.decode("utf-8", "replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        stderr = exc.stderr.decode("utf-8", "replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
        log = stdout + "\n" + stderr
        exit_code = None
        timed_out = True
    except OSError:
        log = ""
        exit_code = 127
        timed_out = False

    target_deploy = repo / "target" / "deploy"
    binaries = sorted(target_deploy.glob("*.so"))
    if timed_out:
        category = "TIMEOUT"
    elif not config_audit["program_ids_match_source"] and dl.ID_ERROR_RE.search(log):
        category = "MALFORMED_PROGRAM_ID"
    elif dk.TOOLCHAIN_RE.search(log):
        category = "TOOLCHAIN_MISMATCH"
    elif dk.DEPENDENCY_RE.search(log):
        category = "DEPENDENCY_OR_COMPILER"
    elif exit_code == 0 and not binaries:
        category = "BUILD_OUTPUT_MISSING"
    elif exit_code == 0 and binaries:
        category = "NONE"
    else:
        category = "OTHER"

    diagnostics = _diagnostics(log, work_root)
    diagnostic_digest = (
        hashlib.sha256("\n".join(diagnostics).encode("utf-8")).hexdigest()
        if diagnostics else None
    )
    build_attempted = bool(
        re.search(r"(?:cargo[- ]build[- ]sbf|build-sbf|Compiling |Building program)", log, re.IGNORECASE)
    )
    return {
        "config_audit": config_audit,
        "cargo_metadata_preflight": metadata,
        "exit_code": exit_code,
        "timed_out": timed_out,
        "first_error_category": category,
        "diagnostic_tail_count": len(diagnostics),
        "diagnostic_tail": diagnostics,
        "diagnostic_tail_sha256": diagnostic_digest,
        "target_deploy_directory_exists": target_deploy.is_dir(),
        "program_binary_count": len(binaries),
        "build_succeeded": exit_code == 0 and bool(binaries) and not timed_out,
        "program_build_attempted": build_attempted,
    }


def classify(original: dict[str, Any], id_only: dict[str, Any], combined: dict[str, Any]) -> str:
    if original["first_error_category"] != "MALFORMED_PROGRAM_ID":
        return "BASELINE_ID_FAILURE_NOT_CONFIRMED"
    if id_only["first_error_category"] != "BUILD_OUTPUT_MISSING":
        return "ID_ONLY_RESULT_CHANGED_OR_INCONCLUSIVE"
    if combined["build_succeeded"]:
        return "WORKSPACE_MEMBERS_BUILD_SUCCEEDED"
    if combined["program_build_attempted"]:
        return "PROGRAM_BUILD_REACHED_BUT_BLOCKED"
    if combined["cargo_metadata_preflight"]["exit_code"] not in (0,):
        return "HOST_CARGO_METADATA_BLOCKED"
    if combined["first_error_category"] == "BUILD_OUTPUT_MISSING":
        return "NO_PROGRAM_OUTPUT_AFTER_MEMBERS"
    return "INCONCLUSIVE"


def run_experiment(id_patch: Path, combined_patch: Path, output: Path) -> dict[str, Any]:
    if hashlib.sha256(id_patch.read_bytes()).hexdigest() != ID_ONLY_PATCH_SHA256:
        raise Phase5DMError("frozen Phase5DK ID-only patch SHA-256 mismatch")
    if hashlib.sha256(combined_patch.read_bytes()).hexdigest() != COMBINED_PATCH_SHA256:
        raise Phase5DMError("frozen Phase5DL combined patch SHA-256 mismatch")
    if output.exists() or output.is_symlink():
        raise Phase5DMError("output must be a fresh, non-symlink JSON path")

    toolchain = verify_toolchain()
    with tempfile.TemporaryDirectory(prefix="phase5dm-resq-anchor-") as temporary:
        work_root = Path(temporary)
        config = work_root / "empty-solana-config.yml"
        config.write_text("", encoding="utf-8")
        env = os.environ.copy()
        env["ANCHOR_WALLET"] = str(work_root / "no-anchor-wallet.json")
        env["SOLANA_CONFIG_FILE"] = str(config)

        original_repo = dk._clone_source(work_root, "original")
        original = _observe(original_repo, work_root, env)

        id_only_repo = dk._clone_source(work_root, "id-only")
        dl._apply_id_only_patch(id_only_repo, id_patch)
        id_only = _observe(id_only_repo, work_root, env)

        combined_repo = dk._clone_source(work_root, "id-plus-workspace")
        dl._apply_combined_patch(combined_repo, combined_patch)
        combined = _observe(combined_repo, work_root, env)

        classification = classify(original, id_only, combined)
        report = {
            "status": "PHASE5DM_RESQ_ANCHOR_RUST100_EXPERIMENT_COMPLETED",
            "protocol": PROTOCOL_PATH,
            "source": {
                "repository": "resq-software/programs",
                "commit": dk.SOURCE_COMMIT,
                "verified_blob_count": len(dk.EXPECTED_BLOBS),
                "verified_blobs": dk.EXPECTED_BLOBS,
            },
            "patches": {
                "id_only": {"path": ID_ONLY_PATCH_PATH, "sha256": ID_ONLY_PATCH_SHA256},
                "id_plus_workspace_members": {
                    "path": COMBINED_PATCH_PATH, "sha256": COMBINED_PATCH_SHA256
                },
            },
            "toolchain": toolchain,
            "phase5dl_comparison": {
                "host_rustc": "1.79.0",
                "anchor_cli": "0.30.1",
                "solana_cli": "2.1.0",
                "classification": "INCONCLUSIVE",
                "combined_arm_program_build_attempted": False,
                "combined_arm_program_binary_count": 0,
                "run_id": 46275650742,
            },
            "command": "anchor build",
            "original": original,
            "id_only": id_only,
            "id_plus_workspace_members": combined,
            "classification": classification,
            "interpretation": {
                "original_program_id_mismatch_confirmed": not original["config_audit"]["program_ids_match_source"],
                "id_only_program_ids_match_source": id_only["config_audit"]["program_ids_match_source"],
                "id_only_produced_program_binary": id_only["build_succeeded"],
                "combined_workspace_members_match_cargo": combined["config_audit"]["workspace_members_match_cargo"],
                "combined_metadata_preflight_passed": combined["cargo_metadata_preflight"]["exit_code"] == 0,
                "combined_program_build_attempted": combined["program_build_attempted"],
                "combined_build_succeeded": combined["build_succeeded"],
                "independent_reproduction": False,
                "resq_maintainer_adoption": False,
                "telegraph_material_acceptance": False,
                "telegraph_ranking_change": False,
                "deployment_or_runtime_test": False,
            },
            "safety": {
                "external_repository_modified": False,
                "external_writes": False,
                "rpc_requests": False,
                "transactions": False,
                "deployment": False,
                "wallet_or_signature": False,
                "paid_services": False,
                "generated_keypairs_uploaded": False,
                "raw_build_logs_uploaded": False,
                "only_sanitized_diagnostics_uploaded": True,
                "temporary_clones_and_build_outputs_removed": True,
            },
            "limitations": [
                "This is an owner-run compatibility experiment on one pinned ResQ revision, not independent reproduction.",
                "The Anchor CLI binary is compiled under host Rust 1.79.0 to avoid the separately observed Anchor CLI compiler failure under Rust 1.100.1; the experiment's host rustc/Cargo are exactly 1.100.1.",
                "The documented Anchor CLI 0.30.1 / Solana CLI 2.1.0 pair may not support the source's newer Anchor 1.0.0-rc.4 and Solana 3.x/4.x dependencies.",
                "A build-only result does not establish program correctness, runtime behavior, exploitability, deployment safety or production impact.",
                "No ResQ maintainer confirmation, independent reproduction or adoption is claimed.",
                "No Telegraph evaluation-material acceptance, ranking use or network improvement is claimed."
            ],
        }
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(report, stream, indent=2, sort_keys=True, allow_nan=False)
            stream.write("\n")
        return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--id-only-patch", type=Path, default=Path(ID_ONLY_PATCH_PATH))
    parser.add_argument("--workspace-patch", type=Path, default=Path(COMBINED_PATCH_PATH))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        report = run_experiment(
            args.id_only_patch.resolve(strict=True),
            args.workspace_patch.resolve(strict=True),
            args.output.absolute(),
        )
    except (Phase5DMError, dk.BuildHarnessError, dl.Phase5DLError, OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.exit(1, "PHASE5DM FAIL-CLOSED: " + str(exc)[:400] + "\n")
    print(json.dumps({
        "status": report["status"],
        "classification": report["classification"],
        "original": {
            "exit_code": report["original"]["exit_code"],
            "category": report["original"]["first_error_category"],
            "metadata_exit": report["original"]["cargo_metadata_preflight"]["exit_code"],
            "binary_count": report["original"]["program_binary_count"],
        },
        "id_only": {
            "exit_code": report["id_only"]["exit_code"],
            "category": report["id_only"]["first_error_category"],
            "metadata_exit": report["id_only"]["cargo_metadata_preflight"]["exit_code"],
            "binary_count": report["id_only"]["program_binary_count"],
        },
        "id_plus_workspace_members": {
            "exit_code": report["id_plus_workspace_members"]["exit_code"],
            "category": report["id_plus_workspace_members"]["first_error_category"],
            "metadata_exit": report["id_plus_workspace_members"]["cargo_metadata_preflight"]["exit_code"],
            "binary_count": report["id_plus_workspace_members"]["program_binary_count"],
            "program_build_attempted": report["id_plus_workspace_members"]["program_build_attempted"],
        },
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
