"""Convert a pinned SolSec JSON report into a fail-closed Telegraph response.

The adapter validates SolSec's published report structure and source anchors.
It does not independently adjudicate whether a reported pattern is exploitable.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

from .phase5ci_telegraph_response_contract import (
    project_onchain_response,
    validate_onchain_response,
    validate_response,
)

SOURCE_COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")
SEVERITIES = ("critical", "high", "medium", "low")


def _mapping(value: object, label: str) -> dict[str, Any]:
    if type(value) is not dict:
        raise ValueError(f"{label} must be an object")
    return value


def _string(value: object, label: str, *, allow_empty: bool = False) -> str:
    if type(value) is not str or (not allow_empty and not value.strip()):
        raise ValueError(f"{label} must be a non-empty string")
    return value


def _integer(value: object, label: str, *, minimum: int = 0) -> int:
    if type(value) is not int or value < minimum:
        raise ValueError(f"{label} must be an integer >= {minimum}")
    return value


def _source_file(raw_path: object, root: Path) -> tuple[str, Path, list[str]]:
    raw = _string(raw_path, "analysis_results[].file_path")
    candidate = Path(raw)
    if not candidate.is_absolute():
        candidate = root / candidate
    try:
        resolved = candidate.resolve(strict=True)
        relative = resolved.relative_to(root)
    except (OSError, RuntimeError, ValueError) as exc:
        raise ValueError("finding path is missing, escapes the pinned source root, or cannot be resolved") from exc
    if not resolved.is_file() or resolved.suffix != ".rs":
        raise ValueError("finding path must resolve to an existing Rust source file")
    try:
        lines = resolved.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError) as exc:
        raise ValueError("finding source file is not readable UTF-8") from exc
    return relative.as_posix(), resolved, lines


def _validate_finding(
    raw: object, root: Path, expected_file: Path | None = None
) -> tuple[dict[str, Any], str]:
    finding = _mapping(raw, "analysis_results[]")
    rule = _string(finding.get("rule_name"), "analysis_results[].rule_name")
    severity = _string(finding.get("severity"), "analysis_results[].severity")
    if severity not in SEVERITIES:
        raise ValueError(f"unsupported SolSec severity: {severity}")
    message = _string(finding.get("message"), "analysis_results[].message")
    relative_path, resolved_path, source_lines = _source_file(finding.get("file_path"), root)
    if expected_file is not None and resolved_path != expected_file:
        raise ValueError("finding path does not match the expected scan target")

    line_number = finding.get("line_number")
    if line_number is not None:
        line_number = _integer(line_number, "analysis_results[].line_number", minimum=1)
        if line_number > len(source_lines):
            raise ValueError("finding line_number is outside the pinned source file")

    column = finding.get("column")
    if column is not None:
        column = _integer(column, "analysis_results[].column", minimum=1)
        if line_number is None:
            raise ValueError("analysis_results[].column requires a line_number")
        if column > len(source_lines[line_number - 1]) + 1:
            raise ValueError("analysis_results[].column is outside the pinned source line")

    code_snippet = finding.get("code_snippet")
    if code_snippet is not None:
        if type(code_snippet) is not str or not code_snippet.strip():
            raise ValueError("analysis_results[].code_snippet must be a non-empty string or null")
        if line_number is None:
            raise ValueError("analysis_results[].code_snippet requires a line_number for source anchoring")
        if code_snippet.strip() != source_lines[line_number - 1].strip():
            raise ValueError("analysis_results[].code_snippet does not match the pinned source line")
    suggestion = finding.get("suggestion")
    if suggestion is not None and type(suggestion) is not str:
        raise ValueError("analysis_results[].suggestion must be a string or null")

    normalized = {
        "rule": rule,
        "severity": severity,
        "file": relative_path,
        "line": line_number,
        "column": column,
        "description": message,
        "evidence": code_snippet,
        "recommendation": suggestion,
        "verification": "unverified_tool_finding",
    }
    return normalized, _string(finding.get("file_path"), "analysis_results[].file_path")


def _validate_report_accounting(
    report: dict[str, Any],
    raw_paths: list[str],
    findings: list[dict[str, Any]],
) -> tuple[str, str]:
    metadata = _mapping(report.get("metadata"), "metadata")
    version = _string(metadata.get("solsec_version"), "metadata.solsec_version")
    _string(metadata.get("generated_at"), "metadata.generated_at")
    _string(metadata.get("scan_target"), "metadata.scan_target", allow_empty=True)
    _integer(metadata.get("total_files_scanned"), "metadata.total_files_scanned")
    _integer(metadata.get("scan_duration_ms"), "metadata.scan_duration_ms")

    summary = _mapping(report.get("summary"), "summary")
    counts = Counter(item["severity"] for item in findings)
    rules = Counter(item["rule"] for item in findings)
    unique_raw_paths = sorted(set(raw_paths))
    expected = {
        "total_issues": len(findings),
        "critical_issues": counts["critical"],
        "high_issues": counts["high"],
        "medium_issues": counts["medium"],
        "low_issues": counts["low"],
    }
    for name, value in expected.items():
        if _integer(summary.get(name), f"summary.{name}") != value:
            raise ValueError(f"SolSec summary mismatch for {name}")
    issues_by_rule = _mapping(summary.get("issues_by_rule"), "summary.issues_by_rule")
    normalized_rules = {str(key): value for key, value in issues_by_rule.items()}
    if normalized_rules != dict(rules):
        raise ValueError("SolSec summary mismatch for issues_by_rule")

    files_with_issues = summary.get("files_with_issues")
    if type(files_with_issues) is not list or any(type(item) is not str for item in files_with_issues):
        raise ValueError("summary.files_with_issues must be an array of strings")
    if len(files_with_issues) != len(set(files_with_issues)) or set(files_with_issues) != set(unique_raw_paths):
        raise ValueError("SolSec summary mismatch for files_with_issues")
    if metadata["total_files_scanned"] != len(unique_raw_paths):
        raise ValueError("SolSec total_files_scanned is inconsistent with its issue file list")

    recommendations = report.get("recommendations")
    if type(recommendations) is not list or any(type(item) is not str for item in recommendations):
        raise ValueError("recommendations must be an array of strings")
    return version, str(metadata.get("scan_target", ""))


def convert_report(
    report: object,
    source_root: Path,
    source_commit: str,
    expected_file: Path | None = None,
) -> dict[str, Any]:
    """Validate a real SolSec report and produce a complete Telegraph response.

    No finding is independently confirmed here. An empty static-analysis result
    deliberately maps to "Needs changes", never "Secure".
    """
    if type(source_commit) is not str or not SOURCE_COMMIT_RE.fullmatch(source_commit):
        raise ValueError("source_commit must be a 40-character lowercase Git SHA")
    root = Path(source_root).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("source_root must be an existing directory")

    expected = None
    if expected_file is not None:
        try:
            expected = Path(expected_file).resolve(strict=True)
            expected.relative_to(root)
        except (OSError, RuntimeError, ValueError) as exc:
            raise ValueError("expected_file must resolve to an existing file inside source_root") from exc
        if not expected.is_file() or expected.suffix != ".rs":
            raise ValueError("expected_file must be an existing Rust source file")

    payload = _mapping(report, "SolSec report")
    raw_results = payload.get("analysis_results")
    if type(raw_results) is not list:
        raise ValueError("analysis_results must be an array")

    normalized: list[dict[str, Any]] = []
    raw_paths: list[str] = []
    for item in raw_results:
        finding, raw_path = _validate_finding(item, root, expected)
        normalized.append(finding)
        raw_paths.append(raw_path)

    version, _ = _validate_report_accounting(payload, raw_paths, normalized)
    severity_counts = Counter(item["severity"] for item in normalized)
    # SolSec findings are not independently adjudicated. A tool-reported
    # critical/high severity is not sufficient to emit the final Insecure
    # verdict, and an empty finite scan is not sufficient to emit Secure.
    verdict = "Needs changes"

    for item in normalized:
        item["source"] = {
            "tool": "solsec",
            "version": version,
            "commit": source_commit,
        }

    summary = (
        f"SolSec {version} at {source_commit} emitted {len(normalized)} static-analysis "
        f"finding(s) across {len(set(raw_paths))} file(s): "
        f"critical={severity_counts['critical']}, high={severity_counts['high']}, "
        f"medium={severity_counts['medium']}, low={severity_counts['low']}. "
        "Findings are tool-reported and have not been independently adjudicated. "
        "This finite pattern-based scan does not establish exploitability or runtime reachability. "
        "Without independent adjudication, this adapter never emits Secure or Insecure."
    )
    if not normalized:
        summary += " No findings were emitted; absence of findings is not proof of security. Manual review remains required."

    response = {
        "verdict": verdict,
        "vulnerability_count": len(normalized),
        "issues": normalized,
        "summary": summary,
    }

    offchain = validate_response(response)
    if not offchain["valid"] or not offchain["complete"]:
        raise ValueError(f"generated off-chain response failed the live contract: {offchain}")
    onchain = validate_onchain_response(project_onchain_response(response))
    if not onchain["valid"] or not onchain["complete"]:
        raise ValueError(f"generated on-chain projection failed the live contract: {onchain}")
    return response


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, required=True, help="SolSec JSON report")
    parser.add_argument("--source-root", type=Path, required=True, help="Pinned source directory containing reported Rust files")
    parser.add_argument("--source-commit", required=True, help="Exact 40-character source repository commit")
    parser.add_argument("--expected-file", type=Path, default=None, help="Optional exact file scanned; every finding must resolve to this file")
    parser.add_argument("--output", type=Path, default=None, help="Output path; stdout when omitted")
    args = parser.parse_args(argv)

    try:
        report = json.loads(args.report.read_text(encoding="utf-8"))
        response = convert_report(
            report, args.source_root, args.source_commit, expected_file=args.expected_file
        )
        serialized = json.dumps(response, ensure_ascii=False, indent=2) + "\n"
        if args.output is None:
            sys.stdout.write(serialized)
        else:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(serialized, encoding="utf-8")
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
        print(f"FALSUM SolSec adapter rejected input: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
