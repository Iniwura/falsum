"""Read-only, program-aware evidence vector for the pinned ResQ Solana workspace.

This joins real Cargo.lock dependency closures to RustSec, CVE Program, CISA KEV
and FIRST EPSS records. It deliberately emits no scalar risk score and never
infers asset criticality, call-site reachability or deployed-program exposure.
"""
from __future__ import annotations

import argparse
from collections import deque
import hashlib
import json
from pathlib import Path
import re
import tomllib
from typing import Any
from urllib.parse import urlencode

from .phase5do_vulntriage_source_ingest import (
    MAX_CISA_BYTES,
    MAX_CVE_BYTES,
    MAX_EPSS_BYTES,
    _fetch_bytes,
    _git_blob_sha1,
    _json_object,
    _parse_epss,
    _verify_cvss_record,
)

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PROTOCOL = ROOT / "data/phase5dp-resq-solana-triage-evidence-protocol.json"
PROTOCOL_BLOB = "31bb117e7b44133b979865eb131d267b88355dbf"
FRONTMATTER = re.compile(r"(?s)\A```toml\s*\n(.*?)\n```\s*(?:\n|\Z)")
SEMVER = re.compile(r"\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?\Z")


class TriageEvidenceError(RuntimeError):
    """Raised when a pinned application or evidence source cannot be verified."""


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise TriageEvidenceError(message)


def _load_protocol(path: Path = DEFAULT_PROTOCOL) -> dict[str, Any]:
    raw = path.read_bytes()
    _require(_git_blob_sha1(raw) == PROTOCOL_BLOB, "Phase5DP frozen protocol blob changed")
    protocol = _json_object(raw, str(path))
    _require(protocol.get("status") == "PHASE5DP_RESQ_SOLANA_TRIAGE_EVIDENCE_FROZEN",
             "unexpected Phase5DP protocol status")
    _require(protocol.get("freeze_base_commit") == "ce513c3b1de30e79936a6a35f3c933206ecf7e11",
             "Phase5DP base commit changed")
    _require(protocol.get("selection", {}).get("candidate_dependent_filtering") is False,
             "candidate-dependent selection is forbidden")
    _require(protocol.get("selection", {}).get("baseline_dependent_filtering") is False,
             "baseline-dependent selection is forbidden")
    return protocol


def _verify_baseline_protocols(protocol: dict[str, Any]) -> dict[str, str]:
    baseline = protocol["baseline"]
    by_path = {
        baseline["phase5by_protocol_path"]: baseline["phase5by_protocol_git_blob_sha1"],
        baseline["full_lockfile_protocol_path"]: baseline["full_lockfile_protocol_git_blob_sha1"],
    }
    loaded = {}
    for relative, expected_blob in by_path.items():
        raw = (ROOT / relative).read_bytes()
        _require(_git_blob_sha1(raw) == expected_blob, f"pinned baseline protocol blob changed: {relative}")
        loaded[relative] = _json_object(raw, relative)

    by_protocol = loaded[baseline["phase5by_protocol_path"]]
    cx_protocol = loaded[baseline["full_lockfile_protocol_path"]]
    expected = {x["id"]: x for x in protocol["advisory_database"]["primary_findings"]}
    observed = {x["id"]: x for x in by_protocol["advisory_database"]["new_advisories"]}
    _require(set(observed) == set(expected), "Phase5BY positive advisory roster differs from Phase5DP")
    for advisory_id, frozen in expected.items():
        row = observed[advisory_id]
        _require(
            row.get("package") == frozen["package"]
            and row.get("version") == frozen["locked_version"]
            and row.get("cargo_audit_status") == "APPLICABLE",
            f"Phase5BY baseline positive differs from Phase5DP: {advisory_id}",
        )
    app = protocol["application"]
    _require(
        by_protocol["application"]["commit"] == app["commit"]
        and by_protocol["application"]["lockfile_git_blob"] == app["files"]["Cargo.lock"]["git_blob_sha1"],
        "Phase5BY ResQ source identity differs from Phase5DP",
    )
    _require(
        cx_protocol["application"]["commit"] == app["commit"]
        and cx_protocol["application"]["lockfile_git_blob"] == app["files"]["Cargo.lock"]["git_blob_sha1"]
        and cx_protocol["advisory_database"]["commit"] == protocol["advisory_database"]["commit"],
        "Phase5CX source identity differs from Phase5DP",
    )
    expected_ids = set(expected) | set(protocol["advisory_database"]["prior_calibration_controls"])
    _require(set(cx_protocol["prior_used_advisory_ids"]) == expected_ids,
             "Phase5CX calibration roster differs from Phase5DP")
    return by_path


def _read_verified(app_dir: Path, spec: dict[str, str]) -> bytes:
    path = app_dir / spec["path"]
    raw = path.read_bytes()
    _require(_git_blob_sha1(raw) == spec["git_blob_sha1"],
             f"pinned ResQ file blob mismatch: {spec['path']}")
    return raw


def _parse_dependency_ref(value: str) -> tuple[str, str | None, str | None]:
    """Parse Cargo.lock dependency refs, including duplicate-version/source suffixes."""
    value = value.strip()
    source = None
    if value.endswith(")") and " (" in value:
        value, source = value.rsplit(" (", 1)
        source = source[:-1]
    if " " in value:
        name, version = value.rsplit(" ", 1)
        if SEMVER.fullmatch(version):
            return name, version, source
    return value, None, source


def _parse_lockfile(raw: bytes) -> tuple[dict[str, Any], dict[tuple[str, str, str | None], dict], dict[str, list[dict]]]:
    try:
        lock = tomllib.loads(raw.decode("utf-8", "strict"))
    except (UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
        raise TriageEvidenceError(f"Cargo.lock is invalid: {type(exc).__name__}") from exc
    packages = lock.get("package")
    _require(isinstance(packages, list) and packages, "Cargo.lock package table is missing")
    nodes: dict[tuple[str, str, str | None], dict] = {}
    by_name: dict[str, list[dict]] = {}
    for package in packages:
        _require(isinstance(package, dict), "Cargo.lock package entry is malformed")
        name, version = package.get("name"), package.get("version")
        _require(isinstance(name, str) and isinstance(version, str),
                 "Cargo.lock package identity is incomplete")
        source = package.get("source")
        key = (name, version, source)
        _require(key not in nodes, f"duplicate Cargo.lock package node: {name} {version}")
        dependencies = package.get("dependencies", [])
        _require(isinstance(dependencies, list) and all(isinstance(x, str) for x in dependencies),
                 f"Cargo.lock dependency list is malformed: {name} {version}")
        node = {"key": key, "name": name, "version": version, "source": source,
                "dependency_refs": dependencies, "edges": []}
        nodes[key] = node
        by_name.setdefault(name, []).append(node)

    for node in nodes.values():
        for ref in node["dependency_refs"]:
            name, version, source = _parse_dependency_ref(ref)
            candidates = by_name.get(name, [])
            if version is not None:
                candidates = [x for x in candidates if x["version"] == version]
            if source is not None:
                candidates = [x for x in candidates if x["source"] == source]
            _require(len(candidates) == 1,
                     f"Cargo.lock dependency does not resolve uniquely: {ref!r}")
            node["edges"].append(candidates[0])
    return lock, nodes, by_name


def _dependency_package_name(alias: str, spec: Any) -> str:
    if isinstance(spec, dict):
        package = spec.get("package")
        return package if isinstance(package, str) and package else alias
    return alias


def _manifest_dependency_names(manifest: dict[str, Any], sections: tuple[str, ...]) -> set[str]:
    names: set[str] = set()
    for section in sections:
        values = manifest.get(section, {})
        _require(isinstance(values, dict), f"Cargo manifest {section} is malformed")
        for alias, spec in values.items():
            _require(isinstance(alias, str), f"Cargo manifest {section} dependency name is invalid")
            names.add(_dependency_package_name(alias, spec))
    return names


def _manifest_nodes(app_dir: Path, protocol: dict, lock_nodes: dict, by_name: dict) -> tuple[dict, dict, dict]:
    app = protocol["application"]
    root_raw = _read_verified(app_dir, app["files"]["Cargo.toml"])
    anchor_raw = _read_verified(app_dir, app["files"]["Anchor.toml"])
    root_manifest = tomllib.loads(root_raw.decode("utf-8", "strict"))
    anchor = tomllib.loads(anchor_raw.decode("utf-8", "strict"))
    members = root_manifest.get("workspace", {}).get("members")
    _require(members == app["workspace_members"], "Cargo workspace member roster changed")

    member_data: dict[str, dict] = {}
    for member_path in members:
        spec = app["files"][f"{member_path}/Cargo.toml"]
        raw = _read_verified(app_dir, spec)
        manifest = tomllib.loads(raw.decode("utf-8", "strict"))
        package = manifest.get("package", {})
        package_name = package.get("name")
        package_version = package.get("version")
        _require(isinstance(package_name, str) and isinstance(package_version, str),
                 f"workspace member package identity missing: {member_path}")
        lib_name = manifest.get("lib", {}).get("name", package_name.replace("-", "_"))
        candidates = [x for x in by_name.get(package_name, []) if x["version"] == package_version]
        _require(len(candidates) == 1, f"workspace package missing or ambiguous in Cargo.lock: {package_name}")
        member_data[package_name] = {
            "path": member_path,
            "manifest": manifest,
            "package_name": package_name,
            "package_version": package_version,
            "lib_name": lib_name,
            "node": candidates[0],
            "runtime_names": _manifest_dependency_names(manifest, ("dependencies", "build-dependencies")),
            "dev_names": _manifest_dependency_names(manifest, ("dev-dependencies",)),
        }

    expected_keys = set(app["anchor_program_keys"])
    localnet = anchor.get("programs", {}).get("localnet", {})
    devnet = anchor.get("programs", {}).get("devnet", {})
    _require(isinstance(localnet, dict) and isinstance(devnet, dict),
             "Anchor.toml program cluster tables are missing")
    _require(set(localnet) == expected_keys and set(devnet) == expected_keys,
             "Anchor.toml program keys differ from the frozen workspace roster")
    lib_names = {x["lib_name"] for x in member_data.values()}
    _require(lib_names == expected_keys, "Anchor program keys do not match workspace lib names")
    return member_data, localnet, devnet


def _member_roots(member: dict, declared_names: set[str]) -> list[dict]:
    roots = []
    for ref in member["node"]["dependency_refs"]:
        name, _, _ = _parse_dependency_ref(ref)
        if name in declared_names:
            target_name, version, source = _parse_dependency_ref(ref)
            candidates = [x for x in member["_by_name"][target_name]]
            if version is not None:
                candidates = [x for x in candidates if x["version"] == version]
            if source is not None:
                candidates = [x for x in candidates if x["source"] == source]
            _require(len(candidates) == 1, f"workspace direct dependency does not resolve uniquely: {ref}")
            roots.append(candidates[0])
    expected = set(declared_names)
    resolved = {x["name"] for x in roots}
    _require(resolved == expected,
             f"workspace manifest dependencies do not match Cargo.lock: {member['package_name']}")
    return roots


def _closure(
    roots: list[dict],
    member_data: dict[str, dict],
    by_name: dict[str, list[dict]],
) -> dict[tuple[str, str, str | None], list[str]]:
    """Return shortest package-name paths; workspace members expand only normal/build deps."""
    visited: dict[tuple[str, str, str | None], list[str]] = {}
    queue = deque((node, [node["name"]]) for node in roots)
    while queue:
        node, path = queue.popleft()
        key = node["key"]
        if key in visited:
            continue
        visited[key] = path
        member = member_data.get(node["name"])
        if member and node["version"] == member["package_version"]:
            next_nodes = _member_roots(member, member["runtime_names"])
        else:
            next_nodes = node["edges"]
        for child in next_nodes:
            if child["key"] not in visited:
                queue.append((child, path + [child["name"]]))
    return visited


def _build_program_closures(member_data: dict[str, dict], by_name: dict[str, list[dict]]) -> dict[str, dict]:
    # Attach the same lockfile name index for exact direct-dependency resolution.
    for member in member_data.values():
        member["_by_name"] = by_name
    results = {}
    for member in member_data.values():
        runtime_roots = _member_roots(member, member["runtime_names"])
        dev_roots = _member_roots(member, member["dev_names"])
        results[member["lib_name"]] = {
            "package_name": member["package_name"],
            "runtime_build": _closure(runtime_roots, member_data, by_name),
            "dev": _closure(dev_roots, member_data, by_name),
        }
    return results


def _parse_rustsec(raw: bytes, expected: dict) -> dict:
    text = raw.decode("utf-8", "strict")
    match = FRONTMATTER.match(text)
    _require(match is not None, f"RustSec TOML frontmatter missing: {expected['id']}")
    metadata = tomllib.loads(match.group(1))
    advisory = metadata.get("advisory")
    _require(isinstance(advisory, dict), f"RustSec advisory metadata missing: {expected['id']}")
    versions = metadata.get("versions") or {}
    _require(advisory.get("id") == expected["id"], "RustSec advisory ID mismatch")
    _require(advisory.get("package") == expected["package"], "RustSec package identity mismatch")
    aliases = advisory.get("aliases") or []
    patched = versions.get("patched") or []
    _require(aliases == expected["aliases"], f"RustSec aliases changed: {expected['id']}")
    _require(patched == expected["patched"], f"RustSec patched ranges changed: {expected['id']}")
    return {
        "id": expected["id"],
        "package": expected["package"],
        "locked_version": expected["locked_version"],
        "aliases": aliases,
        "patched": patched,
        "license": advisory.get("license") or metadata.get("license"),
        "source_blob_sha1": expected["git_blob_sha1"],
    }


def _fetch_cve_evidence(protocol: dict) -> tuple[dict[str, dict], dict]:
    cve_source = protocol["cve_program"]
    verified: dict[str, dict] = {}
    for case in cve_source["records"]:
        url = (
            "https://raw.githubusercontent.com/"
            f"{cve_source['repository']}/{cve_source['commit']}/{case['path']}"
        )
        raw = _fetch_bytes(url, max_bytes=MAX_CVE_BYTES)
        _require(_git_blob_sha1(raw) == case["git_blob_sha1"],
                 f"CVE Program blob mismatch: {case['cve_id']}")
        expected = {
            "cve_id": case["cve_id"],
            "metric_container": case["metric_container"],
            "cvss_v3_1_base_score": case["cvss_v3_1"]["base_score"],
            "cvss_v3_1_severity": case["cvss_v3_1"]["severity"],
            "cvss_v3_1_vector": case["cvss_v3_1"]["vector"],
        }
        cvss = _verify_cvss_record(expected, raw)
        verified[case["cve_id"]] = {
            "cvss_v3_1": cvss,
            "metric_container": case["metric_container"],
            "source": "CVE Program CNA",
            "source_commit": cve_source["commit"],
            "source_blob_sha1": case["git_blob_sha1"],
        }
    return verified, cve_source


def _fetch_kev_and_epss(protocol: dict, cve_ids: list[str]) -> tuple[dict[str, dict], dict[str, dict], dict]:
    kev_source = protocol["cisa_kev"]
    kev_url = (
        "https://raw.githubusercontent.com/"
        f"{kev_source['repository']}/{kev_source['commit']}/{kev_source['path']}"
    )
    kev_raw = _fetch_bytes(kev_url, max_bytes=MAX_CISA_BYTES)
    _require(_git_blob_sha1(kev_raw) == kev_source["git_blob_sha1"],
             "CISA KEV catalog Git blob mismatch")
    kev = _json_object(kev_raw, "CISA KEV catalog")
    _require(
        kev.get("catalogVersion") == kev_source["catalog_version"]
        and kev.get("dateReleased") == kev_source["date_released"]
        and kev.get("count") == kev_source["declared_count"],
        "CISA KEV catalog metadata differs from the frozen protocol",
    )
    rows = kev.get("vulnerabilities")
    _require(isinstance(rows, list) and len(rows) == kev_source["declared_count"],
             "CISA KEV vulnerability count mismatch")
    kev_by_id = {row.get("cveID"): row for row in rows if isinstance(row, dict)}
    _require(len(kev_by_id) == len(rows), "CISA KEV catalog contains duplicate CVE IDs")
    kev_result = {}
    for cve_id in cve_ids:
        row = kev_by_id.get(cve_id)
        kev_result[cve_id] = (
            {"status": "listed", "date_added": row.get("dateAdded"),
             "known_ransomware_campaign_use": row.get("knownRansomwareCampaignUse")}
            if row else {"status": "not_listed_in_pinned_catalog", "date_added": None,
                         "known_ransomware_campaign_use": None}
        )

    epss_source = protocol["first_epss"]
    query = urlencode({"cve": ",".join(cve_ids), "date": epss_source["score_date"]})
    epss_raw = _fetch_bytes(f"{epss_source['api']}?{query}", max_bytes=MAX_EPSS_BYTES)
    epss_rows = _parse_epss(epss_raw, set(cve_ids), epss_source["score_date"])
    epss_result = {
        cve_id: (
            {"status": "available", **epss_rows[cve_id]}
            if cve_id in epss_rows else
            {"status": "missing", "epss": None, "percentile": None,
             "date": epss_source["score_date"]}
        )
        for cve_id in cve_ids
    }
    source_meta = {
        "cisa_kev": {
            "catalog_version": kev_source["catalog_version"],
            "date_released": kev_source["date_released"],
            "git_blob_sha1": kev_source["git_blob_sha1"],
        },
        "first_epss": {
            "score_date": epss_source["score_date"],
            "response_sha256": hashlib.sha256(epss_raw).hexdigest(),
            "attribution": epss_source["attribution"],
        },
    }
    return kev_result, epss_result, source_meta


def build_report(app_dir: Path, rustsec_dir: Path, protocol_path: Path = DEFAULT_PROTOCOL) -> dict[str, Any]:
    protocol = _load_protocol(protocol_path)
    baseline_protocol_blobs = _verify_baseline_protocols(protocol)
    app_dir = app_dir.resolve()
    rustsec_dir = rustsec_dir.resolve()
    _require(app_dir.is_dir() and (app_dir / ".git").exists(), "ResQ must be a pinned Git checkout")
    _require(rustsec_dir.is_dir() and (rustsec_dir / ".git").exists(), "RustSec must be a pinned Git checkout")

    import subprocess
    app_commit = subprocess.run(
        ["git", "-C", str(app_dir), "rev-parse", "HEAD"], capture_output=True, text=True, check=False
    )
    rustsec_commit = subprocess.run(
        ["git", "-C", str(rustsec_dir), "rev-parse", "HEAD"], capture_output=True, text=True, check=False
    )
    _require(app_commit.returncode == 0 and app_commit.stdout.strip() == protocol["application"]["commit"],
             "ResQ checkout commit differs from the frozen protocol")
    _require(rustsec_commit.returncode == 0 and rustsec_commit.stdout.strip() == protocol["advisory_database"]["commit"],
             "RustSec checkout commit differs from the frozen protocol")

    app = protocol["application"]
    lock_raw = _read_verified(app_dir, app["files"]["Cargo.lock"])
    lock, nodes, by_name = _parse_lockfile(lock_raw)
    member_data, localnet, devnet = _manifest_nodes(app_dir, protocol, nodes, by_name)
    closures = _build_program_closures(member_data, by_name)

    rustsec = protocol["advisory_database"]
    findings = []
    cve_ids = []
    for expected in rustsec["primary_findings"]:
        path = rustsec_dir / expected["path"]
        raw = path.read_bytes()
        _require(_git_blob_sha1(raw) == expected["git_blob_sha1"],
                 f"RustSec advisory blob mismatch: {expected['id']}")
        advisory = _parse_rustsec(raw, expected)
        candidates = [x for x in by_name.get(expected["package"], [])
                      if x["version"] == expected["locked_version"]]
        _require(len(candidates) == 1, f"pinned package version missing or ambiguous: {expected['package']}")
        package_node = candidates[0]
        program_usage = {}
        for program, closure in closures.items():
            runtime_path = closure["runtime_build"].get(package_node["key"])
            dev_path = closure["dev"].get(package_node["key"])
            if runtime_path and dev_path:
                classification = "runtime_build_and_dev"
            elif runtime_path:
                classification = "runtime_or_build_transitive"
            elif dev_path:
                classification = "dev_only_transitive"
            else:
                classification = "not_in_program_dependency_closure"
            program_usage[program] = {
                "classification": classification,
                "runtime_build_path": runtime_path,
                "dev_path": dev_path,
            }
        cve_aliases = [x for x in advisory["aliases"] if re.fullmatch(r"CVE-\d{4}-\d{4,19}", x)]
        _require(len(cve_aliases) <= 1, f"multiple CVE aliases require explicit adjudication: {expected['id']}")
        if cve_aliases:
            cve_ids.append(cve_aliases[0])
        findings.append({
            "advisory": advisory,
            "package_node": {"name": package_node["name"], "version": package_node["version"],
                             "source": package_node["source"]},
            "program_usage": program_usage,
            "cve_id": cve_aliases[0] if cve_aliases else None,
            "asset_criticality": {"status": "not_supplied", "value": None, "source": None},
            "risk_score": None,
        })

    cve_evidence, cve_source = _fetch_cve_evidence(protocol)
    expected_cve_ids = {x["cve_id"] for x in cve_source["records"]}
    _require(set(cve_ids) == expected_cve_ids, "RustSec CVE alias set differs from the frozen CVE cohort")
    kev_result, epss_result, source_meta = _fetch_kev_and_epss(protocol, sorted(cve_ids))

    for finding in findings:
        cve_id = finding["cve_id"]
        if cve_id:
            finding["cve_evidence"] = {
                **cve_evidence[cve_id],
                "cisa_kev": kev_result[cve_id],
                "first_epss": epss_result[cve_id],
            }
            finding["telegraph_intent_projection"] = {
                "intent": protocol["telegraph_intent"]["intent"],
                "input_compatible": True,
                "request": {"cve_id": cve_id},
                "expected_response_field": "cvss_base_score",
                "cvss_source": "CNA",
                "provider_call_made": False,
                "additional_local_fields_not_exposed": [
                    "CISA KEV membership", "FIRST EPSS probability", "asset criticality",
                    "program dependency closure"
                ],
            }
        else:
            finding["cve_evidence"] = {"status": "no_cve_alias"}
            finding["telegraph_intent_projection"] = {
                "intent": protocol["telegraph_intent"]["intent"],
                "input_compatible": False,
                "request": None,
                "reason": "The pinned RustSec record has no CVE alias; the live Intent accepts cve_id only.",
                "provider_call_made": False,
            }

    member_by_lib = {value["lib_name"]: value for value in member_data.values()}
    return {
        "status": "PHASE5DP_RESQ_SOLANA_TRIAGE_EVIDENCE_COMPLETED",
        "decision": "EVIDENCE_VECTOR_ONLY_REQUIRES_CALLER_ASSET_CONTEXT",
        "application": {
            "repository": app["repository"],
            "commit": app["commit"],
            "workspace_members": app["workspace_members"],
            "anchor_program_keys": app["anchor_program_keys"],
            "program_id_rpc_check": False,
            "cargo_lock_version": lock.get("version"),
            "cargo_lock_package_entries": len(lock.get("package", [])),
        },
        "baseline": {
            "tool": protocol["baseline"]["tool"],
            "version": protocol["baseline"]["version"],
            "positive_findings": protocol["baseline"]["expected_positive_findings"],
            "full_lockfile_replay": protocol["baseline"]["full_lockfile_replay"],
            "interpretation": "These are the four pinned cargo-audit positives; this report does not rerun cargo-audit or claim candidate accuracy.",
        },
        "summary": {
            "cargo_audit_positive_findings": len(findings),
            "findings_with_cve_alias": len(cve_ids),
            "findings_without_cve_alias": len(findings) - len(cve_ids),
            "live_intent_input_compatible": len(cve_ids),
            "cve_program_records_verified": len(cve_evidence),
            "cisa_kev_listed": sum(x["status"] == "listed" for x in kev_result.values()),
            "epss_available": sum(x["status"] == "available" for x in epss_result.values()),
            "asset_criticality_supplied": 0,
            "scalar_risk_score_emitted": False,
        },
        "sources": {
            "resq_commit": app["commit"],
            "cargo_lock_git_blob_sha1": app["files"]["Cargo.lock"]["git_blob_sha1"],
            "rustsec_commit": rustsec["commit"],
            "cve_program_commit": cve_source["commit"],
            "phase5dp_protocol_git_blob_sha1": PROTOCOL_BLOB,
            "baseline_protocol_blobs": baseline_protocol_blobs,
            "rustsec_advisory_blobs": {x["id"]: x["git_blob_sha1"] for x in rustsec["primary_findings"]},
            **source_meta,
        },
        "program_closures": {
            name: {
                "package_name": member_by_lib[name]["package_name"],
                "runtime_build_package_count": len(closures[name]["runtime_build"]),
                "dev_package_count": len(closures[name]["dev"]),
            }
            for name in closures
        },
        "findings": findings,
        "telegraph_intent_contract": {
            "intent": protocol["telegraph_intent"]["intent"],
            "request_params": protocol["telegraph_intent"]["request_params"],
            "response_fields": protocol["telegraph_intent"]["response_fields"],
            "provider_call_made": False,
            "contract_gap": "The live projection does not accept program dependency context, CISA KEV membership, EPSS or asset criticality.",
        },
        "interpretation_limits": protocol["non_claims"],
    }


def _write_once(path: Path, payload: dict[str, Any]) -> None:
    _require(path.suffix == ".json" and not path.exists() and not path.is_symlink(),
             "output must be a fresh write-once JSON file")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(payload, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app-dir", type=Path, required=True)
    parser.add_argument("--rustsec-dir", type=Path, required=True)
    parser.add_argument("--protocol", type=Path, default=DEFAULT_PROTOCOL)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    report = build_report(args.app_dir, args.rustsec_dir, args.protocol)
    _write_once(args.out, report)
    print(json.dumps({"status": report["status"], "decision": report["decision"],
                      "summary": report["summary"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
