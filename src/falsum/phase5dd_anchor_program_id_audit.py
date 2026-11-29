"""Audit Anchor.toml program IDs against pinned Rust declare_id! values.

This is a read-only configuration consistency check. It does not assess
program logic, exploitability, deployment state, or overall application safety.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Any

from .phase5ci_telegraph_response_contract import (
    project_onchain_response,
    validate_onchain_response,
    validate_response,
)

BASE58_ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")
BLOB_RE = re.compile(r"^[0-9a-f]{40}$")
PROGRAM_SECTION_RE = re.compile(r"^\s*\[programs\.([A-Za-z0-9_-]+)\]\s*(?:#.*)?$")
PROGRAM_ENTRY_RE = re.compile(
    r'^\s*([A-Za-z0-9_-]+)\s*=\s*"([^"]+)"\s*(?:#.*)?$'
)
DECLARE_ID_RE = re.compile(r'declare_id!\s*\(\s*"([^"]+)"\s*\)')


def decoded_base58_length(value: str) -> int | None:
    """Return decoded byte length, or None when the string is not Base58."""
    if type(value) is not str or not value:
        return None
    number = 0
    for char in value:
        try:
            digit = BASE58_ALPHABET.index(char)
        except ValueError:
            return None
        number = number * 58 + digit
    leading_zero_bytes = len(value) - len(value.lstrip("1"))
    return (number.bit_length() + 7) // 8 + leading_zero_bytes


def _safe_file(root: Path, relative: str) -> Path:
    candidate = Path(relative)
    if candidate.is_absolute() or ".." in candidate.parts:
        raise ValueError(f"manifest path is not a safe relative path: {relative}")
    try:
        resolved = (root / candidate).resolve(strict=True)
        resolved.relative_to(root)
    except (OSError, RuntimeError, ValueError) as exc:
        raise ValueError(f"pinned file is missing or escapes workspace: {relative}") from exc
    if not resolved.is_file():
        raise ValueError(f"pinned path is not a file: {relative}")
    return resolved


def _git(root: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def _verify_blob(root: Path, relative: str, expected: str) -> str:
    if type(expected) is not str or not BLOB_RE.fullmatch(expected):
        raise ValueError(f"invalid frozen Git blob SHA-1 for {relative}")
    actual = _git(root, "rev-parse", f"HEAD:{relative}")
    if actual != expected:
        raise ValueError(f"pinned blob mismatch for {relative}: expected {expected}, got {actual}")
    return actual


def _parse_anchor_line_map(text: str) -> dict[tuple[str, str], tuple[int, str]]:
    section: str | None = None
    entries: dict[tuple[str, str], tuple[int, str]] = {}
    for line_number, line in enumerate(text.splitlines(), start=1):
        section_match = PROGRAM_SECTION_RE.match(line)
        if section_match:
            section = section_match.group(1)
            continue
        if line.lstrip().startswith("["):
            section = None
            continue
        if section is None:
            continue
        match = PROGRAM_ENTRY_RE.match(line)
        if match:
            key = (section, match.group(1))
            if key in entries:
                raise ValueError(f"duplicate Anchor.toml program entry at line {line_number}: {key}")
            entries[key] = (line_number, line.strip())
    return entries


def _rust_tokens(source_text: str) -> list[tuple[str, str, int]]:
    """Tokenize enough Rust syntax to ignore comments and string contents.

    This deliberately is not a Rust parser. It recognizes identifiers,
    punctuation, ordinary strings, raw strings, and nested comments so text
    inside comments/literals cannot masquerade as a declare_id! invocation.
    """
    tokens: list[tuple[str, str, int]] = []
    index = 0
    line = 1
    length = len(source_text)

    while index < length:
        char = source_text[index]
        if char.isspace():
            if char == "\n":
                line += 1
            index += 1
            continue

        if source_text.startswith("//", index):
            newline = source_text.find("\n", index + 2)
            index = length if newline < 0 else newline
            continue

        if source_text.startswith("/*", index):
            depth = 1
            cursor = index + 2
            while cursor < length and depth:
                if source_text.startswith("/*", cursor):
                    depth += 1
                    cursor += 2
                elif source_text.startswith("*/", cursor):
                    depth -= 1
                    cursor += 2
                else:
                    if source_text[cursor] == "\n":
                        line += 1
                    cursor += 1
            if depth:
                raise ValueError("unterminated Rust block comment")
            index = cursor
            continue

        # Rust raw strings: r"...", r#"..."#, br#"..."#, and cr#"..."#.
        raw_prefix = 0
        if source_text.startswith(("br", "cr"), index):
            raw_prefix = 2
        elif char == "r":
            raw_prefix = 1
        if raw_prefix:
            cursor = index + raw_prefix
            while cursor < length and source_text[cursor] == "#":
                cursor += 1
            if cursor < length and source_text[cursor] == '"':
                hashes = source_text[index + raw_prefix:cursor]
                terminator = '"' + hashes
                end = source_text.find(terminator, cursor + 1)
                if end < 0:
                    raise ValueError("unterminated Rust raw string literal")
                value = source_text[cursor + 1:end]
                tokens.append(("raw_string", value, line))
                line += value.count("\n")
                index = end + len(terminator)
                continue

        string_kind = "string"
        quote_index = index
        if char in "bc" and index + 1 < length and source_text[index + 1] == '"':
            string_kind = "byte_string" if char == "b" else "c_string"
            quote_index = index + 1
        elif char != '"':
            quote_index = -1

        if quote_index >= 0:
            start_line = line
            cursor = quote_index + 1
            content_start = cursor
            while cursor < length:
                current = source_text[cursor]
                if current == "\\":
                    if cursor + 1 >= length:
                        raise ValueError("unterminated Rust string escape")
                    if source_text[cursor + 1] == "\n":
                        line += 1
                    cursor += 2
                    continue
                if current == '"':
                    value = source_text[content_start:cursor]
                    tokens.append((string_kind, value, start_line))
                    index = cursor + 1
                    break
                if current == "\n":
                    raise ValueError("unescaped newline in Rust string literal")
                cursor += 1
            else:
                raise ValueError("unterminated Rust string literal")
            continue

        if char == "_" or ("a" <= char <= "z") or ("A" <= char <= "Z"):
            cursor = index + 1
            while cursor < length:
                current = source_text[cursor]
                if current == "_" or ("a" <= current <= "z") or ("A" <= current <= "Z") or ("0" <= current <= "9"):
                    cursor += 1
                else:
                    break
            tokens.append(("ident", source_text[index:cursor], line))
            index = cursor
            continue

        tokens.append(("punct", char, line))
        index += 1

    return tokens


def _declared_program_id(source_text: str, source_path: str) -> tuple[str, int, str]:
    tokens = _rust_tokens(source_text)
    matches: list[tuple[str, int]] = []
    for index, token in enumerate(tokens):
        if token[:2] != ("ident", "declare_id"):
            continue
        following = tokens[index + 1:index + 4]
        if not following or following[0][:2] != ("punct", "!"):
            continue
        if len(following) < 2 or following[1][:2] != ("punct", "("):
            raise ValueError(f"{source_path}: malformed declare_id! invocation")
        if len(following) < 3 or following[2][0] != "string":
            raise ValueError(
                f"{source_path}: declare_id! must use one plain string literal"
            )
        closing = tokens[index + 4:index + 5]
        if not closing or closing[0][:2] != ("punct", ")"):
            raise ValueError(
                f"{source_path}: declare_id! must contain exactly one string literal"
            )
        program_id, line_number = following[2][1], token[2]
        if not program_id or "\\" in program_id:
            raise ValueError(
                f"{source_path}: declare_id! string must be an unescaped Base58 literal"
            )
        matches.append((program_id, line_number))

    if len(matches) != 1:
        raise ValueError(
            f"{source_path}: expected exactly one declare_id! invocation, found {len(matches)}"
        )
    program_id, line_number = matches[0]
    source_line = source_text.splitlines()[line_number - 1].strip()
    return program_id, line_number, source_line


def audit_workspace_texts(
    anchor_text: str,
    source_texts: dict[str, str],
    workspace_spec: dict[str, Any],
) -> dict[str, Any]:
    """Compare each configured cluster entry with its explicitly pinned source."""
    parsed = tomllib.loads(anchor_text)
    program_tables = parsed.get("programs")
    if type(program_tables) is not dict:
        raise ValueError("Anchor.toml must contain [programs.<cluster>] tables")

    clusters = workspace_spec.get("clusters")
    programs = workspace_spec.get("programs")
    if type(clusters) is not list or not clusters or any(type(item) is not str for item in clusters):
        raise ValueError("manifest clusters must be a non-empty string array")
    if type(programs) is not list or not programs:
        raise ValueError("manifest programs must be a non-empty array")

    expected_clusters = set(clusters)
    if set(program_tables) != expected_clusters:
        raise ValueError(
            f"Anchor.toml cluster tables differ from frozen roster: "
            f"expected {sorted(expected_clusters)}, got {sorted(program_tables)}"
        )

    program_specs: dict[str, dict[str, str]] = {}
    for item in programs:
        if type(item) is not dict:
            raise ValueError("manifest program entries must be objects")
        name = item.get("anchor_name")
        source_path = item.get("source_path")
        if type(name) is not str or not name or type(source_path) is not str or not source_path:
            raise ValueError("each manifest program needs anchor_name and source_path")
        if name in program_specs:
            raise ValueError(f"duplicate program in frozen roster: {name}")
        program_specs[name] = {"source_path": source_path}

    expected_names = set(program_specs)
    line_map = _parse_anchor_line_map(anchor_text)
    mismatches: list[dict[str, Any]] = []
    matching_entries = 0
    mismatched_entries = 0

    for cluster in clusters:
        table = program_tables[cluster]
        if type(table) is not dict or set(table) != expected_names:
            actual_names = sorted(table) if type(table) is dict else []
            raise ValueError(
                f"[programs.{cluster}] entries differ from frozen roster: "
                f"expected {sorted(expected_names)}, got {actual_names}"
            )

    if set(source_texts) != expected_names:
        raise ValueError(
            f"source text keys differ from frozen program roster: "
            f"expected {sorted(expected_names)}, got {sorted(source_texts)}"
        )

    for program_name, program_spec in program_specs.items():
        source_path = program_spec["source_path"]
        declared_id, source_line, source_line_text = _declared_program_id(
            source_texts[program_name], source_path
        )
        declared_bytes = decoded_base58_length(declared_id)
        program_mismatch_entries: list[dict[str, Any]] = []

        for cluster in clusters:
            configured_id = program_tables[cluster][program_name]
            if type(configured_id) is not str or not configured_id:
                raise ValueError(f"[programs.{cluster}].{program_name} must be a non-empty string")
            line_info = line_map.get((cluster, program_name))
            if line_info is None:
                raise ValueError(f"cannot locate [programs.{cluster}].{program_name} in Anchor.toml")
            config_line, config_line_text = line_info
            configured_bytes = decoded_base58_length(configured_id)
            matches = (
                configured_id == declared_id
                and configured_bytes == 32
                and declared_bytes == 32
            )
            if matches:
                matching_entries += 1
            else:
                mismatched_entries += 1
                program_mismatch_entries.append(
                    {
                        "cluster": cluster,
                        "configured_id": configured_id,
                        "configured_decoded_bytes": configured_bytes,
                        "config_line": config_line,
                        "config_line_text": config_line_text,
                        "declared_id": declared_id,
                        "declared_decoded_bytes": declared_bytes,
                        "source_path": source_path,
                        "source_line": source_line,
                        "source_line_text": source_line_text,
                    }
                )

        if program_mismatch_entries:
            mismatches.append(
                {
                    "program": program_name,
                    "source_path": source_path,
                    "declared_id": declared_id,
                    "declared_decoded_bytes": declared_bytes,
                    "mismatched_clusters": [item["cluster"] for item in program_mismatch_entries],
                    "entries": program_mismatch_entries,
                }
            )

    entry_count = len(program_specs) * len(clusters)
    if matching_entries + mismatched_entries != entry_count:
        raise ValueError("internal accounting error in program/cluster comparison")

    return {
        "workspace": workspace_spec["name"],
        "repository": workspace_spec["repository"],
        "commit": workspace_spec["commit"],
        "license": workspace_spec["license"],
        "status": "MISMATCHES_FOUND" if mismatches else "CONSISTENT",
        "program_count": len(program_specs),
        "clusters": list(clusters),
        "program_cluster_entries": entry_count,
        "matching_entries": matching_entries,
        "mismatched_entries": mismatched_entries,
        "mismatched_programs": len(mismatches),
        "mismatches": mismatches,
    }


def telegraph_response_for_workspace(
    workspace_report: dict[str, Any],
    workspace_spec: dict[str, Any],
) -> dict[str, Any] | None:
    """Project static config mismatches as REVIEW findings, never a security verdict."""
    if not workspace_report["mismatches"]:
        return None

    issues: list[dict[str, Any]] = []
    for mismatch in workspace_report["mismatches"]:
        entries = mismatch["entries"]
        first = entries[0]
        related = [
            {
                "cluster": item["cluster"],
                "line": item["config_line"],
                "evidence": item["config_line_text"],
            }
            for item in entries
        ]
        clusters = ", ".join(mismatch["mismatched_clusters"])
        issues.append(
            {
                "rule": "anchor_program_id_mismatch",
                "severity": "medium",
                "file": workspace_spec["anchor_path"],
                "line": first["config_line"],
                "column": 1,
                "description": (
                    f"{mismatch['program']} has an Anchor.toml program ID that does not "
                    f"match the pinned Rust declare_id! value in cluster(s): {clusters}. "
                    "This is a static configuration inconsistency, not an adjudicated "
                    "security vulnerability or confirmed deployment failure."
                ),
                "evidence": first["config_line_text"],
                "related_evidence": related,
                "recommendation": (
                    "Ask the project maintainer to confirm the intended program address, "
                    "then align each affected Anchor.toml cluster entry with the source "
                    "declaration and rebuild/regenerate program artifacts before deployment. "
                    "Do not infer the intended address from string length alone."
                ),
                "verification": "pinned_static_configuration_mismatch",
                "source": {
                    "repository": workspace_spec["repository"],
                    "commit": workspace_spec["commit"],
                    "anchor_blob_sha1": workspace_spec["anchor_blob_sha1"],
                    "program": mismatch["program"],
                    "source_path": mismatch["source_path"],
                    "source_blob_sha1": next(
                        item["source_blob_sha1"]
                        for item in workspace_spec["programs"]
                        if item["anchor_name"] == mismatch["program"]
                    ),
                    "declared_id": mismatch["declared_id"],
                    "declared_decoded_bytes": mismatch["declared_decoded_bytes"],
                },
            }
        )

    response = {
        "verdict": "Needs changes",
        "vulnerability_count": len(issues),
        "issues": issues,
        "summary": (
            f"Static Anchor configuration audit found {len(issues)} program-level "
            "program-ID inconsistency finding(s) in a pinned source tree. The result "
            "covers Anchor.toml-to-declare_id! consistency only; it does not assess "
            "program logic, exploitability, runtime reachability, deployment state, "
            "or overall application security. Maintainer confirmation is required."
        ),
    }
    offchain = validate_response(response)
    if not offchain["valid"] or not offchain["complete"]:
        raise ValueError(f"generated response failed the live off-chain contract: {offchain}")
    onchain = validate_onchain_response(project_onchain_response(response))
    if not onchain["valid"] or not onchain["complete"]:
        raise ValueError(f"generated response failed the live on-chain contract: {onchain}")
    return response


def audit_workspace(root: Path, workspace_spec: dict[str, Any]) -> dict[str, Any]:
    root = Path(root).resolve(strict=True)
    expected_commit = workspace_spec.get("commit")
    if type(expected_commit) is not str or not COMMIT_RE.fullmatch(expected_commit):
        raise ValueError("workspace manifest has an invalid 40-character commit")
    actual_commit = _git(root, "rev-parse", "HEAD")
    if actual_commit != expected_commit:
        raise ValueError(
            f"{workspace_spec['name']} is not at the frozen commit: "
            f"expected {expected_commit}, got {actual_commit}"
        )

    license_path = workspace_spec["license_path"]
    _verify_blob(root, license_path, workspace_spec["license_blob_sha1"])
    license_text = _safe_file(root, license_path).read_text(encoding="utf-8")
    if "Apache License" not in license_text or "Version 2.0" not in license_text:
        raise ValueError(f"{workspace_spec['name']} license is not the frozen Apache-2.0 text")

    anchor_path = workspace_spec["anchor_path"]
    _verify_blob(root, anchor_path, workspace_spec["anchor_blob_sha1"])
    anchor_text = _safe_file(root, anchor_path).read_text(encoding="utf-8")

    source_texts: dict[str, str] = {}
    for program in workspace_spec["programs"]:
        path = program["source_path"]
        _verify_blob(root, path, program["source_blob_sha1"])
        source_texts[program["anchor_name"]] = _safe_file(root, path).read_text(encoding="utf-8")

    report = audit_workspace_texts(anchor_text, source_texts, workspace_spec)
    report["anchor_path"] = anchor_path
    report["anchor_blob_sha1"] = workspace_spec["anchor_blob_sha1"]
    report["license_blob_sha1"] = workspace_spec["license_blob_sha1"]
    report["source_blob_sha1s"] = {
        item["anchor_name"]: item["source_blob_sha1"] for item in workspace_spec["programs"]
    }
    report["telegraph_response"] = telegraph_response_for_workspace(report, workspace_spec)
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True, help="Frozen source and workspace manifest")
    parser.add_argument(
        "--root",
        action="append",
        required=True,
        metavar="NAME=PATH",
        help="Local checkout for one frozen workspace; repeat once per workspace",
    )
    parser.add_argument("--output", type=Path, required=True, help="Aggregate JSON output path")
    args = parser.parse_args(argv)

    try:
        manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
        if type(manifest) is not dict or manifest.get("schema_version") != 1:
            raise ValueError("unsupported Phase5DD manifest")
        workspace_specs = manifest.get("workspaces")
        if type(workspace_specs) is not list or not workspace_specs:
            raise ValueError("manifest workspaces must be a non-empty array")

        roots: dict[str, Path] = {}
        for value in args.root:
            if "=" not in value:
                raise ValueError("--root must use NAME=PATH")
            name, path = value.split("=", 1)
            if not name or not path or name in roots:
                raise ValueError(f"invalid or duplicate --root mapping: {value}")
            roots[name] = Path(path)

        expected_names = {item["name"] for item in workspace_specs}
        if set(roots) != expected_names:
            raise ValueError(
                f"--root names differ from manifest: expected {sorted(expected_names)}, "
                f"got {sorted(roots)}"
            )

        reports = [
            audit_workspace(roots[item["name"]], item)
            for item in workspace_specs
        ]
        totals = {
            "workspace_count": len(reports),
            "program_count": sum(item["program_count"] for item in reports),
            "program_cluster_entries": sum(item["program_cluster_entries"] for item in reports),
            "matching_entries": sum(item["matching_entries"] for item in reports),
            "mismatched_entries": sum(item["mismatched_entries"] for item in reports),
            "mismatched_programs": sum(item["mismatched_programs"] for item in reports),
        }
        expected = manifest.get("expected")
        if type(expected) is not dict:
            raise ValueError("manifest expected-result contract is required")
        for item in workspace_specs:
            if len(item.get("clusters", [])) != expected.get("cluster_count_per_workspace"):
                raise ValueError(
                    f"frozen cluster count changed for {item.get('name')}: "
                    f"expected {expected.get('cluster_count_per_workspace')}, "
                    f"got {len(item.get('clusters', []))}"
                )
        for key in ("workspace_count", "program_count", "program_cluster_entries"):
            if totals[key] != expected.get(key):
                raise ValueError(
                    f"frozen result mismatch for {key}: expected {expected.get(key)}, got {totals[key]}"
                )
        by_name = {item["workspace"]: item for item in reports}
        frozen_workspace_expectations = {
            "resq": (
                expected.get("expected_resq_mismatched_programs"),
                expected.get("expected_resq_mismatched_entries"),
            ),
            "roundfinancial": (
                expected.get("expected_roundfinancial_mismatched_programs"),
                expected.get("expected_roundfinancial_mismatched_entries"),
            ),
        }
        if set(by_name) != set(frozen_workspace_expectations):
            raise ValueError("workspace names differ from the frozen Phase5DD protocol")
        for name, (program_count, entry_count) in frozen_workspace_expectations.items():
            actual = by_name[name]
            if actual["mismatched_programs"] != program_count or actual["mismatched_entries"] != entry_count:
                raise ValueError(
                    f"frozen mismatch count changed for {name}: expected "
                    f"{program_count} program(s) / {entry_count} entry(ies), got "
                    f"{actual['mismatched_programs']} / {actual['mismatched_entries']}"
                )
        if totals["matching_entries"] + totals["mismatched_entries"] != totals["program_cluster_entries"]:
            raise ValueError("aggregate program/cluster accounting is inconsistent")
        result = {
            "phase": "5DD",
            "status": "EXPECTED_CONFIGURATION_MISMATCH_REPRODUCED",
            "intent": manifest["intent"],
            "official_reference": manifest["official_reference"],
            "aggregate": totals,
            "workspaces": reports,
            "limitations": [
                "This is a static Anchor.toml-to-declare_id! consistency audit only.",
                "It does not assess program logic, exploitability, runtime reachability, deployed program IDs, or production state.",
                "No third-party code or tests were executed.",
                "No Anchor build, deployment, RPC, wallet, signature, payment, or external repository write occurred.",
                "All execution is owner-run CI; no independent developer reproduction or adoption is claimed.",
            ],
        }
        serialized = json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(serialized, encoding="utf-8")
        sys.stdout.write(serialized)
    except (OSError, UnicodeError, json.JSONDecodeError, tomllib.TOMLDecodeError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"FALSUM Phase5DD audit rejected input: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
