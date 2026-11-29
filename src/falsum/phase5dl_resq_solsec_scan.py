"""Validate pinned SolSec scans of the real ResQ production source trees.

The CLI reports are kept in the workflow temp directory and are never uploaded.
This module emits only an aggregate, source-bound compatibility artifact.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any

from .phase5ci_telegraph_response_contract import (
    project_onchain_response,
    validate_onchain_response,
    validate_response,
)
from .phase5cy_solsec_telegraph_adapter import convert_report


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _git(root: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=root,
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode != 0:
        raise ValueError(f"git verification failed: git {args[0]}")
    return result.stdout.strip()


def verify_source(root: Path, protocol: dict[str, Any]) -> list[dict[str, str]]:
    source = protocol["source"]
    commit = _git(root, "rev-parse", "HEAD")
    if commit != source["commit"]:
        raise ValueError("ResQ checkout does not match the frozen commit")

    license_path = root / "LICENSE"
    if _git(root, "hash-object", "LICENSE") != source["license_git_blob_sha1"]:
        raise ValueError("ResQ LICENSE blob does not match the frozen Apache-2.0 identity")

    expected = source["source_files"]
    expected_by_path = {item["path"]: item["git_blob_sha1"] for item in expected}
    if len(expected_by_path) != len(expected):
        raise ValueError("protocol contains duplicate source paths")

    actual_paths: set[str] = set()
    for program_root in source["scan_roots"]:
        directory = root / program_root
        if not directory.is_dir():
            raise ValueError(f"missing frozen program source directory: {program_root}")
        actual_paths.update(
            path.relative_to(root).as_posix()
            for path in directory.rglob("*.rs")
            if path.is_file()
        )

    if actual_paths != set(expected_by_path):
        missing = sorted(set(expected_by_path) - actual_paths)
        extra = sorted(actual_paths - set(expected_by_path))
        raise ValueError(f"production Rust source roster mismatch; missing={missing}, extra={extra}")

    verified: list[dict[str, str]] = []
    for relative, expected_sha in sorted(expected_by_path.items()):
        actual_sha = _git(root, "hash-object", relative)
        if actual_sha != expected_sha:
            raise ValueError(f"ResQ source blob mismatch: {relative}")
        verified.append({"path": relative, "git_blob_sha1": actual_sha})

    if len(verified) != source["production_rust_source_file_count"]:
        raise ValueError("production source file count does not match protocol")

    return verified


def _finding_record(item: dict[str, Any]) -> dict[str, Any]:
    message = item["description"]
    evidence = item.get("evidence") or ""
    recommendation = item.get("recommendation") or ""
    canonical = {
        "rule": item["rule"],
        "severity": item["severity"],
        "file": item["file"],
        "line": item.get("line"),
        "column": item.get("column"),
        "message_sha256": hashlib.sha256(message.encode("utf-8")).hexdigest(),
        "evidence_sha256": hashlib.sha256(evidence.encode("utf-8")).hexdigest(),
        "recommendation_sha256": hashlib.sha256(recommendation.encode("utf-8")).hexdigest(),
    }
    canonical["finding_sha256"] = hashlib.sha256(
        json.dumps(canonical, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return canonical


def build_aggregate(
    *,
    protocol: dict[str, Any],
    source_root: Path,
    report_dir: Path,
    exit_codes_path: Path,
) -> dict[str, Any]:
    verified_sources = verify_source(source_root, protocol)
    source_commit = protocol["source"]["commit"]
    scanner = protocol["scanner"]
    exit_codes = json.loads(exit_codes_path.read_text(encoding="utf-8"))
    if type(exit_codes) is not dict:
        raise ValueError("scan exit-code record must be an object")

    programs: dict[str, Any] = {}
    total_findings = 0
    total_severity: Counter[str] = Counter()
    total_rules: Counter[str] = Counter()

    for program in ("resq-airspace", "resq-delivery", "resq-gating"):
        if program not in exit_codes or type(exit_codes[program]) is not int:
            raise ValueError(f"missing integer scan exit code for {program}")
        exit_code = exit_codes[program]
        if exit_code not in (0, 1):
            raise ValueError(f"unexpected SolSec exit code for {program}: {exit_code}")

        report_path = report_dir / f"{program}-report.json"
        if not report_path.is_file() or report_path.stat().st_size == 0:
            raise ValueError(f"missing SolSec JSON report for {program}")

        raw = json.loads(report_path.read_text(encoding="utf-8"))
        metadata = raw.get("metadata")
        if type(metadata) is not dict or metadata.get("solsec_version") != scanner["version"]:
            raise ValueError(f"{program} report does not identify pinned SolSec {scanner['version']}")

        response = convert_report(raw, source_root, source_commit)
        if response.get("verdict") != "Needs changes":
            raise ValueError("unadjudicated SolSec output must never produce Secure or Insecure")

        issues = response["issues"]
        expected_prefix = f"{program}/src/"
        if any(not item["file"].startswith(expected_prefix) for item in issues):
            raise ValueError(f"{program} scan emitted a finding outside its frozen production source root")

        offchain = validate_response(response)
        onchain = validate_onchain_response(project_onchain_response(response))
        if not offchain["valid"] or not offchain["complete"]:
            raise ValueError(f"{program} off-chain Telegraph response validation failed")
        if not onchain["valid"] or not onchain["complete"]:
            raise ValueError(f"{program} on-chain Telegraph projection validation failed")

        severities = Counter(item["severity"] for item in issues)
        rules = Counter(item["rule"] for item in issues)
        finding_files = sorted({item["file"] for item in issues})
        finding_records = sorted(
            (_finding_record(item) for item in issues),
            key=lambda item: (
                item["file"],
                item["line"] if item["line"] is not None else 0,
                item["rule"],
                item["severity"],
                item["finding_sha256"],
            ),
        )
        total_findings += len(issues)
        total_severity.update(severities)
        total_rules.update(rules)

        serialized_response = json.dumps(
            response, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
        programs[program] = {
            "scan_root": f"{program}/src",
            "solsec_exit_code": exit_code,
            "report_sha256": _sha256(report_path),
            "response_sha256": hashlib.sha256(serialized_response).hexdigest(),
            "finding_count": len(issues),
            "unique_files_with_findings": len(finding_files),
            "finding_files": finding_files,
            "severity_counts": dict(sorted(severities.items())),
            "rule_counts": dict(sorted(rules.items())),
            "findings": finding_records,
            "verdict": response["verdict"],
            "offchain_contract_complete": offchain["complete"],
            "onchain_contract_complete": onchain["complete"],
        }

    if set(exit_codes) != {"resq-airspace", "resq-delivery", "resq-gating"}:
        raise ValueError("scan exit-code record has unexpected program keys")

    return {
        "status": "PHASE5DL_RESQ_SOLSEC_SOURCE_SCAN_COMPLETED",
        "protocol_version": protocol["version"],
        "source": {
            "repository": protocol["source"]["repository"],
            "commit": source_commit,
            "tree_sha": protocol["source"]["tree_sha"],
            "license": protocol["source"]["license"],
            "license_git_blob_sha1": protocol["source"]["license_git_blob_sha1"],
            "production_rust_source_file_count": len(verified_sources),
            "verified_source_blobs": verified_sources,
            "source_roster_sha256": hashlib.sha256(
                json.dumps(verified_sources, sort_keys=True, separators=(",", ":")).encode("utf-8")
            ).hexdigest(),
        },
        "scanner": {
            "repository": scanner["repository"],
            "commit": scanner["commit"],
            "version": scanner["version"],
            "license": scanner["license"],
            "license_git_blob_sha1": scanner["license_git_blob_sha1"],
            "cargo_toml_git_blob_sha1": scanner["cargo_toml_git_blob_sha1"],
        },
        "programs": programs,
        "total_findings": total_findings,
        "severity_counts": dict(sorted(total_severity.items())),
        "rule_counts": dict(sorted(total_rules.items())),
        "all_verdicts_fail_closed": all(item["verdict"] == "Needs changes" for item in programs.values()),
        "all_offchain_contracts_complete": all(item["offchain_contract_complete"] for item in programs.values()),
        "all_onchain_contracts_complete": all(item["onchain_contract_complete"] for item in programs.values()),
        "interpretation": (
            "Owner-run SolSec CLI integration against the exact production Rust source trees of three ResQ Solana programs. "
            "Every finding is an unverified static-analysis tool finding. The adapter validates source paths, line/column "
            "bounds, exact snippets, report accounting, and the published Telegraph response contract. This does not "
            "establish exploitability, runtime reachability, precision, recall, accuracy, false-acceptance, false-rejection, "
            "security certification, independent AppSec adjudication, maintainer acceptance, developer adoption, or "
            "Telegraph ranking use. Empty output is not proof of security; unadjudicated output always maps to Needs changes."
        ),
        "safety": {
            "raw_reports_uploaded": False,
            "raw_finding_messages_uploaded": False,
            "source_files_uploaded": False,
            "paid_calls": False,
            "wallet_or_signature_actions": False,
            "rpc_or_deployment": False,
            "external_repository_writes": False,
            "telegraph_submission": False,
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--report-dir", type=Path)
    parser.add_argument("--exit-codes", type=Path)
    parser.add_argument("--output", type=Path, required=False)
    parser.add_argument("--verify-only", action="store_true", help="Verify the pinned ResQ source roster before scanning")
    args = parser.parse_args(argv)

    try:
        protocol = json.loads(args.protocol.read_text(encoding="utf-8"))
        if args.verify_only:
            verified = verify_source(args.source_root, protocol)
            sys.stdout.write(json.dumps({
                "verified": True,
                "source_commit": protocol["source"]["commit"],
                "production_rust_source_file_count": len(verified),
                "source_roster_sha256": hashlib.sha256(
                    json.dumps(verified, sort_keys=True, separators=(",", ":")).encode("utf-8")
                ).hexdigest(),
            }) + "\\n")
            return 0
        if args.report_dir is None or args.exit_codes is None or args.output is None:
            raise ValueError("--report-dir, --exit-codes and --output are required for aggregation")
        aggregate = build_aggregate(
            protocol=protocol,
            source_root=args.source_root,
            report_dir=args.report_dir,
            exit_codes_path=args.exit_codes,
        )
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(
            json.dumps(aggregate, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError, KeyError) as exc:
        print(f"Phase5DL rejected the pinned source/report set: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
