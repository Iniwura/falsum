#!/usr/bin/env python3
"""Run a frozen three-arm ResQ Anchor workspace-discovery build experiment.

Only aggregate metadata is written. Build logs, generated keypairs, target trees,
and temporary clones stay inside a TemporaryDirectory and are removed on exit.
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
import tomllib
from pathlib import Path
from typing import Any

# Direct execution sets sys.path[0] to scripts/, not the repository root.
# Add the root explicitly so the shared Phase5DK harness is importable in CI.
REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from scripts import phase5dk_resq_anchor_build as dk

SOURCE_URL = dk.SOURCE_URL
SOURCE_COMMIT = dk.SOURCE_COMMIT
EXPECTED_BLOBS = dk.EXPECTED_BLOBS
ID_ONLY_PATCH_SHA256 = dk.PATCH_SHA256
COMBINED_PATCH_SHA256 = "d3e099315e447612370f1333a91aa5a093aaee9cc66e2d58a69632d65892ee82"
COMBINED_PATCH_PATH = "patches/phase5dl-resq-anchor-workspace-members.patch"
BUILD_TIMEOUT_SECONDS = 3600

PROGRAMS = {
    "resq_delivery": ("resq-delivery/src/lib.rs", "resq-delivery"),
    "resq_airspace": ("resq-airspace/src/lib.rs", "resq-airspace"),
    "resq_gating": ("resq-gating/src/lib.rs", "resq-gating"),
}
ID_ERROR_RE = re.compile(
    r"(String is the wrong size|failed to parse (?:the )?(?:program )?(?:id|pubkey)|"
    r"invalid (?:base58|public key|pubkey)|base58.{0,40}(?:invalid|decode|length)|"
    r"(?:program )?id.{0,40}(?:malformed|invalid|33 bytes)|"
    r"pubkey.{0,40}(?:wrong size|invalid|decode))",
    re.IGNORECASE | re.DOTALL,
)
ERROR_LINE_RE = re.compile(
    r"(error(?:\[[A-Z]\d+\])?:|failed to|could not|cannot find|"
    r"no such command|invalid|unsupported|String is the wrong size)",
    re.IGNORECASE,
)


class Phase5DLError(RuntimeError):
    pass


def _audit_config(repo: Path) -> dict[str, Any]:
    anchor = tomllib.loads((repo / "Anchor.toml").read_text(encoding="utf-8"))
    cargo = tomllib.loads((repo / "Cargo.toml").read_text(encoding="utf-8"))
    source_ids: dict[str, str] = {}
    for program_name, (source_path, _) in PROGRAMS.items():
        source = (repo / source_path).read_text(encoding="utf-8")
        match = re.search(r'declare_id!\("([^"]+)"\)', source)
        if not match:
            raise Phase5DLError(f"missing declare_id! in pinned source: {source_path}")
        source_ids[program_name] = match.group(1)

    localnet = anchor.get("programs", {}).get("localnet", {})
    devnet = anchor.get("programs", {}).get("devnet", {})
    mismatches = [
        name for name, value in source_ids.items()
        if localnet.get(name) != value or devnet.get(name) != value
    ]
    workspace_members = anchor.get("workspace", {}).get("members")
    cargo_members = cargo.get("workspace", {}).get("members", [])
    delivery = (repo / PROGRAMS["resq_delivery"][0]).read_text(encoding="utf-8")
    airspace_constant = re.search(
        r'pub const AIRSPACE_PROGRAM_ID: Pubkey = pubkey!\("([^"]+)"\)',
        delivery,
    )
    return {
        "source_program_ids": source_ids,
        "localnet_program_ids_match_source": all(
            localnet.get(name) == value for name, value in source_ids.items()
        ),
        "devnet_program_ids_match_source": all(
            devnet.get(name) == value for name, value in source_ids.items()
        ),
        "program_ids_match_source": not mismatches,
        "program_id_mismatches": mismatches,
        "airspace_declared_id_length": len(source_ids["resq_airspace"]),
        "anchor_localnet_airspace_id_length": len(localnet.get("resq_airspace", "")),
        "delivery_airspace_constant_matches": bool(
            airspace_constant and airspace_constant.group(1) == source_ids["resq_airspace"]
        ),
        "anchor_workspace_members": workspace_members,
        "cargo_workspace_members": cargo_members,
        "workspace_members_match_cargo": workspace_members == cargo_members,
    }


def _apply_id_only_patch(repo: Path, patch: Path) -> None:
    dk._apply_patch(repo, patch)


def _apply_combined_patch(repo: Path, patch: Path) -> None:
    digest = hashlib.sha256(patch.read_bytes()).hexdigest()
    if digest != COMBINED_PATCH_SHA256:
        raise Phase5DLError("combined Phase5DL patch SHA-256 mismatch")
    dk._checked(["git", "apply", "--check", str(patch)], cwd=repo)
    dk._checked(["git", "apply", str(patch)], cwd=repo)
    dk._checked(["git", "diff", "--check"], cwd=repo)
    changed = dk._checked(["git", "diff", "--name-only"], cwd=repo).splitlines()
    if changed != ["Anchor.toml"]:
        raise Phase5DLError("combined patch changed paths outside Anchor.toml")
    numstat = dk._checked(["git", "diff", "--numstat"], cwd=repo)
    if numstat != "9\t2\tAnchor.toml":
        raise Phase5DLError("combined patch did not make exactly nine insertions and two deletions")


def _first_error_line(log: str, work_root: Path) -> str | None:
    for line in log.splitlines():
        if ERROR_LINE_RE.search(line):
            return dk._normalise_error_line(line, work_root)
    return None


def _observe(repo: Path, work_root: Path, env: dict[str, str]) -> dict[str, Any]:
    config_audit = _audit_config(repo)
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
    elif not config_audit["program_ids_match_source"] and ID_ERROR_RE.search(log):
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

    first_line = _first_error_line(log, work_root)
    signature = hashlib.sha256(first_line.encode("utf-8")).hexdigest() if first_line else None
    build_attempted = bool(
        re.search(r"(?:cargo[- ]build[- ]sbf|build-sbf|Compiling |Building program)", log, re.IGNORECASE)
    )
    return {
        "config_audit": config_audit,
        "exit_code": exit_code,
        "timed_out": timed_out,
        "first_error_category": category,
        "first_error_signature_sha256": signature,
        "first_error_excerpt": first_line[:240] if first_line else None,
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
    if combined["program_build_attempted"] and combined["first_error_category"] in {
        "TOOLCHAIN_MISMATCH",
        "DEPENDENCY_OR_COMPILER",
    }:
        return "PROGRAMS_DISCOVERED_BUT_BUILD_BLOCKED"
    if combined["first_error_category"] == "BUILD_OUTPUT_MISSING":
        return "NO_PROGRAM_OUTPUT_AFTER_MEMBERS"
    return "INCONCLUSIVE"


def run_experiment(id_patch: Path, combined_patch: Path, output: Path) -> dict[str, Any]:
    if hashlib.sha256(id_patch.read_bytes()).hexdigest() != ID_ONLY_PATCH_SHA256:
        raise Phase5DLError("frozen Phase5DK ID-only patch SHA-256 mismatch")
    if hashlib.sha256(combined_patch.read_bytes()).hexdigest() != COMBINED_PATCH_SHA256:
        raise Phase5DLError("frozen Phase5DL combined patch SHA-256 mismatch")
    toolchain = dk.verify_toolchain()
    if output.exists() or output.is_symlink():
        raise Phase5DLError("output must be a fresh, non-symlink JSON path")

    with tempfile.TemporaryDirectory(prefix="phase5dl-resq-anchor-") as temporary:
        work_root = Path(temporary)
        config = work_root / "empty-solana-config.yml"
        config.write_text("", encoding="utf-8")
        env = os.environ.copy()
        env["ANCHOR_WALLET"] = str(work_root / "no-anchor-wallet.json")
        env["SOLANA_CONFIG_FILE"] = str(config)

        original_repo = dk._clone_source(work_root, "original")
        original = _observe(original_repo, work_root, env)

        id_only_repo = dk._clone_source(work_root, "id-only")
        _apply_id_only_patch(id_only_repo, id_patch)
        id_only = _observe(id_only_repo, work_root, env)

        combined_repo = dk._clone_source(work_root, "id-plus-workspace")
        _apply_combined_patch(combined_repo, combined_patch)
        combined = _observe(combined_repo, work_root, env)

        classification = classify(original, id_only, combined)
        report = {
            "status": "PHASE5DL_RESQ_ANCHOR_WORKSPACE_EXPERIMENT_COMPLETED",
            "source": {
                "repository": "resq-software/programs",
                "commit": SOURCE_COMMIT,
                "verified_blob_count": len(EXPECTED_BLOBS),
                "verified_blobs": EXPECTED_BLOBS,
            },
            "patches": {
                "id_only": {
                    "path": dk.PATCH_PATH,
                    "sha256": ID_ONLY_PATCH_SHA256,
                    "changed_paths": ["Anchor.toml"],
                    "insertions": 2,
                    "deletions": 2,
                },
                "id_plus_workspace": {
                    "path": COMBINED_PATCH_PATH,
                    "sha256": COMBINED_PATCH_SHA256,
                    "changed_paths": ["Anchor.toml"],
                    "insertions": 9,
                    "deletions": 2,
                },
            },
            "toolchain": toolchain,
            "command": "anchor build",
            "original": original,
            "id_only": id_only,
            "id_plus_workspace_members": combined,
            "classification": classification,
            "interpretation": {
                "original_program_id_mismatch_confirmed": (
                    not original["config_audit"]["program_ids_match_source"]
                ),
                "id_only_program_ids_match_source": id_only["config_audit"]["program_ids_match_source"],
                "id_only_produced_program_binary": id_only["build_succeeded"],
                "combined_workspace_members_match_cargo": (
                    combined["config_audit"]["workspace_members_match_cargo"]
                ),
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
                "build_logs_uploaded": False,
                "temporary_clones_and_build_outputs_removed": True,
            },
            "limitations": [
                "This is one owner-run build experiment on one pinned ResQ revision, not an independent reproduction.",
                "The documented Anchor CLI 0.30.1 / Solana CLI 2.1.0 toolchain is retained even though Cargo.lock contains anchor-lang 1.0.0-rc.4 and Solana 4.1.0 crates.",
                "A build-only result does not establish program correctness, runtime behavior, exploitability, deployment safety, or production impact.",
                "No ResQ maintainer confirmation or adoption is claimed.",
                "No Telegraph evaluation-material acceptance, ranking use, or network improvement is claimed.",
            ],
        }
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(report, stream, indent=2, sort_keys=True, allow_nan=False)
            stream.write("\n")
        return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--id-only-patch", type=Path, default=Path(dk.PATCH_PATH))
    parser.add_argument("--workspace-patch", type=Path, default=Path(COMBINED_PATCH_PATH))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        report = run_experiment(
            args.id_only_patch.resolve(strict=True),
            args.workspace_patch.resolve(strict=True),
            args.output.absolute(),
        )
    except (Phase5DLError, dk.BuildHarnessError, OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.exit(1, "PHASE5DL FAIL-CLOSED: " + str(exc)[:400] + "\n")
    print(json.dumps({
        "status": report["status"],
        "classification": report["classification"],
        "original": {
            "exit_code": report["original"]["exit_code"],
            "category": report["original"]["first_error_category"],
            "binary_count": report["original"]["program_binary_count"],
        },
        "id_only": {
            "exit_code": report["id_only"]["exit_code"],
            "category": report["id_only"]["first_error_category"],
            "binary_count": report["id_only"]["program_binary_count"],
        },
        "id_plus_workspace_members": {
            "exit_code": report["id_plus_workspace_members"]["exit_code"],
            "category": report["id_plus_workspace_members"]["first_error_category"],
            "binary_count": report["id_plus_workspace_members"]["program_binary_count"],
            "program_build_attempted": report["id_plus_workspace_members"]["program_build_attempted"],
        },
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
