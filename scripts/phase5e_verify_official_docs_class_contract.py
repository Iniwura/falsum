#!/usr/bin/env python3
"""Verify the official SECURITY_REVIEW family class contract against pinned sources.

A successful audit may intentionally report BLOCKED_OFFICIAL_CLASS_MISMATCH.
The exit code means the exact source pins and live read were checked; it does
not mean the offline kit is compatible or that a package is registrable.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path
from typing import Any


def git_head(root: Path) -> str:
    result = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "HEAD"],
        check=True, capture_output=True, text=True,
    )
    return result.stdout.strip()


def git_blob_sha1(root: Path, relative: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(root), "rev-parse", f"HEAD:{relative}"],
        check=True, capture_output=True, text=True,
    )
    return result.stdout.strip()


def verify_checkout(root: Path, spec: dict[str, Any], label: str) -> dict[str, str]:
    actual_head = git_head(root)
    if actual_head != spec["commit"]:
        raise ValueError(f"{label} checkout mismatch: {actual_head} != {spec['commit']}")
    verified: dict[str, str] = {}
    for relative, expected in spec["files"].items():
        actual = git_blob_sha1(root, relative)
        if actual != expected:
            raise ValueError(f"{label} blob mismatch for {relative}: {actual} != {expected}")
        verified[relative] = actual
    return verified


def parse_go_string_set(source: str, variable: str) -> set[str]:
    marker = f"var {variable} = map[string]struct{{}}{{"
    start = source.find(marker)
    if start < 0:
        raise ValueError(f"Go map declaration not found: {variable}")
    body_start = start + len(marker)
    closing = re.search(r"(?m)^[ \t]*}[ \t]*$", source[body_start:])
    if closing is None:
        raise ValueError(f"Go map has no closing brace: {variable}")
    body = source[body_start:body_start + closing.start()]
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


def _normalise_markdown(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("`", "").replace("**", "")).strip()


def parse_prefix_class(intents_markdown: str, family: str) -> tuple[str, dict[str, set[str]]]:
    marker = "### Prefixes seeded at genesis"
    if marker not in intents_markdown:
        raise ValueError("Official Intents docs do not contain the seeded-prefix section")
    section = intents_markdown.split(marker, 1)[1].split("###", 1)[0]
    rows: dict[str, set[str]] = {}
    for line in section.splitlines():
        match = re.match(
            r"^\|\s*(Deterministic|Hybrid|Judgment)\s*\(\d+\)\s*\|\s*(.*?)\s*\|$",
            line,
        )
        if match:
            kind, body = match.groups()
            rows[kind.lower()] = set(re.findall(r"`([A-Z][A-Z0-9_]*)`", body))
    matches = [kind for kind, names in rows.items() if family in names]
    if len(matches) != 1:
        raise ValueError(f"{family} must occur in exactly one official prefix-kind row; found {matches}")
    return matches[0], rows


def verify_family_inheritance(adapter_markdown: str) -> dict[str, bool]:
    text = _normalise_markdown(adapter_markdown)
    required = {
        "child_inherits_parent_class": "Every intent has the same class as its parent family" in text,
        "node_detail_class_is_adapter_class": (
            "class shown by GET /engine/v1/intents/<intent> is the class your adapter is tested by"
            in text
        ),
        "register_on_parent_family": "Register on the family, not on a child." in text,
    }
    missing = [name for name, present in required.items() if not present]
    if missing:
        raise ValueError(f"Official adapter guide contract statements missing: {missing}")
    return required


def parse_catalog_class(catalog: list[dict[str, Any]], family: str, child_name: str) -> tuple[str, str]:
    families = [row for row in catalog if row.get("name") == family and row.get("on_network") is True]
    if len(families) != 1:
        raise ValueError(f"Expected one on-network catalogue family {family}; found {len(families)}")
    row = families[0]
    children = [child for child in row.get("intents", []) if child.get("name") == child_name]
    if len(children) != 1:
        raise ValueError(f"Expected one child intent {child_name}; found {len(children)}")
    return str(row.get("class")), str(children[0].get("class"))


def classify_kit(family: str, adapter_families: set[str], hybrid_families: set[str]) -> str:
    if not hybrid_families.issubset(adapter_families):
        raise ValueError("compiledHybrid must be a subset of judgmentOrHybrid")
    if family not in adapter_families:
        return "not-listed"
    return "hybrid" if family in hybrid_families else "judgment"


def live_node_class(node_response: dict[str, Any], child_name: str) -> tuple[str, bool]:
    returned_name = node_response.get("intent_name")
    if returned_name is not None and returned_name != child_name:
        raise ValueError(f"Live node returned {returned_name!r}, expected {child_name!r}")
    onchain = node_response.get("onchain")
    if not isinstance(onchain, dict) or onchain.get("ready") is not True:
        raise ValueError("Live node response is incomplete or not on-chain ready")
    klass = node_response.get("class")
    if klass not in {"judgment", "hybrid", "deterministic"}:
        raise ValueError(f"Live node returned an unsupported class: {klass!r}")
    return klass, True


def run_audit(
    protocol: dict[str, Any],
    docs_root: Path,
    catalog_root: Path,
    kit_root: Path,
    node_response_path: Path,
) -> dict[str, Any]:
    docs_blobs = verify_checkout(docs_root, protocol["official_docs"], "official docs")
    catalog_blobs = verify_checkout(catalog_root, protocol["node_catalog"], "node-derived catalogue")
    kit_blobs = verify_checkout(kit_root, protocol["offline_kit"], "offline adapter kit")

    family = protocol["target"]["family"]
    child_name = protocol["target"]["child_intent"]

    intents_md = (docs_root / "using/intents.md").read_text(encoding="utf-8")
    adapter_md = (docs_root / "scoring/build-a-scoring-module.md").read_text(encoding="utf-8")
    docs_class, prefix_rows = parse_prefix_class(intents_md, family)
    inheritance = verify_family_inheritance(adapter_md)

    catalog = json.loads((catalog_root / "catalog/intents.json").read_text(encoding="utf-8"))
    catalog_family_class, catalog_child_class = parse_catalog_class(catalog, family, child_name)

    compiled_source = (kit_root / "pkg/scoring/catalog/compiled_class.go").read_text(encoding="utf-8")
    catalog_source = (kit_root / "pkg/scoring/catalog/catalog.go").read_text(encoding="utf-8")
    resolver_source = (kit_root / "pkg/adapterbuild/class.go").read_text(encoding="utf-8")
    adapter_families = parse_go_string_set(catalog_source, "judgmentOrHybrid")
    hybrid_families = parse_go_string_set(compiled_source, "compiledHybrid")
    kit_family_class = classify_kit(family, adapter_families, hybrid_families)
    child_resolves_via_parent = (
        'strings.TrimSuffix(intent, "_GENERAL")' in resolver_source
        and "catalog.CompiledClassOf" in resolver_source
    )
    if not child_resolves_via_parent:
        raise ValueError("Pinned offline resolver no longer strips _GENERAL to resolve the parent family")
    kit_child_class = kit_family_class

    node_raw = node_response_path.read_bytes()
    node_json = json.loads(node_raw.decode("utf-8"))
    node_class, onchain_ready = live_node_class(node_json, child_name)

    classes = {
        "official_docs_family": docs_class,
        "node_catalog_family": catalog_family_class,
        "node_catalog_child": catalog_child_class,
        "live_node_child": node_class,
        "offline_kit_family": kit_family_class,
        "offline_kit_child": kit_child_class,
    }
    if docs_class != catalog_family_class:
        status = "OFFICIAL_DOCS_CATALOG_DISAGREEMENT"
    elif catalog_family_class != catalog_child_class:
        status = "NODE_CATALOG_FAMILY_CHILD_DISAGREEMENT"
    elif node_class != catalog_child_class:
        status = "LIVE_NODE_CATALOG_DISAGREEMENT"
    elif kit_family_class == "not-listed":
        status = "OFFLINE_KIT_DOES_NOT_SUPPORT_FAMILY"
    elif kit_family_class != node_class:
        status = "BLOCKED_OFFICIAL_CLASS_MISMATCH"
    else:
        status = "MATCH"

    return {
        "schema_version": 1,
        "status": status,
        "target": {"family": family, "child_intent": child_name},
        "classes": classes,
        "official_contract": {
            "prefix_rows": {key: sorted(value) for key, value in prefix_rows.items()},
            "child_inherits_parent_class": inheritance["child_inherits_parent_class"],
            "node_detail_class_is_adapter_class": inheritance["node_detail_class_is_adapter_class"],
            "register_on_parent_family": inheritance["register_on_parent_family"],
            "register_prefix": family,
        },
        "offline_resolution": {
            "family_in_adapter_whitelist": family in adapter_families,
            "family_in_compiled_hybrid": family in hybrid_families,
            "child_resolves_via_parent_suffix_strip": child_resolves_via_parent,
        },
        "live_node": {
            "intent_name": child_name,
            "class": node_class,
            "onchain_ready": onchain_ready,
            "response_sha256": hashlib.sha256(node_raw).hexdigest(),
            "response_bytes": len(node_raw),
            "method": "owner-run public GET only",
        },
        "sources": {
            "official_docs_commit": protocol["official_docs"]["commit"],
            "official_docs_blobs": docs_blobs,
            "node_catalog_commit": protocol["node_catalog"]["commit"],
            "node_catalog_blobs": catalog_blobs,
            "offline_kit_commit": protocol["offline_kit"]["commit"],
            "offline_kit_blobs": kit_blobs,
        },
        "decision": protocol["target"]["expected_decision"],
        "limits": protocol["claim_limits"],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--docs-root", type=Path, required=True)
    parser.add_argument("--catalog-root", type=Path, required=True)
    parser.add_argument("--kit-root", type=Path, required=True)
    parser.add_argument("--node-response", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--summary", type=Path)
    args = parser.parse_args()

    protocol = json.loads(args.protocol.read_text(encoding="utf-8"))
    report = run_audit(
        protocol, args.docs_root, args.catalog_root, args.kit_root, args.node_response
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    summary = (
        "# Phase5E official docs / node / offline-kit class contract\n\n"
        f"**Status: {report['status']}**\n\n"
        f"- Family: `{report['target']['family']}`\n"
        f"- Child: `{report['target']['child_intent']}`\n"
        f"- Official docs: `{report['classes']['official_docs_family']}`\n"
        f"- Node-derived catalogue: `{report['classes']['node_catalog_family']}`\n"
        f"- Live node: `{report['classes']['live_node_child']}`\n"
        f"- Offline kit: `{report['classes']['offline_kit_family']}`\n"
        f"- Live node response SHA-256: `{report['live_node']['response_sha256']}`\n\n"
        "A green workflow means the pinned sources and read-only node response were checked. "
        "It does not mean a mismatched package is registrable.\n"
    )
    if args.summary:
        args.summary.parent.mkdir(parents=True, exist_ok=True)
        with args.summary.open("a", encoding="utf-8") as handle:
            handle.write(summary)
    print(json.dumps({"status": report["status"], "classes": report["classes"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
