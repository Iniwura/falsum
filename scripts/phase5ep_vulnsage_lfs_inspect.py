#!/usr/bin/env python3
"""Metadata-only inspection of the pinned VulnSage SQLite LFS object.

The script verifies the exact public LFS object, opens it read-only, checks
SQLite integrity, and emits aggregate schema/coverage metadata. It never reads
or exports code, prompt, answer, or reasoning text.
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

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PROTOCOL = ROOT / "data/phase5ep/vulnsage-lfs-inspection-v1.json"
STRATEGIES = ("BASELINE", "COT", "THINK", "THINK_VERIFY")


class InspectionError(RuntimeError):
    pass


def sha256_file(path: Path) -> tuple[str, int]:
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            size += len(chunk)
            digest.update(chunk)
    return digest.hexdigest(), size


def quote_identifier(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def table_columns(connection: sqlite3.Connection, table: str) -> list[dict[str, str]]:
    rows = connection.execute(
        f"PRAGMA table_info({quote_identifier(table)})"
    ).fetchall()
    return [{"name": str(row[1]), "type": str(row[2] or "")} for row in rows]


def scalar(connection: sqlite3.Connection, query: str) -> int:
    row = connection.execute(query).fetchone()
    if row is None:
        raise InspectionError("aggregate query returned no row")
    return int(row[0] or 0)


def grouped_counts(
    connection: sqlite3.Connection, table: str, column: str
) -> dict[str, int]:
    rows = connection.execute(
        f"SELECT CAST({quote_identifier(column)} AS TEXT), COUNT(*) "
        f"FROM {quote_identifier(table)} "
        f"WHERE {quote_identifier(column)} IS NOT NULL "
        f"GROUP BY {quote_identifier(column)} ORDER BY 1"
    ).fetchall()
    return {str(value): int(count) for value, count in rows}


def inspect_model_table(
    connection: sqlite3.Connection, table: str, base_table: str
) -> dict[str, Any]:
    columns = table_columns(connection, table)
    names = {column["name"] for column in columns}
    if "COMMIT_HASH" not in names:
        raise InspectionError(f"{table} has no COMMIT_HASH column")

    table_q = quote_identifier(table)
    base_q = quote_identifier(base_table)
    model_rows = scalar(connection, f"SELECT COUNT(*) FROM {table_q}")
    joined_rows = scalar(
        connection,
        f"SELECT COUNT(*) FROM {table_q} m "
        f"JOIN {base_q} v ON v.COMMIT_HASH = m.COMMIT_HASH",
    )
    orphan_rows = scalar(
        connection,
        f"SELECT COUNT(*) FROM {table_q} m "
        f"LEFT JOIN {base_q} v ON v.COMMIT_HASH = m.COMMIT_HASH "
        "WHERE v.COMMIT_HASH IS NULL",
    )

    strategies: dict[str, Any] = {}
    for strategy in STRATEGIES:
        vuln_col = f"{strategy}_VULN"
        patch_col = f"{strategy}_PATCH"
        if vuln_col not in names or patch_col not in names:
            strategies[strategy] = {"status_columns_present": False}
            continue

        vuln_q = quote_identifier(vuln_col)
        patch_q = quote_identifier(patch_col)
        paired = scalar(
            connection,
            f"SELECT COUNT(*) FROM {table_q} "
            f"WHERE {vuln_q} IS NOT NULL AND {patch_q} IS NOT NULL",
        )
        vuln_only = scalar(
            connection,
            f"SELECT COUNT(*) FROM {table_q} "
            f"WHERE {vuln_q} IS NOT NULL AND {patch_q} IS NULL",
        )
        patch_only = scalar(
            connection,
            f"SELECT COUNT(*) FROM {table_q} "
            f"WHERE {vuln_q} IS NULL AND {patch_q} IS NOT NULL",
        )
        both_missing = scalar(
            connection,
            f"SELECT COUNT(*) FROM {table_q} "
            f"WHERE {vuln_q} IS NULL AND {patch_q} IS NULL",
        )

        reasoning_vuln = f"{strategy}_REASONING_VULN"
        reasoning_patch = f"{strategy}_REASONING_PATCH"
        reasoning_pair_count = None
        if reasoning_vuln in names and reasoning_patch in names:
            rv_q = quote_identifier(reasoning_vuln)
            rp_q = quote_identifier(reasoning_patch)
            reasoning_pair_count = scalar(
                connection,
                f"SELECT COUNT(*) FROM {table_q} "
                f"WHERE {rv_q} IS NOT NULL AND {rp_q} IS NOT NULL",
            )

        strategies[strategy] = {
            "status_columns_present": True,
            "paired_status_rows": paired,
            "vulnerable_only_rows": vuln_only,
            "patched_only_rows": patch_only,
            "both_statuses_missing_rows": both_missing,
            "vulnerable_status_counts": grouped_counts(connection, table, vuln_col),
            "patched_status_counts": grouped_counts(connection, table, patch_col),
            "paired_reasoning_rows": reasoning_pair_count,
        }

    return {
        "table": table,
        "row_count": model_rows,
        "rows_joining_base_vulnerability_table": joined_rows,
        "orphan_commit_rows": orphan_rows,
        "columns": columns,
        "free_text_output_columns_present": sorted(
            name for name in names if "REASONING" in name.upper()
        ),
        "strategies": strategies,
    }


def inspect_database(database_path: Path, protocol: dict) -> dict[str, Any]:
    dataset = protocol["dataset"]
    actual_sha256, actual_size = sha256_file(database_path)
    if actual_sha256 != dataset["lfs_oid_sha256"]:
        raise InspectionError(
            f"LFS SHA-256 mismatch: expected {dataset['lfs_oid_sha256']}, got {actual_sha256}"
        )
    if actual_size != int(dataset["size_bytes"]):
        raise InspectionError(
            f"LFS size mismatch: expected {dataset['size_bytes']}, got {actual_size}"
        )

    uri = database_path.resolve().as_uri() + "?mode=ro&immutable=1"
    connection = sqlite3.connect(uri, uri=True)
    connection.row_factory = sqlite3.Row
    try:
        connection.execute("PRAGMA query_only = ON")
        check_rows = [str(row[0]) for row in connection.execute("PRAGMA quick_check")]
        if check_rows != ["ok"]:
            raise InspectionError(f"SQLite quick_check failed: {check_rows[:20]}")

        table_names = [
            str(row[0])
            for row in connection.execute(
                "SELECT name FROM sqlite_master "
                "WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
            )
        ]
        base_table = protocol["inspection_policy"]["base_table"]
        if base_table not in table_names:
            raise InspectionError(f"required base table is missing: {base_table}")

        base_columns = table_columns(connection, base_table)
        base_names = {column["name"] for column in base_columns}
        required = set(protocol["inspection_policy"]["required_base_columns"])
        missing = sorted(required - base_names)
        if missing:
            raise InspectionError(f"required base columns are missing: {missing}")

        base_q = quote_identifier(base_table)
        base_count = scalar(connection, f"SELECT COUNT(*) FROM {base_q}")
        unique_commits = scalar(
            connection,
            f"SELECT COUNT(DISTINCT COMMIT_HASH) FROM {base_q}",
        )
        paired_code_rows = scalar(
            connection,
            f"SELECT COUNT(*) FROM {base_q} "
            "WHERE vulnerable_code_block IS NOT NULL "
            "AND TRIM(vulnerable_code_block) <> '' "
            "AND patched_code_block IS NOT NULL "
            "AND TRIM(patched_code_block) <> ''",
        )
        project_counts = grouped_counts(connection, base_table, "PROJECT")
        cwe_counts = grouped_counts(connection, base_table, "VULNERABILITY_CWE")
        cve_column = next(
            (name for name in ("VULNERABILITY_CVE", "CVE", "CVE_ID") if name in base_names),
            None,
        )
        unique_cves = (
            scalar(
                connection,
                f"SELECT COUNT(DISTINCT {quote_identifier(cve_column)}) FROM {base_q}",
            )
            if cve_column
            else None
        )

        prefix = protocol["inspection_policy"]["model_table_prefix"]
        model_table_names = [
            name for name in table_names if name.startswith(prefix) and name != base_table
        ]
        models = [
            inspect_model_table(connection, table, base_table)
            for table in model_table_names
        ]

        total_paired_status_rows = sum(
            int(strategy.get("paired_status_rows", 0))
            for model in models
            for strategy in model["strategies"].values()
        )
        total_orphan_rows = sum(int(model["orphan_commit_rows"]) for model in models)

        return {
            "protocol_id": protocol["protocol_id"],
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "status": "verified_metadata_only_no_telegraph_accuracy_claim",
            "dataset": {
                "repository": dataset["repository"],
                "commit": dataset["commit"],
                "path": dataset["path"],
                "license": dataset["declared_license"],
                "attribution": dataset["attribution"],
                "lfs_oid_sha256": dataset["lfs_oid_sha256"],
                "actual_sha256": actual_sha256,
                "actual_size_bytes": actual_size,
            },
            "sqlite": {
                "quick_check": "ok",
                "table_count": len(table_names),
                "table_names": table_names,
                "base_table": {
                    "name": base_table,
                    "row_count": base_count,
                    "unique_commit_count": unique_commits,
                    "rows_with_both_code_variants": paired_code_rows,
                    "unique_cve_count": unique_cves,
                    "cve_column": cve_column,
                    "project_counts": project_counts,
                    "cwe_category_count": len(cwe_counts),
                    "cwe_counts": cwe_counts,
                    "columns": base_columns,
                },
                "model_table_count": len(models),
                "model_tables": models,
                "aggregate": {
                    "paired_model_status_rows_across_tables_and_strategies": total_paired_status_rows,
                    "orphan_model_rows": total_orphan_rows,
                },
            },
            "evaluation_boundary": protocol["evaluation_boundary"],
            "limitations": [
                "The database contains researcher-run model outputs, not external Telegraph miner responses.",
                "Vulnerable and patched code variants are different inputs; paired rows are not identical-input provider comparisons.",
                "The presence of source code, CVE/CWE metadata and model reasoning does not create human AppSec gold labels.",
                "No FALSUM candidate, verdict-only baseline or context-aware baseline was run.",
                "No accuracy, false-accept, false-reject, ranking, or Telegraph pool-impact metric is computed.",
                "No raw code, prompts, answers or reasoning text is included in this report.",
            ],
        }
    finally:
        connection.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument("--protocol", type=Path, default=DEFAULT_PROTOCOL)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    try:
        protocol = json.loads(args.protocol.read_text(encoding="utf-8"))
        report = inspect_database(args.database, protocol)
    except (OSError, json.JSONDecodeError, sqlite3.Error, InspectionError, KeyError, TypeError) as exc:
        print(f"PHASE5EP INSPECTION FAILED: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    base = report["sqlite"]["base_table"]
    aggregate = report["sqlite"]["aggregate"]
    print(
        "PHASE5EP VERIFIED: "
        f"{base['row_count']} vulnerability rows, "
        f"{report['sqlite']['model_table_count']} model tables, "
        f"{aggregate['paired_model_status_rows_across_tables_and_strategies']} paired "
        "vulnerable/patched status rows; metadata only, no Telegraph accuracy claim."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
