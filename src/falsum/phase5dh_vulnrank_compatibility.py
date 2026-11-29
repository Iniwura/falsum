from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path
from types import SimpleNamespace
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PROTOCOL = ROOT / "data" / "phase5dh-vulnrank-cvss-provenance-protocol.json"


def _git_blob_sha1(path: Path) -> str:
    raw = path.read_bytes()
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()


def _extract_functions(source_path: Path, names: set[str], extra_globals: dict[str, Any] | None = None) -> dict[str, Any]:
    tree = ast.parse(source_path.read_text(encoding="utf-8"), filename=str(source_path))
    selected = [
        node for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name in names
    ]
    found = {node.name for node in selected}
    missing = names - found
    if missing:
        raise AssertionError(f"pinned source is missing expected functions: {sorted(missing)}")
    module = ast.Module(
        body=[ast.ImportFrom(module="__future__", names=[ast.alias(name="annotations")], level=0), *selected],
        type_ignores=[],
    )
    ast.fix_missing_locations(module)
    namespace: dict[str, Any] = {"Any": Any}
    if extra_globals:
        namespace.update(extra_globals)
    exec(compile(module, str(source_path), "exec"), namespace)
    return namespace


def _fixture(protocol: dict[str, Any]) -> dict[str, Any]:
    case = protocol["source_case"]
    metric = protocol["fixture"]["cvss_metric_v31"][0]
    return {
        "vulnerabilities": [
            {
                "cve": {
                    "id": case["cve_id"],
                    "vulnStatus": protocol["fixture"]["vuln_status"],
                    "published": "2026-11-05T16:17:47.110",
                    "lastModified": "2026-11-10T13:48:52.110",
                    "metrics": {
                        "cvssMetricV31": [
                            {
                                "type": metric["type"],
                                "source": metric["source"],
                                "cvssData": {
                                    "baseScore": metric["cvss_data"]["base_score"],
                                    "baseSeverity": metric["cvss_data"]["base_severity"],
                                    "vectorString": metric["cvss_data"]["vector_string"],
                                },
                            }
                        ]
                    },
                    "descriptions": [],
                    "references": [],
                    "weaknesses": [],
                }
            }
        ]
    }


def _adapter_response(adapter_functions: dict[str, Any], protocol: dict[str, Any], selected: dict[str, Any]) -> dict[str, Any]:
    cve_id = protocol["source_case"]["cve_id"]
    cvss_source = f"NVD ({'primary' if selected['authoritative'] else 'secondary/CNA'})"
    signals = {
        "cvss": {
            "score": selected["score"],
            "version": selected["version"],
            "severity": selected["severity"],
            "vector": selected["vector"],
            "source": cvss_source,
            "authoritative": selected["authoritative"],
            "status": "available",
        },
        "kev": {
            "listed": True,
            "date_added": "2026-11-09",
            "due_date": "2026-11-12",
            "known_ransomware_use": False,
        },
        "epss": {"probability": None, "percentile": None},
        "asset_context": {
            "supplied": False,
            "criticality": None,
            "exposure": None,
            "environment": None,
        },
    }
    priority = SimpleNamespace(
        rank=1,
        cve_id=cve_id,
        asset_id=None,
        priority="high",
        risk_score=50.0,
        signals=signals,
        confidence_label="medium",
        evidence_coverage=0.5,
        why_ranked_here="Source-bound compatibility reproduction.",
        recommended_action="Review the source provenance.",
        uncertainty=["NVD primary CVSS v3.1 was not provided."],
        evidence=[],
    )
    response = SimpleNamespace(
        priorities=[priority],
        limitations=[],
        generated_at="2026-11-29T00:00:00Z",
        engine_version="pinned-source-reproduction",
        score_version="pinned-source-reproduction",
        source_status={},
        errors=[],
    )
    return adapter_functions["to_telegraph_answer"](response)


def reproduce(repository: Path, protocol_path: Path = DEFAULT_PROTOCOL) -> dict[str, Any]:
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    provider = protocol["external_provider"]
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=repository, check=True, capture_output=True, text=True
    ).stdout.strip()
    if commit != provider["commit"]:
        raise AssertionError(f"VulnRank checkout mismatch: expected {provider['commit']}, got {commit}")

    expected_blobs = {
        "README.md": provider["readme_blob_sha1"],
        provider["manifest_path"]: provider["manifest_blob_sha1"],
        **provider["source_files"],
    }
    for relative, expected in expected_blobs.items():
        actual = _git_blob_sha1(repository / relative)
        if actual != expected:
            raise AssertionError(f"VulnRank source drift for {relative}: expected {expected}, got {actual}")

    nvd_functions = _extract_functions(
        repository / "app" / "sources" / "nvd.py",
        {"severity_from_score", "parse_nvd", "select_cvss"},
    )
    parsed = nvd_functions["parse_nvd"](_fixture(protocol), protocol["source_case"]["cve_id"])
    if parsed is None:
        raise AssertionError("pinned parse_nvd did not parse the reconstructed source-bound case")
    selected = nvd_functions["select_cvss"](parsed)
    if selected is None:
        raise AssertionError("pinned select_cvss returned no metric for the source-bound case")

    triage_source = (repository / "app" / "triage.py").read_text(encoding="utf-8")
    required_triage_fragments = (
        'cvss_val, cvss_ver, cvss_vec = sel["score"], sel["version"], sel["vector"]',
        '"score": cvss_val',
        '"authoritative": authoritative',
    )
    if any(fragment not in triage_source for fragment in required_triage_fragments):
        raise AssertionError("pinned triage path no longer forwards the selected provisional score")

    adapter_functions = _extract_functions(
        repository / "app" / "protocol" / "adapter.py",
        {"_asset_phrase", "_compact", "to_telegraph_answer"},
        extra_globals={
            "_CONF": {"high": 0.9, "medium": 0.65, "low": 0.35},
            "explain": SimpleNamespace(summary_text=lambda *args, **kwargs: "Source-bound compatibility reproduction."),
        },
    )
    answer = _adapter_response(adapter_functions, protocol, selected)

    manifest = (repository / provider["manifest_path"]).read_text(encoding="utf-8")
    mapping_marker = "intent_mapping:\n  VULNERABILITY_TRIAGE_GENERAL:"
    if mapping_marker not in manifest:
        raise AssertionError("pinned manifest no longer contains the expected intent mapping")
    mapping_tail = manifest.split(mapping_marker, 1)[1]
    next_intent = re.search(r"\n  [A-Z][A-Z0-9_]+:\n", mapping_tail)
    triage_mapping = mapping_tail[: next_intent.start()] if next_intent else mapping_tail
    if "cvss_base_score" not in triage_mapping or "cvss_is_nvd_primary" in triage_mapping:
        raise AssertionError("pinned manifest mapping changed: expected only cvss_base_score for this intent")

    expected = protocol["expected_reproduction"]
    observed = {
        "selected_score": selected["score"],
        "selected_version": selected["version"],
        "selected_source": selected["source"],
        "selected_type": next(item["type"] for item in parsed["cvss"] if item["score"] == selected["score"]),
        "selected_authoritative": selected["authoritative"],
        "telegraph_cvss_base_score": answer["cvss_base_score"],
        "telegraph_cvss_is_nvd_primary": answer["cvss_is_nvd_primary"],
    }
    for key, value in expected.items():
        if key == "decision":
            continue
        if observed.get(key) != value:
            raise AssertionError(f"reproduction mismatch for {key}: expected {value!r}, got {observed.get(key)!r}")

    return {
        "protocol": protocol["protocol"],
        "status": "REPRODUCED",
        "decision": expected["decision"],
        "provider_repository": provider["repository"],
        "provider_commit": commit,
        "verified_source_blob_count": len(expected_blobs),
        "intent": provider["intent"],
        "cve_id": protocol["source_case"]["cve_id"],
        "selected_metric": {
            "score": selected["score"],
            "version": selected["version"],
            "source": selected["source"],
            "type": observed["selected_type"],
            "authoritative": selected["authoritative"],
        },
        "telegraph_projection": {
            "cvss_base_score": answer["cvss_base_score"],
            "cvss_is_nvd_primary": answer["cvss_is_nvd_primary"],
            "mapped_field": "cvss_base_score",
        },
        "interpretation": "The pinned implementation projects a non-authoritative secondary/CNA score into cvss_base_score while exposing cvss_is_nvd_primary=false as an additional field. This is a declared-field provenance ambiguity, not a measured accuracy result.",
        "provider_registration_or_live_response_verified": False,
        "provider_endpoint_called": False,
        "telegraph_ask_called": False,
        "paid_call_made": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Reproduce the pinned VulnRank CVSS provenance path without endpoint calls.")
    parser.add_argument("--protocol", type=Path, default=DEFAULT_PROTOCOL)
    parser.add_argument("--repository", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    repository = args.repository or (Path(os.environ["VULNRANK_REPO"]) if os.environ.get("VULNRANK_REPO") else None)
    if repository is None:
        parser.error("set VULNRANK_REPO or pass --repository")
    report = reproduce(repository, args.protocol)
    rendered = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
