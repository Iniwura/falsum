#!/usr/bin/env python3
"""Audit the VulnSage new_vulnerabilities table against its frozen sources.

Only schema, aggregate counts and identifier intersections are emitted. Raw
CVE IDs, commit hashes, code, prompts, answers and reasoning are never output.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from phase5ep_vulnsage_lfs_inspect import quote_identifier, table_columns

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PROTOCOL = ROOT / "data/phase5ep/vulnsage-new-table-audit-v2.json"


class AuditError(RuntimeError):
    pass


def sha256_file(path: Path) -> tuple[str, int]:
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            size += len(chunk)
            digest.update(chunk)
    return digest.hexdigest(), size


def find_column(columns: list[dict[str, str]], candidates: list[str]) -> str | None:
    by_lower = {column["name"].lower(): column["name"] for column in columns}
    for candidate in candidates:
        found = by_lower.get(candidate.lower())
        if found:
            return found
    return None


def count(connection: sqlite3.Connection, query: str) -> int:
    row = connection.execute(query).fetchone()
    if row is None:
        raise AuditError("aggregate query returned no row")
    return int(row[0] or 0)


def distinct_values(
    connection: sqlite3.Connection, table: str, column: str
) -> set[str]:
    rows = connection.execute(
        f"SELECT DISTINCT CAST({quote_identifier(column)} AS TEXT) "
        f"FROM {quote_identifier(table)} "
        f"WHERE {quote_identifier(column)} IS NOT NULL"
    ).fetchall()
    return {str(row[0]) for row in rows}


def grouped_counts(
    connection: sqlite3.Connection, table: str, column: str
) -> dict[str, int]:
    rows = connection.execute(
        f"SELECT CAST({quote_identifier(column)} AS TEXT), COUNT(*) "
        f"FROM {quote_identifier(table)} "
        f"WHERE {quote_identifier(column)} IS NOT NULL "
        f"GROUP BY {quote_identifier(column)} ORDER BY 1"
    ).fetchall()
    return {str(value): int(total) for value, total in rows}


def inspect(database: Path, protocol: dict, source_protocol_path: Path) -> dict[str, Any]:
    dataset = protocol["dataset"]
    actual_hash, actual_size = sha256_file(database)
    if actual_hash != dataset["lfs_oid_sha256"] or actual_size != int(dataset["size_bytes"]):
        raise AuditError("pinned LFS object hash or size mismatch")

    source_bytes = source_protocol_path.read_bytes()
    expected_blob = protocol["frozen_source_cohort"]["protocol_git_blob_sha"]
    actual_blob = hashlib.sha1(
        b"blob " + str(len(source_bytes)).encode("ascii") + b"\0" + source_bytes
    ).hexdigest()
    if actual_blob != expected_blob:
        raise AuditError("frozen Phase5EO source protocol blob SHA-1 mismatch")
    source_protocol = json.loads(source_bytes)
    expected_records = source_protocol.get("records", [])
    if len(expected_records) != int(protocol["frozen_source_cohort"]["expected_record_count"]):
        raise AuditError("frozen Phase5EO source cohort count changed")

    expected_cves = {str(row["cve"]) for row in expected_records}
    expected_commits = {str(row["commit"]) for row in expected_records}
    expected_pairs = {(str(row["cve"]), str(row["commit"])) for row in expected_records}

    uri = database.resolve().as_uri() + "?mode=ro&immutable=1"
    connection = sqlite3.connect(uri, uri=True)
    try:
        connection.execute("PRAGMA query_only = ON")
        quick_check = [str(row[0]) for row in connection.execute("PRAGMA quick_check")]
        if quick_check != ["ok"]:
            raise AuditError(f"SQLite quick_check failed: {quick_check[:20]}")

        names = {
            str(row[0])
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }
        aux = protocol["tables"]["auxiliary"]
        base = protocol["tables"]["base"]
        prefix = protocol["tables"]["model_prefix"]
        if aux not in names or base not in names:
            raise AuditError("required auxiliary or base table is missing")

        aux_columns = table_columns(connection, aux)
        base_columns = table_columns(connection, base)
        candidates = protocol["field_candidates"]

        aux_commit = find_column(aux_columns, candidates["commit"])
        aux_cve = find_column(aux_columns, candidates["cve"])
        aux_cwe = find_column(aux_columns, candidates["cwe"])
        aux_project = find_column(aux_columns, candidates["project"])
        aux_vuln_code = find_column(aux_columns, candidates["vulnerable_code"])
        aux_patch_code = find_column(aux_columns, candidates["patched_code"])
        base_commit = find_column(base_columns, candidates["commit"])
        base_cve = find_column(base_columns, candidates["cve"])

        aux_q = quote_identifier(aux)
        base_q = quote_identifier(base)
        row_count = count(connection, f"SELECT COUNT(*) FROM {aux_q}")
        commit_values = distinct_values(connection, aux, aux_commit) if aux_commit else set()
        cve_values = distinct_values(connection, aux, aux_cve) if aux_cve else set()
        pair_values: set[tuple[str, str]] = set()
        if aux_commit and aux_cve:
            pair_rows = connection.execute(
                f"SELECT DISTINCT CAST({quote_identifier(aux_cve)} AS TEXT), "
                f"CAST({quote_identifier(aux_commit)} AS TEXT) "
                f"FROM {aux_q} WHERE {quote_identifier(aux_cve)} IS NOT NULL "
                f"AND {quote_identifier(aux_commit)} IS NOT NULL"
            ).fetchall()
            pair_values = {(str(cve), str(commit)) for cve, commit in pair_rows}

        base_commit_values = (
            distinct_values(connection, base, base_commit) if base_commit else set()
        )
        base_cve_values = distinct_values(connection, base, base_cve) if base_cve else set()
        commit_overlap = len(commit_values & base_commit_values) if aux_commit and base_commit else None
        cve_overlap = len(cve_values & base_cve_values) if aux_cve and base_cve else None

        model_tables = sorted(
            name for name in names if name.startswith(prefix) and name != base
        )
        model_coverage: dict[str, int] = {}
        for model in model_tables:
            model_columns = table_columns(connection, model)
            model_commit = find_column(model_columns, candidates["commit"])
            if not aux_commit or not model_commit:
                model_coverage[model] = -1
                continue
            model_values = distinct_values(connection, model, model_commit)
            model_coverage[model] = len(commit_values & model_values)

        expected_cve_matches = len(expected_cves & cve_values) if aux_cve else None
        expected_commit_matches = len(expected_commits & commit_values) if aux_commit else None
        expected_pair_matches = len(expected_pairs & pair_values) if aux_commit and aux_cve else None

        code_pair_rows = None
        if aux_vuln_code and aux_patch_code:
            code_pair_rows = count(
                connection,
                f"SELECT COUNT(*) FROM {aux_q} "
                f"WHERE {quote_identifier(aux_vuln_code)} IS NOT NULL "
                f"AND TRIM({quote_identifier(aux_vuln_code)}) <> '' "
                f"AND {quote_identifier(aux_patch_code)} IS NOT NULL "
                f"AND TRIM({quote_identifier(aux_patch_code)}) <> ''",
            )

        return {
            "protocol_id": protocol["protocol_id"],
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "status": "verified_auxiliary_table_metadata_only",
            "dataset": {
                "repository": dataset["repository"],
                "commit": dataset["commit"],
                "path": dataset["path"],
                "lfs_oid_sha256": actual_hash,
                "size_bytes": actual_size,
                "license": dataset["declared_license"],
            },
            "sqlite": {
                "quick_check": "ok",
                "auxiliary_table": {
                    "name": aux,
                    "row_count": row_count,
                    "columns": aux_columns,
                    "commit_column": aux_commit,
                    "cve_column": aux_cve,
                    "cwe_column": aux_cwe,
                    "project_column": aux_project,
                    "unique_commit_count": len(commit_values) if aux_commit else None,
                    "unique_cve_count": len(cve_values) if aux_cve else None,
                    "project_counts": grouped_counts(connection, aux, aux_project) if aux_project else None,
                    "cwe_counts": grouped_counts(connection, aux, aux_cwe) if aux_cwe else None,
                    "rows_with_both_code_variants": code_pair_rows,
                },
                "overlap_with_base_table": {
                    "commit_overlap_count": commit_overlap,
                    "cve_overlap_count": cve_overlap,
                    "identifiers_disjoint_from_base": (
                        commit_overlap == 0 and cve_overlap == 0
                        if commit_overlap is not None and cve_overlap is not None
                        else None
                    ),
                },
                "match_to_frozen_phase5eo_cohort": {
                    "expected_records": len(expected_records),
                    "cve_matches": expected_cve_matches,
                    "commit_matches": expected_commit_matches,
                    "exact_cve_commit_pair_matches": expected_pair_matches,
                },
                "model_output_coverage_by_table": model_coverage,
                "any_model_output_coverage": any(value > 0 for value in model_coverage.values()),
            },
            "evaluation_boundary": protocol["evaluation_boundary"],
            "limitations": [
                "Identifier disjointness from the base table is not a blind holdout and does not prove independent answer labels.",
                "Model-table coverage counts do not establish identical-input provider responses.",
                "No human answer/reference pairs, candidate comparisons, accuracy or false-accept/false-reject metrics are computed.",
                "No raw CVE IDs, commit hashes, code, prompts, answers or reasoning text are included.",
            ],
        }
    finally:
        connection.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument("--protocol", type=Path, default=DEFAULT_PROTOCOL)
    parser.add_argument("--source-protocol", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        protocol = json.loads(args.protocol.read_text(encoding="utf-8"))
        source_path = args.source_protocol or (ROOT / protocol["frozen_source_cohort"]["protocol_path"])
        result = inspect(args.database, protocol, source_path)
    except (OSError, json.JSONDecodeError, sqlite3.Error, AuditError, KeyError, TypeError) as exc:
        print(f"PHASE5EP V2 AUDIT FAILED: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    aux = result["sqlite"]["auxiliary_table"]
    overlap = result["sqlite"]["overlap_with_base_table"]
    cohort = result["sqlite"]["match_to_frozen_phase5eo_cohort"]
    coverage = result["sqlite"]["model_output_coverage_by_table"]
    print(
        "PHASE5EP V2 VERIFIED: "
        f"{aux['row_count']} auxiliary rows, "
        f"{cohort['exact_cve_commit_pair_matches']} of {cohort['expected_records']} frozen pairs matched, "
        f"base-disjoint={overlap['identifiers_disjoint_from_base']}, "
        f"model-output-coverage={sum(v for v in coverage.values() if v > 0)}; metadata only."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
