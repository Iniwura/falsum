#!/usr/bin/env python3
"""Run the Phase5DN exact-source ResQ build with the matching Anchor RC4 toolchain."""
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

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import phase5dk_resq_anchor_build as dk
from scripts import phase5dl_resq_anchor_workspace_build as dl
from scripts import phase5dm_resq_anchor_rust100_build as dm

HOST_RUST = "1.100.1"
ANCHOR_VERSION = "1.0.0-rc.4"
ANCHOR_SOURCE_COMMIT = "750b9338820ee5708e21034df3c2ff0864a4936c"
SOLANA_VERSION = "3.1.10"
ID_PATCH_SHA256 = "4b1f254cc33d7168dc4dfb21ab604e3585d4b9fd3c617b498fdde2fc3f31a2b8"
ID_PATCH_PATH = "patches/phase5dc-resq-airspace-program-id.patch"
WORKSPACE_PATCH_SHA256 = "d3e099315e447612370f1333a91aa5a093aaee9cc66e2d58a69632d65892ee82"
WORKSPACE_PATCH_PATH = "patches/phase5dl-resq-anchor-workspace-members.patch"
PROTOCOL_PATH = "data/phase5dn-resq-anchor-rc4-toolchain-protocol.json"


class Phase5DNError(RuntimeError):
    pass


def _checked(args: list[str], *, timeout: int = 120) -> str:
    result = subprocess.run(
        args,
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    if result.returncode != 0:
        raise Phase5DNError(f"toolchain verification failed: {args[0]}")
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
    if not versions["rustc"].startswith(f"rustc {HOST_RUST} "):
        raise Phase5DNError("host rustc is not exactly 1.100.1")
    if not versions["cargo"].startswith(f"cargo {HOST_RUST} "):
        raise Phase5DNError("host Cargo is not exactly 1.100.1")
    if not versions["rustup_active_toolchain"].startswith(f"{HOST_RUST}-"):
        raise Phase5DNError("active host toolchain is not exactly 1.100.1")
    if not versions["anchor"].startswith(f"anchor-cli {ANCHOR_VERSION}"):
        raise Phase5DNError("Anchor CLI is not exactly 1.0.0-rc.4")
    if not versions["solana"].startswith(f"solana-cli {SOLANA_VERSION}"):
        raise Phase5DNError("Solana CLI is not exactly 3.1.10")
    if not versions["cargo_build_sbf"].startswith(f"solana-cargo-build-sbf {SOLANA_VERSION}"):
        raise Phase5DNError("cargo-build-sbf does not match Solana CLI 3.1.10")
    platform_match = re.search(r"platform-tools v([0-9.]+)", versions["cargo_build_sbf"])
    if not platform_match:
        raise Phase5DNError("cargo-build-sbf did not report its platform-tools version")
    if os.environ.get("FALSUM_ANCHOR_CLI_SOURCE_COMMIT") != ANCHOR_SOURCE_COMMIT:
        raise Phase5DNError("Anchor CLI source commit is not the frozen v1.0.0-rc.4 commit")
    if os.environ.get("FALSUM_ANCHOR_CLI_TAG") != "v1.0.0-rc.4":
        raise Phase5DNError("Anchor CLI source tag is not v1.0.0-rc.4")
    versions["anchor_cli_source_commit"] = ANCHOR_SOURCE_COMMIT
    versions["anchor_cli_tag"] = "v1.0.0-rc.4"
    versions["sbf_platform_tools"] = platform_match.group(1)
    return versions


def classify(combined: dict[str, Any]) -> str:
    if combined["build_succeeded"]:
        return "WORKSPACE_MEMBERS_BUILD_SUCCEEDED"
    if combined["program_build_attempted"]:
        return "PROGRAM_BUILD_REACHED_BUT_BLOCKED"
    if combined["cargo_metadata_preflight"]["exit_code"] not in (0,):
        return "HOST_CARGO_METADATA_BLOCKED"
    if combined["first_error_category"] == "BUILD_OUTPUT_MISSING":
        return "NO_PROGRAM_OUTPUT_AFTER_MEMBERS"
    return "INCONCLUSIVE"


def run_experiment(id_patch: Path, workspace_patch: Path, output: Path) -> dict[str, Any]:
    if hashlib.sha256(id_patch.read_bytes()).hexdigest() != ID_PATCH_SHA256:
        raise Phase5DNError("frozen Phase5DK ID-only patch SHA-256 mismatch")
    if hashlib.sha256(workspace_patch.read_bytes()).hexdigest() != WORKSPACE_PATCH_SHA256:
        raise Phase5DNError("frozen Phase5DL combined patch SHA-256 mismatch")
    if output.exists() or output.is_symlink():
        raise Phase5DNError("output must be a fresh, non-symlink JSON path")

    toolchain = verify_toolchain()
    with tempfile.TemporaryDirectory(prefix="phase5dn-resq-anchor-rc4-") as temporary:
        work_root = Path(temporary)
        config = work_root / "empty-solana-config.yml"
        config.write_text("", encoding="utf-8")
        env = os.environ.copy()
        env["ANCHOR_WALLET"] = str(work_root / "no-anchor-wallet.json")
        env["SOLANA_CONFIG_FILE"] = str(config)

        original_repo = dk._clone_source(work_root, "original")
        original = dm._observe(original_repo, work_root, env)

        id_only_repo = dk._clone_source(work_root, "id-only")
        dl._apply_id_only_patch(id_only_repo, id_patch)
        id_only = dm._observe(id_only_repo, work_root, env)

        combined_repo = dk._clone_source(work_root, "id-plus-workspace")
        dl._apply_combined_patch(combined_repo, workspace_patch)
        combined = dm._observe(combined_repo, work_root, env)

        classification = classify(combined)
        report = {
            "status": "PHASE5DN_RESQ_ANCHOR_RC4_EXPERIMENT_COMPLETED",
            "protocol": PROTOCOL_PATH,
            "source": {
                "repository": "resq-software/programs",
                "commit": dk.SOURCE_COMMIT,
                "verified_blob_count": len(dk.EXPECTED_BLOBS),
                "verified_blobs": dk.EXPECTED_BLOBS,
            },
            "patches": {
                "id_only": {"path": ID_PATCH_PATH, "sha256": ID_PATCH_SHA256},
                "id_plus_workspace_members": {
                    "path": WORKSPACE_PATCH_PATH, "sha256": WORKSPACE_PATCH_SHA256
                },
            },
            "toolchain": toolchain,
            "source_toolchain_mismatch": {
                "resq_anchor_lang": "1.0.0-rc.4",
                "resq_anchor_client": "1.0.0-rc.2",
                "readme_anchor_cli": "0.30.1",
                "readme_solana_cli": "2.1.0",
                "flake_anchor_cli": "0.30.1",
                "agents_anchor_framework": "0.30",
                "anchor_cli_workspace_anchor_lang": "1.0.0-rc.4",
                "anchor_cli_workspace_anchor_client": "1.0.0-rc.4",
                "anchor_cli_solana_client": "3.0.0",
            },
            "command": "anchor build",
            "original": original,
            "id_only": id_only,
            "id_plus_workspace_members": combined,
            "classification": classification,
            "interpretation": {
                "original_program_id_mismatch_confirmed": not original["config_audit"]["program_ids_match_source"],
                "id_only_program_ids_match_source": id_only["config_audit"]["program_ids_match_source"],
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
                "raw_build_logs_uploaded": False,
                "only_sanitized_diagnostics_uploaded": True,
                "temporary_clones_and_build_outputs_removed": True,
            },
            "limitations": [
                "This is an owner-run compatibility experiment against one pinned ResQ revision, not independent reproduction.",
                "The ResQ source pins anchor-lang 1.0.0-rc.4 but anchor-client 1.0.0-rc.2; this mismatch is preserved and reported, not silently repaired.",
                "The root README, flake and AGENTS files still document Anchor 0.30.1 and/or Solana 2.1.0; this experiment uses the exact RC4/3.1.10 pair.",
                "A successful .so build does not establish runtime correctness, security, exploitability, deployment readiness or production impact.",
                "No ResQ maintainer confirmation, independent reproduction, upstream adoption, or Telegraph evaluation-material acceptance is claimed."
            ],
        }
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(report, stream, indent=2, sort_keys=True, allow_nan=False)
            stream.write("\n")
        return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--id-only-patch", type=Path, default=Path(ID_PATCH_PATH))
    parser.add_argument("--workspace-patch", type=Path, default=Path(WORKSPACE_PATCH_PATH))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        report = run_experiment(
            args.id_only_patch.resolve(strict=True),
            args.workspace_patch.resolve(strict=True),
            args.output.absolute(),
        )
    except (Phase5DNError, dk.BuildHarnessError, dl.Phase5DLError, dm.Phase5DMError, OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.exit(1, "PHASE5DN FAIL-CLOSED: " + str(exc)[:400] + "\n")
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
