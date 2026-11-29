#!/usr/bin/env python3
"""Run the frozen, build-only ResQ Anchor before/after compatibility experiment.

Only aggregate metadata is written. Build logs, generated keypairs, target trees,
and temporary clones are kept inside a TemporaryDirectory and removed on exit.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any

SOURCE_URL = "https://github.com/resq-software/programs.git"
SOURCE_COMMIT = "76ac2d3765b7d5defa403c1b141e898782b4c923"
EXPECTED_BLOBS = {
    "Anchor.toml": "cb1fabc6461f2d2e440569cfeb16f92a657a9bb8",
    "Cargo.toml": "3bf709a937ed11bce023282cb7a2b86dde826374",
    "Cargo.lock": "73f06efd4b385fb1629ccf06d2e1f540d42c47d7",
    "flake.nix": "b3dd6e4fda99c48c330e4a4ed64d698623a0ae28",
    "README.md": "05251a1a0a2984ab91242b13869a0971f06496f5",
    "AGENTS.md": "f0eb2fe9cf53ddc65e8f0af9cb16b88a135a36eb",
    "resq-airspace/src/lib.rs": "c12f50a6e601adee057383a9a7f4d4852ddbf9a5",
    "resq-delivery/src/lib.rs": "317aef920f0a53f307c8407273cf5ff580c6e0b9",
    "resq-gating/src/lib.rs": "6e8e763840803aa73e8da0e3927e41cebf7b73d3",
}
PATCH_SHA256 = "4b1f254cc33d7168dc4dfb21ab604e3585d4b9fd3c617b498fdde2fc3f31a2b8"
PATCH_PATH = "patches/phase5dc-resq-airspace-program-id.patch"
BUILD_TIMEOUT_SECONDS = 3600

ID_ERROR_RE = re.compile(
    r"(failed to parse (?:the )?(?:program )?(?:id|pubkey)|"
    r"invalid (?:base58|public key|pubkey)|"
    r"base58.{0,40}(?:invalid|decode|length)|"
    r"(?:program )?id.{0,40}(?:malformed|invalid|33 bytes)|"
    r"pubkey.{0,40}(?:wrong size|invalid|decode)|"
    r"wrong size.{0,40}pubkey)",
    re.IGNORECASE | re.DOTALL,
)
TOOLCHAIN_RE = re.compile(
    r"(requires rustc|rustc.{0,60}(?:unsupported|not supported|incompatible)|"
    r"unsupported rustc|toolchain.{0,40}mismatch|"
    r"no such command.{0,80}build-sbf|"
    r"platform tools.{0,80}incompatible|"
    r"anchor.{0,40}version.{0,40}(?:incompatible|unsupported|not supported)|"
    r"solana.{0,40}version.{0,40}(?:incompatible|unsupported|not supported))",
    re.IGNORECASE | re.DOTALL,
)
DEPENDENCY_RE = re.compile(
    r"(error\[e\d+\]|could not compile|failed to run custom build command|"
    r"linking with .{0,80}failed|failed to download|"
    r"could not find .{0,80}library|cannot find .{0,80}library|"
    r"failed to build)",
    re.IGNORECASE | re.DOTALL,
)
ERROR_LINE_RE = re.compile(
    r"(error(?:\[[A-Z]\d+\])?:|failed to|could not|cannot find|"
    r"no such command|invalid|unsupported)",
    re.IGNORECASE,
)


class BuildHarnessError(RuntimeError):
    pass


def _run(
    args: list[str],
    *,
    cwd: Path | None = None,
    env: dict[str, str] | None = None,
    timeout: int = 120,
) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            args,
            cwd=cwd,
            env=env,
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        raise BuildHarnessError(f"command timed out: {args[0]}") from exc
    except OSError as exc:
        raise BuildHarnessError(f"command unavailable: {args[0]}") from exc


def _checked(args: list[str], *, cwd: Path | None = None, timeout: int = 120) -> str:
    result = _run(args, cwd=cwd, timeout=timeout)
    if result.returncode != 0:
        raise BuildHarnessError(f"pinned-source verification command failed: {args[0]}")
    return result.stdout.strip()


def _require_pinned_rust_profile(rustc: str, active: str) -> None:
    if not rustc.startswith("rustc 1.79.0 "):
        raise BuildHarnessError("host Rust compiler is not the separately frozen stable 1.79.0 release")
    if not active.startswith("1.79.0-"):
        raise BuildHarnessError("active Rust toolchain is not the separately frozen 1.79.0 release")


def verify_toolchain() -> dict[str, str]:
    versions = {
        "rustc": _checked(["rustc", "--version"]),
        "cargo": _checked(["cargo", "--version"]),
        "rustup_active_toolchain": _checked(["rustup", "show", "active-toolchain"]),
        "anchor": _checked(["anchor", "--version"]),
        "solana": _checked(["solana", "--version"]),
    }
    _require_pinned_rust_profile(
        versions["rustc"],
        versions["rustup_active_toolchain"],
    )
    if not versions["anchor"].startswith("anchor-cli 0.30.1"):
        raise BuildHarnessError("Anchor CLI is not exactly 0.30.1")
    if not versions["solana"].startswith("solana-cli 2.1.0"):
        raise BuildHarnessError("Solana CLI is not exactly 2.1.0")
    cli_source_commit = os.environ.get("FALSUM_ANCHOR_CLI_SOURCE_COMMIT", "")
    cli_time_version = os.environ.get("FALSUM_ANCHOR_CLI_TIME_VERSION", "")
    cli_lock_sha = os.environ.get("FALSUM_ANCHOR_CLI_LOCK_SHA256", "")
    if cli_source_commit != "e6d7dafe12da661a36ad1b4f3b5970e8986e5321":
        raise BuildHarnessError("Anchor CLI source commit is not the frozen v0.30.1 tag")
    if cli_time_version != "0.3.36":
        raise BuildHarnessError("Anchor CLI installer time dependency is not exactly 0.3.36")
    if not re.fullmatch(r"[0-9a-f]{64}", cli_lock_sha):
        raise BuildHarnessError("temporary Anchor CLI Cargo.lock SHA-256 is missing or invalid")
    versions["anchor_cli_source_commit"] = cli_source_commit
    versions["anchor_cli_time_dependency"] = cli_time_version
    versions["anchor_cli_cargo_lock_sha256"] = cli_lock_sha
    build_sbf = _run(["cargo", "build-sbf", "--help"], timeout=60)
    if build_sbf.returncode != 0:
        raise BuildHarnessError("cargo build-sbf is unavailable in the pinned Solana toolchain")
    versions["cargo_build_sbf_available"] = "true"
    versions["cargo_build_sbf_version"] = _checked(["cargo", "build-sbf", "--version"], timeout=60)
    versions["host_rust_profile"] = "stable-1.79.0-pinned"
    return versions


def _verify_source(repo: Path) -> None:
    head = _checked(["git", "rev-parse", "HEAD"], cwd=repo)
    if head != SOURCE_COMMIT:
        raise BuildHarnessError("ResQ checkout does not match the frozen commit")
    for path, expected in EXPECTED_BLOBS.items():
        actual = _checked(["git", "rev-parse", f"HEAD:{path}"], cwd=repo)
        if actual != expected:
            raise BuildHarnessError(f"frozen ResQ blob mismatch: {path}")


def _clone_source(parent: Path, name: str) -> Path:
    repo = parent / name
    repo.mkdir()
    _checked(["git", "init", "--quiet"], cwd=repo)
    _checked(["git", "remote", "add", "origin", SOURCE_URL], cwd=repo)
    _checked(
        ["git", "fetch", "--quiet", "--depth", "1", "--no-tags", "origin", SOURCE_COMMIT],
        cwd=repo,
        timeout=300,
    )
    _checked(["git", "checkout", "--quiet", "--detach", "FETCH_HEAD"], cwd=repo)
    _verify_source(repo)
    return repo


def _normalise_error_line(line: str, work_root: Path) -> str:
    value = line.strip()
    value = value.replace(str(work_root), "<WORK_ROOT>")
    value = re.sub(r"/(?:home|tmp|root|runner)/[^ :]+", "<PATH>", value)
    value = re.sub(r"\b0x[0-9a-f]+\b", "<HEX>", value, flags=re.IGNORECASE)
    value = re.sub(r"(?i)\b(?:authorization|token|password|secret|api[_ -]?key)\b\s*[:=]\s*\S+", "<REDACTED>", value)
    value = re.sub(r"https?://\S+", "<URL>", value)
    value = re.sub(r"\s+", " ", value)
    return value[:240]


def _first_error_line(log: str, work_root: Path) -> str | None:
    for line in log.splitlines():
        if ERROR_LINE_RE.search(line):
            return _normalise_error_line(line, work_root)
    return None


def _error_category(log: str, exit_code: int | None, timed_out: bool) -> tuple[str, bool]:
    if timed_out:
        return "TIMEOUT", False
    malformed_id = bool(ID_ERROR_RE.search(log))
    if malformed_id:
        return "MALFORMED_PROGRAM_ID", True
    if TOOLCHAIN_RE.search(log):
        return "TOOLCHAIN_MISMATCH", False
    if DEPENDENCY_RE.search(log):
        return "DEPENDENCY_OR_COMPILER", False
    if exit_code == 0:
        return "NONE", False
    return "OTHER", False


def _observe_build(repo: Path, work_root: Path, env: dict[str, str]) -> dict[str, Any]:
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
    category, malformed_id = _error_category(log, exit_code, timed_out)
    if exit_code == 0 and not binaries:
        category = "BUILD_OUTPUT_MISSING"
    first_line = _first_error_line(log, work_root)
    signature = hashlib.sha256(first_line.encode("utf-8")).hexdigest() if first_line else None
    return {
        # Preserve the actual subprocess exit code. Artifact validation is a
        # separate condition and must never be encoded as a synthetic exit 1.
        "exit_code": exit_code,
        "build_succeeded": exit_code == 0 and bool(binaries) and not timed_out,
        "first_error_category": category,
        "first_error_signature_sha256": signature,
        "first_error_excerpt": first_line[:240] if first_line else None,
        "malformed_program_id_error": malformed_id,
        "target_deploy_directory_exists": target_deploy.is_dir(),
        "program_binary_count": len(binaries),
        "timed_out": timed_out,
    }


def classify(before: dict[str, Any], after: dict[str, Any]) -> str:
    before_code = before["exit_code"]
    after_code = after["exit_code"]
    before_success = before["build_succeeded"]
    after_success = after["build_succeeded"]
    before_id = before["malformed_program_id_error"]
    after_id = after["malformed_program_id_error"]
    before_category = before["first_error_category"]
    after_category = after["first_error_category"]
    same_error = (
        before_category == after_category
        and before["first_error_signature_sha256"] is not None
        and before["first_error_signature_sha256"] == after["first_error_signature_sha256"]
    )

    if before_success and not after_success:
        return "PATCH_REGRESSION"
    if before_id and before_code not in (None, 0) and after_success:
        return "ID_BLOCKER_RESOLVED"
    if (
        before_id
        and before_code not in (None, 0)
        and not after_id
        and not after_success
        and after_code not in (None, 0)
        and after_category in {"TOOLCHAIN_MISMATCH", "DEPENDENCY_OR_COMPILER"}
    ):
        return "ID_PARSE_CORRECTED_BUT_BUILD_BLOCKED"
    if before_success and after_success:
        return "STATIC_ONLY_NO_BUILD_EFFECT"
    if (
        before_code not in (None, 0)
        and after_code not in (None, 0)
        and before_category == after_category == "TOOLCHAIN_MISMATCH"
        and same_error
    ):
        return "TOOLCHAIN_MISMATCH"
    if (
        before_code not in (None, 0)
        and after_code not in (None, 0)
        and before_category == after_category == "DEPENDENCY_OR_COMPILER"
        and same_error
    ):
        return "UNRELATED_BUILD_BLOCKER"
    return "INCONCLUSIVE"


def _apply_patch(repo: Path, patch: Path) -> None:
    _checked(["git", "apply", "--check", str(patch)], cwd=repo)
    _checked(["git", "apply", str(patch)], cwd=repo)
    _checked(["git", "diff", "--check"], cwd=repo)
    changed = _checked(["git", "diff", "--name-only"], cwd=repo).splitlines()
    if changed != ["Anchor.toml"]:
        raise BuildHarnessError("frozen patch changed paths outside Anchor.toml")
    numstat = _checked(["git", "diff", "--numstat"], cwd=repo)
    if numstat != "2\t2\tAnchor.toml":
        raise BuildHarnessError("frozen patch did not make exactly two line replacements")


def run_experiment(patch: Path, output: Path) -> dict[str, Any]:
    patch_bytes = patch.read_bytes()
    patch_sha = hashlib.sha256(patch_bytes).hexdigest()
    if patch_sha != PATCH_SHA256:
        raise BuildHarnessError("frozen ResQ patch SHA-256 mismatch")

    toolchain = verify_toolchain()
    if output.exists() or output.is_symlink():
        raise BuildHarnessError("output must be a fresh, non-symlink JSON path")

    with tempfile.TemporaryDirectory(prefix="phase5dk-resq-build-") as temporary:
        work_root = Path(temporary)
        config = work_root / "empty-solana-config.yml"
        config.write_text("", encoding="utf-8")
        env = os.environ.copy()
        env["ANCHOR_WALLET"] = str(work_root / "no-anchor-wallet.json")
        env["SOLANA_CONFIG_FILE"] = str(config)

        before_repo = _clone_source(work_root, "before")
        before = _observe_build(before_repo, work_root, env)

        after_repo = _clone_source(work_root, "after")
        _apply_patch(after_repo, patch)
        after = _observe_build(after_repo, work_root, env)

        classification = classify(before, after)
        report = {
            "status": "PHASE5DK_RESQ_ANCHOR_BUILD_COMPLETED",
            "source": {
                "repository": "resq-software/programs",
                "commit": SOURCE_COMMIT,
                "verified_blob_count": len(EXPECTED_BLOBS),
                "verified_blobs": EXPECTED_BLOBS,
            },
            "patch": {
                "path": PATCH_PATH,
                "sha256": patch_sha,
                "changed_paths": ["Anchor.toml"],
                "insertions": 2,
                "deletions": 2,
            },
            "toolchain": toolchain,
            "anchor_cli_provisioning": {
                "source_tag": "v0.30.1",
                "source_commit": toolchain["anchor_cli_source_commit"],
                "cargo_install_locked": True,
                "time_dependency_version": toolchain["anchor_cli_time_dependency"],
                "temporary_cargo_lock_sha256": toolchain["anchor_cli_cargo_lock_sha256"],
                "reason": "The original moving-stable profile (rustc 1.100.1) failed while compiling solana-client 1.18.17 with E0277 after the never-type fallback change. This separate profile pins host Rust 1.79.0; the disposable exact Anchor v0.30.1 checkout still changes only its installer Cargo.lock time dependency to 0.3.36 and installs with --locked. The ResQ source, patch, Anchor CLI tag, Solana CLI and anchor build command remain unchanged.",
            },
            "command": "anchor build",
            "before": before,
            "after": after,
            "before_exit_code": before["exit_code"],
            "after_exit_code": after["exit_code"],
            "before_build_succeeded": before["build_succeeded"],
            "after_build_succeeded": after["build_succeeded"],
            "before_first_error_category": before["first_error_category"],
            "after_first_error_category": after["first_error_category"],
            "reporting_amendment": "data/phase5dk-resq-anchor-build-reporting-amendment.json",
            "before_malformed_program_id_error": before["malformed_program_id_error"],
            "after_malformed_program_id_error": after["malformed_program_id_error"],
            "malformed_id_error_cleared": (
                before["malformed_program_id_error"]
                and not after["malformed_program_id_error"]
                and not after["timed_out"]
                and after["exit_code"] is not None
            ),
            "classification": classification,
            "interpretation": {
                "build_succeeded_before": before["build_succeeded"],
                "build_succeeded_after": after["build_succeeded"],
                "id_parse_error_cleared": (
                    before["malformed_program_id_error"]
                    and not after["malformed_program_id_error"]
                    and not after["timed_out"]
                    and after["exit_code"] is not None
                ),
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
                "This is one owner-run build replay on one pinned ResQ revision, not an independent reproduction.",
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
    parser.add_argument("--patch", type=Path, default=Path(PATCH_PATH))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        report = run_experiment(args.patch.resolve(strict=True), args.output.absolute())
    except (BuildHarnessError, OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.exit(1, "PHASE5DK FAIL-CLOSED: " + str(exc)[:400] + "\n")
    print(json.dumps({
        "status": report["status"],
        "classification": report["classification"],
        "before_exit_code": report["before_exit_code"],
        "after_exit_code": report["after_exit_code"],
        "before_build_succeeded": report["before_build_succeeded"],
        "after_build_succeeded": report["after_build_succeeded"],
        "before_first_error_category": report["before_first_error_category"],
        "after_first_error_category": report["after_first_error_category"],
        "malformed_id_error_cleared": report["malformed_id_error_cleared"],
        "temporary_clones_and_build_outputs_removed": True,
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
