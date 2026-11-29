#!/usr/bin/env python3
"""Compare Telegraph's node-derived Intent catalogue with the offline adapter-kit class maps.

A successful audit can intentionally report BLOCKED_CLASSIFICATION_DRIFT. The exit code
means the audit ran and its source pins were valid; it does not mean the kit is compatible.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any


def git_head(root: Path) -> str:
    result = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def git_blob_sha1(root: Path, relative: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(root), "rev-parse", f"HEAD:{relative}"],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def verify_checkout(root: Path, spec: dict[str, Any], label: str) -> dict[str, str]:
    actual_head = git_head(root)
    expected_head = spec["commit"]
    if actual_head != expected_head:
        raise ValueError(
            f"{label} checkout mismatch: {actual_head} != {expected_head}"
        )

    verified: dict[str, str] = {}
    for relative, expected_blob in spec["files"].items():
        actual_blob = git_blob_sha1(root, relative)
        if actual_blob != expected_blob:
            raise ValueError(
                f"{label} blob mismatch for {relative}: "
                f"{actual_blob} != {expected_blob}"
            )
        verified[relative] = actual_blob
    return verified


def parse_go_string_set(source: str, variable: str) -> set[str]:
    marker = f"var {variable} = map[string]struct{{}}{{"
    start = source.find(marker)
    if start < 0:
        raise ValueError(f"Go map declaration not found: {variable}")
    body_start = start + len(marker)
    body_end = source.find("\n}", body_start)
    if body_end < 0:
        raise ValueError(f"Go map has no closing brace: {variable}")
    body = source[body_start:body_end]
    entries = re.findall(
        r'^\s*"([A-Z][A-Z0-9_]*)"\s*:\s*\{\}',
        body,
        flags=re.MULTILINE,
    )
    if not entries:
        raise ValueError(f"Go map contains no parseable entries: {variable}")
    if len(entries) != len(set(entries)):
        raise ValueError(f"Go map contains duplicate entries: {variable}")
    return set(entries)


def audit_catalog(
    catalog_rows: list[dict[str, Any]],
    kit_adapter_families: set[str],
    kit_hybrid_families: set[str],
) -> dict[str, Any]:
    if not kit_hybrid_families.issubset(kit_adapter_families):
        raise ValueError("compiledHybrid must be a subset of judgmentOrHybrid")

    network_rows = [row for row in catalog_rows if row.get("on_network") is True]
    names = [row.get("name") for row in network_rows]
    if any(not isinstance(name, str) or not name for name in names):
        raise ValueError("Every on-network family must have a non-empty name")
    if len(names) != len(set(names)):
        raise ValueError("Duplicate on-network family names in catalogue")

    class_counts = Counter()
    findings: list[dict[str, Any]] = []
    adapter_class_matches = 0
    outside_adapter_scope: list[dict[str, str]] = []
    deterministic_outside_scope: list[dict[str, str]] = []
    child_class_mismatches = 0

    for row in sorted(network_rows, key=lambda item: item["name"]):
        family = row["name"]
        catalog_class = row.get("class")
        if catalog_class not in {"deterministic", "judgment", "hybrid"}:
            raise ValueError(
                f"Unsupported/missing class for on-network family {family}: "
                f"{catalog_class!r}"
            )
        class_counts[catalog_class] += 1

        for child in row.get("intents", []):
            child_name = child.get("name")
            child_class = child.get("class")
            if child_class != catalog_class:
                child_class_mismatches += 1
                findings.append(
                    {
                        "family": family,
                        "intent": child_name,
                        "kind": "CHILD_FAMILY_CLASS_MISMATCH",
                        "catalog_family_class": catalog_class,
                        "catalog_child_class": child_class,
                    }
                )

        in_adapter_map = family in kit_adapter_families
        in_hybrid_map = family in kit_hybrid_families
        kit_class = (
            "hybrid"
            if in_hybrid_map
            else "judgment"
            if in_adapter_map
            else "not-listed"
        )

        if not in_adapter_map:
            if catalog_class in {"judgment", "hybrid"}:
                # The kit comment defines judgmentOrHybrid as its adapter-carrying
                # family whitelist. Absence is not a class mismatch by itself.
                outside_adapter_scope.append(
                    {"family": family, "catalog_class": catalog_class}
                )
            else:
                deterministic_outside_scope.append(
                    {"family": family, "catalog_class": catalog_class}
                )
            continue

        if catalog_class == "deterministic":
            findings.append(
                {
                    "family": family,
                    "kind": "UNEXPECTED_ADAPTER_FOR_DETERMINISTIC",
                    "catalog_class": catalog_class,
                    "kit_class": kit_class,
                }
            )
        elif catalog_class != kit_class:
            findings.append(
                {
                    "family": family,
                    "kind": "CLASS_MISMATCH",
                    "catalog_class": catalog_class,
                    "kit_class": kit_class,
                }
            )
        else:
            adapter_class_matches += 1

    network_names = set(names)
    for family in sorted(kit_adapter_families - network_names):
        findings.append(
            {
                "family": family,
                "kind": "KIT_ONLY_FAMILY_NOT_ON_NETWORK_CATALOGUE",
                "catalog_class": "not-listed",
                "kit_class": (
                    "hybrid" if family in kit_hybrid_families else "judgment"
                ),
            }
        )

    findings.sort(key=lambda item: (item["family"], item["kind"], item.get("intent", "")))
    kind_counts = Counter(item["kind"] for item in findings)
    status = "BLOCKED_CLASSIFICATION_DRIFT" if findings else "MATCH"

    return {
        "schema_version": 1,
        "status": status,
        "summary": {
            "catalog_family_count": len(catalog_rows),
            "on_network_family_count": len(network_rows),
            "catalog_on_network_class_counts": dict(sorted(class_counts.items())),
            "kit_adapter_family_count": len(kit_adapter_families),
            "kit_compiled_judgment_family_count": (
                len(kit_adapter_families) - len(kit_hybrid_families)
            ),
            "kit_compiled_hybrid_family_count": len(kit_hybrid_families),
            "adapter_family_class_match_count": adapter_class_matches,
            "adapter_family_class_mismatch_count": kind_counts["CLASS_MISMATCH"],
            "judgment_hybrid_family_outside_adapter_scope_count": len(
                outside_adapter_scope
            ),
            "deterministic_family_outside_adapter_scope_count": len(
                deterministic_outside_scope
            ),
            "finding_count": len(findings),
            "finding_counts": dict(sorted(kind_counts.items())),
            "child_family_class_mismatch_count": child_class_mismatches,
        },
        "outside_adapter_scope": outside_adapter_scope,
        "deterministic_outside_scope": deterministic_outside_scope,
        "findings": findings,
    }


def render_summary(report: dict[str, Any], protocol: dict[str, Any]) -> str:
    summary = report["summary"]
    lines = [
        "# Phase5E node-catalog / offline-kit class audit",
        "",
        f"**Status: {report['status']}**",
        "",
        "A green workflow means the pinned-source audit completed. It does not mean "
        "the offline kit is compatible when the status is blocked.",
        "",
        f"- Bounties catalogue commit: `{protocol['bounties']['commit']}`",
        f"- Adapter kit commit: `{protocol['kit']['commit']}`",
        f"- On-network families: {summary['on_network_family_count']}",
        f"- Catalogue classes: {summary['catalog_on_network_class_counts']}",
        f"- Kit adapter whitelist: {summary['kit_adapter_family_count']} "
        f"({summary['kit_compiled_judgment_family_count']} judgment, "
        f"{summary['kit_compiled_hybrid_family_count']} hybrid)",
        f"- Adapter-family class matches: {summary['adapter_family_class_match_count']}",
        f"- Adapter-family class mismatches: {summary['adapter_family_class_mismatch_count']}",
        f"- Judgment/hybrid families outside the kit adapter whitelist: "
        f"{summary['judgment_hybrid_family_outside_adapter_scope_count']} "
        "(not counted as class mismatches)",
        f"- Deterministic families outside the adapter whitelist: "
        f"{summary['deterministic_family_outside_adapter_scope_count']}",
        f"- Findings: {summary['finding_counts']}",
        "",
        "The kit source describes `judgmentOrHybrid` as the set of families that "
        "carry an evaluation adapter. Families outside that whitelist are reported "
        "as out of adapter scope, not as missing or erroneous classifications.",
        "",
        "## Security-review family",
        "",
    ]
    selected = [
        item for item in report["findings"]
        if item["family"] in {"SECURITY_REVIEW", "VULNERABILITY_TRIAGE"}
    ]
    if selected:
        for item in selected:
            lines.append(
                f"- `{item['family']}`: catalogue "
                f"`{item.get('catalog_class', item.get('catalog_family_class'))}`, "
                f"offline kit `{item.get('kit_class', item.get('catalog_child_class'))}` "
                f"(`{item['kind']}`)."
            )
    else:
        lines.append("- No class drift found for the two target families.")
    lines.extend(
        [
            "",
            "No adapter package was built, uploaded, registered, or scored by this audit.",
            "Resolve the classification with Telegraph maintainers before using the "
            "offline package class for Phase5E.",
        ]
    )
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--bounties-root", type=Path, required=True)
    parser.add_argument("--kit-root", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--summary", type=Path)
    parser.add_argument(
        "--fail-on-drift",
        action="store_true",
        help="Return exit code 2 when a reproducible classification drift is found.",
    )
    args = parser.parse_args()

    protocol = json.loads(args.protocol.read_text(encoding="utf-8"))
    bounties_blobs = verify_checkout(
        args.bounties_root, protocol["bounties"], "bounties"
    )
    kit_blobs = verify_checkout(args.kit_root, protocol["kit"], "adapter kit")

    catalog = json.loads(
        (args.bounties_root / "catalog/intents.json").read_text(encoding="utf-8")
    )
    compiled_source = (
        args.kit_root / "pkg/scoring/catalog/compiled_class.go"
    ).read_text(encoding="utf-8")
    catalog_source = (
        args.kit_root / "pkg/scoring/catalog/catalog.go"
    ).read_text(encoding="utf-8")
    adapter_families = parse_go_string_set(
        catalog_source, "judgmentOrHybrid"
    )
    hybrid_families = parse_go_string_set(
        compiled_source, "compiledHybrid"
    )

    report = audit_catalog(catalog, adapter_families, hybrid_families)
    report["sources"] = {
        "bounties_commit": protocol["bounties"]["commit"],
        "bounties_blobs": bounties_blobs,
        "kit_commit": protocol["kit"]["commit"],
        "kit_blobs": kit_blobs,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    summary = render_summary(report, protocol)
    if args.summary:
        args.summary.parent.mkdir(parents=True, exist_ok=True)
        with args.summary.open("a", encoding="utf-8") as handle:
            handle.write(summary)
    print(json.dumps(report["summary"], sort_keys=True))
    print(f"status={report['status']}")
    if report["status"] != "MATCH" and args.fail_on_drift:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
