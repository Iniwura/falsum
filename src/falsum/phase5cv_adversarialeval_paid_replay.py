"""Phase 5CV: replay an independently authored paid-response security cohort.

The upstream raw miner responses are not separately licensed. They are read only
from a pinned public checkout, processed transiently, and never written to the
repository or uploaded as an artifact. Only aggregate, redacted measurements are
persisted. This is a package/version consistency study against frozen OSV
references, not human AppSec gold or a blind holdout.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Any

from .osv import version_status

ROOT = Path(__file__).resolve().parents[2]
PROTOCOL_PATH = "data/phase5cv-adversarialeval-paid-benchmark-protocol.json"
PROTOCOL_GIT_BLOB_SHA1 = "56d5dad889af5b5458e1d38958e6502bae9ce05a"
STATUS = "PHASE5CV_EXTERNAL_PAID_SECURITY_REPLAY_COMPLETED"
ECOSYSTEMS = {
    "pypi": "PyPI",
    "npm": "npm",
    "maven": "Maven",
    "golang": "Go",
    "cargo": "crates.io",
    "gem": "RubyGems",
}
ADVISORY_ID = re.compile(
    r"\b(?:GHSA(?:-[23456789cfghjmpqrvwx]{4}){3}|CVE-\d{4}-\d{4,}"
    r"|PYSEC-\d{4}-\d+|GO-\d{4}-\d{4,}|RUSTSEC-\d{4}-\d{4}"
    r"|RUBYSEC-\d{4}-\d{4})\b",
    re.I,
)
VERSION_TOKEN = re.compile(
    r"(?<![A-Za-z0-9])v?(\d+(?:\.\d+){1,3}(?:[-+][0-9A-Za-z.-]+)?)(?![A-Za-z0-9])"
)
AFFECTED_WORD = re.compile(
    r"\b(?:affected|vulnerable|in\s+range|within|inside|applies|affects|affecting)\b",
    re.I,
)
UNAFFECTED_WORD = re.compile(
    r"\b(?:unaffected|fixed|patched|safe|resolved|resolves|upgrade(?:d)?\s+to)\b",
    re.I,
)
NEGATION_WORD = re.compile(r"\b(?:not|never|no\s+longer)\b", re.I)
RANGE_WORD = re.compile(
    r"(?:<=|>=|<|>)|\b(?:before|after|below|above|earlier|later|prior|through|between|since|until)\b",
    re.I,
)
FORBIDDEN_REPORT_KEYS = {
    "miner", "miner_id", "receipt", "escrow_receipt", "payment_response",
    "payer", "tx_hash", "raw_answer", "answer_text", "response_text",
    "raw_result", "prompt", "payment",
}


class ReplayError(ValueError):
    """Raised when frozen source material or a replay contract changes."""


@dataclass(frozen=True)
class PackageRef:
    purl_type: str
    name: str
    version: str

    @property
    def ecosystem(self) -> str:
        return ECOSYSTEMS[self.purl_type]


def need(condition: bool, message: str) -> None:
    if not condition:
        raise ReplayError(message)


def git_blob(raw: bytes) -> str:
    header = f"blob {len(raw)}\0".encode("ascii")
    return hashlib.sha1(header + raw).hexdigest()


def parse_purl(target: str) -> PackageRef:
    match = re.fullmatch(r"pkg:([a-z]+)/(.+)@([^@\s]+)", target or "")
    if not match:
        raise ReplayError("selected target is not an exact package URL")
    purl_type, name, version = match.groups()
    if purl_type not in ECOSYSTEMS:
        raise ReplayError("unsupported package ecosystem")
    if purl_type == "maven":
        name = name.replace("/", ":")
    elif purl_type == "pypi":
        name = re.sub(r"[-_.]+", "-", name).lower()
    elif purl_type == "golang" and version.startswith("v"):
        version = version[1:]
    return PackageRef(purl_type, name, version)


def version_claims(text: str) -> list[dict[str, str]]:
    """Find only explicit status-qualified version claims; ranges/negation are ambiguous."""
    claims: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for match in VERSION_TOKEN.finditer(text or ""):
        start, end = match.span()
        window = (text[max(0, start - 48):min(len(text), end + 48)]
                  if text else "")
        affected = bool(AFFECTED_WORD.search(window))
        unaffected = bool(UNAFFECTED_WORD.search(window))
        if not affected and not unaffected:
            continue
        version = match.group(1)
        if affected and unaffected or NEGATION_WORD.search(window) or RANGE_WORD.search(window):
            status = "ambiguous"
        else:
            status = "affected" if affected else "unaffected"
        key = (version, status)
        if key not in seen:
            claims.append({"version": version, "status": status})
            seen.add(key)
    return claims


def falsum_decision(
    result: Any,
    *,
    package_key: tuple[str, str],
    expected_status: str,
    allowed_ids: set[str],
    range_claim_status: dict[tuple[str, str, str], str],
) -> tuple[str, str]:
    """Deterministic FALSUM source-bound decision for one structured package answer."""
    if not isinstance(result, dict):
        return "abstain", "no_usable_result"
    verdict = result.get("verdict")
    if verdict not in {"Secure", "Needs changes", "Insecure"}:
        return "abstain", "unsupported_verdict"
    count = result.get("vulnerability_count")
    if (isinstance(count, bool) or not isinstance(count, (int, float))
            or not math.isfinite(float(count)) or count < 0 or not float(count).is_integer()):
        return "abstain", "invalid_count"

    expected_verdict = (
        {"Needs changes", "Insecure"} if expected_status == "affected" else {"Secure"}
    )
    if verdict not in expected_verdict:
        return "reject", "verdict_conflict"
    if expected_status == "affected" and count < 1:
        return "reject", "count_conflict"
    if expected_status == "unaffected" and count != 0:
        return "reject", "count_conflict"

    issues = result.get("issues")
    if issues is None:
        issues = []
    if not isinstance(issues, list) or any(not isinstance(item, str) for item in issues):
        return "abstain", "malformed_issues"
    summary = result.get("summary")
    if summary is None:
        summary = ""
    if not isinstance(summary, str):
        return "abstain", "malformed_summary"

    cited = {
        item.upper()
        for value in [*issues, summary]
        for item in ADVISORY_ID.findall(value)
    }
    if any(identifier not in allowed_ids for identifier in cited):
        return "reject", "citation_not_in_exact_package_version_records"

    text = " ".join([*issues, summary])
    for claim in version_claims(text):
        if claim["status"] == "ambiguous":
            return "abstain", "ambiguous_or_range_version_claim"
        key = (package_key[0], package_key[1], claim["version"].lstrip("v"))
        source_status = range_claim_status.get(key)
        if source_status not in {"affected", "unaffected"}:
            return "abstain", "unsupported_version_claim"
        if claim["status"] != source_status:
            return "reject", "version_claim_conflict"
    return "accept", "source_bound_consistent"


def verdict_only_decision(result: Any, expected_status: str) -> str:
    if not isinstance(result, dict) or result.get("verdict") not in {
        "Secure", "Needs changes", "Insecure"
    }:
        return "abstain"
    predicted = "affected" if result["verdict"] in {"Needs changes", "Insecure"} else "unaffected"
    return "accept" if predicted == expected_status else "reject"


def verified_ask_decision(label: str) -> str:
    if label == "verified":
        return "accept"
    if label == "contradicted":
        return "reject"
    if label in {"unconfirmed", "invalid", "unchecked"}:
        return "abstain"
    raise ReplayError("unknown external Verified Ask label")


def method_metrics(rows: list[dict], method: str) -> dict[str, Any]:
    n = len(rows)
    accepted_correct = false_acceptances = rejected_wrong = false_rejections = abstentions = 0
    for row in rows:
        action = row[method]
        grade = row["grade"]
        if action == "abstain":
            abstentions += 1
        elif action == "accept":
            if grade == "correct":
                accepted_correct += 1
            elif grade == "wrong":
                false_acceptances += 1
            else:
                raise ReplayError("primary metric row has no frozen correct/wrong grade")
        elif action == "reject":
            if grade == "wrong":
                rejected_wrong += 1
            elif grade == "correct":
                false_rejections += 1
            else:
                raise ReplayError("primary metric row has no frozen correct/wrong grade")
        else:
            raise ReplayError("method emitted an unknown decision")
    accepted = accepted_correct + false_acceptances
    rejected = rejected_wrong + false_rejections
    decided = accepted + rejected
    correct_decisions = accepted_correct + rejected_wrong
    return {
        "sample_size": n,
        "correct_reference_answers": sum(row["grade"] == "correct" for row in rows),
        "wrong_reference_answers": sum(row["grade"] == "wrong" for row in rows),
        "accepted": accepted,
        "rejected": rejected,
        "abstentions": abstentions,
        "coverage": round(decided / n, 6) if n else None,
        "abstention_rate": round(abstentions / n, 6) if n else None,
        "accepted_correct": accepted_correct,
        "rejected_wrong": rejected_wrong,
        "false_acceptances": false_acceptances,
        "false_rejections": false_rejections,
        "false_acceptance_rate_among_accepted": (
            round(false_acceptances / accepted, 6) if accepted else None
        ),
        "false_rejection_rate_among_rejected": (
            round(false_rejections / rejected, 6) if rejected else None
        ),
        "selective_accuracy": round(correct_decisions / decided, 6) if decided else None,
        "correct_decisions_over_all": round(correct_decisions / n, 6) if n else None,
    }


def all_call_coverage(rows: list[dict], method: str) -> dict[str, Any]:
    n = len(rows)
    decided = sum(row[method] != "abstain" for row in rows)
    return {
        "call_rows": n,
        "decided": decided,
        "abstentions": n - decided,
        "coverage": round(decided / n, 6) if n else None,
    }


def _assert_redacted(value: Any, path: str = "$") -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            need(str(key).casefold() not in FORBIDDEN_REPORT_KEYS,
                 "report contains a prohibited raw-response or payment field at " + path)
            _assert_redacted(child, path + "." + str(key))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            _assert_redacted(child, path + f"[{index}]")
    elif isinstance(value, str):
        need(not re.search(r"0x[0-9a-fA-F]{40,64}", value),
             "report contains an address or transaction-like hexadecimal value")


def _read_pinned(path: Path, spec: dict) -> bytes:
    raw = path.read_bytes()
    need(len(raw) == spec["bytes"], "source byte size changed: " + spec["path"])
    need(git_blob(raw) == spec["git_blob_sha1"], "source Git blob changed: " + spec["path"])
    return raw


def _jsonl(raw: bytes, label: str) -> list[dict]:
    try:
        lines = raw.decode("utf-8", "strict").splitlines()
    except UnicodeDecodeError as exc:
        raise ReplayError(label + " is not UTF-8") from exc
    rows = []
    for number, line in enumerate(lines, 1):
        need(bool(line.strip()), f"{label} has a blank row at {number}")
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ReplayError(f"{label} has invalid JSON at row {number}") from exc
        need(isinstance(row, dict), f"{label} row {number} is not an object")
        rows.append(row)
    return rows


def _load_protocol(root: Path = ROOT) -> dict:
    raw = (root / PROTOCOL_PATH).read_bytes()
    need(git_blob(raw) == PROTOCOL_GIT_BLOB_SHA1,
         "Phase 5CV pre-inference protocol blob changed")
    protocol = json.loads(raw)
    need(protocol.get("schema_version") == 1
         and protocol.get("status") ==
         "PHASE5CV_EXTERNAL_PAID_SECURITY_REPLAY_FROZEN_BEFORE_IMPLEMENTATION",
         "invalid Phase 5CV frozen protocol")
    need(protocol.get("freeze_time_utc") == "2026-11-29T00:49:38Z",
         "Phase 5CV freeze timestamp changed")
    need(protocol["implementation_gates"]["protocol_committed_before_candidate_inference"] is True
         and protocol["implementation_gates"]["candidate_inference_before_freeze"] is False,
         "candidate evaluation was not frozen before implementation")
    need(protocol["implementation_gates"]["inference_allowed_after_source_audit"] is True,
         "frozen protocol does not permit this post-freeze evaluation")
    need(protocol["implementation_gates"]["raw_answer_text_written_to_artifact"] is False
         and protocol["implementation_gates"]["raw_answer_text_committed"] is False
         and protocol["implementation_gates"]["receipts_addresses_transactions_written_to_artifact"] is False,
         "frozen protocol permits raw response or payment data disclosure")
    need(protocol["implementation_gates"]["paid_calls"] is False
         and protocol["implementation_gates"]["wallet_or_signature_actions"] is False
         and protocol["implementation_gates"]["external_writes"] is False,
         "frozen protocol permits a prohibited external action")
    return protocol


def _source_manifest(source_root: Path, protocol: dict) -> dict:
    ext = protocol["external_source"]
    need((source_root / ".git").exists(), "external source checkout is not a Git repository")
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=source_root, check=True,
        capture_output=True, text=True,
    ).stdout.strip()
    need(head == ext["commit"], "external source checkout is not the frozen commit")
    specs = [ext["rule"], ext["cases"], ext["verified_ask"]["labels"],
             ext["verified_ask"]["sources_cache"]]
    for round_spec in ext["rounds"]:
        specs.extend([round_spec["calls"], round_spec["osv_baseline"]])
    for spec in specs:
        _read_pinned(source_root / spec["path"], spec)
    code_hashes = {}
    for path in ext["verified_ask"]["implementation_paths"] + ["bench/benchlib.py"]:
        code_hashes[path] = git_blob((source_root / path).read_bytes())
    return {
        "repository": ext["repository"],
        "commit": head,
        "license_note": ext["license"],
        "pinned_source_files": len(specs),
        "verified_ask_code_git_blobs": code_hashes,
        "raw_answers_redistributed": False,
    }


def _load_cases(source_root: Path, protocol: dict) -> tuple[dict, dict, dict]:
    ext = protocol["external_source"]
    raw = (source_root / ext["cases"]["path"]).read_bytes()
    cases_doc = json.loads(raw)
    cases = cases_doc.get("cases")
    need(isinstance(cases, list) and len(cases) == ext["cases"]["expected_count"],
         "published case count changed")
    by_id = {}
    for case in cases:
        need(isinstance(case, dict) and isinstance(case.get("id"), str),
             "malformed published case")
        need(case["id"] not in by_id, "duplicate published case identity")
        by_id[case["id"]] = case

    selected_specs = protocol["source_identity"]["selected_cases"]
    selected_ids = [row["id"] for row in selected_specs]
    need(len(selected_ids) == 18 and len(set(selected_ids)) == 18,
         "frozen selected case roster changed")
    selected = {}
    packages = {}
    unique_ids: set[str] = set()
    for spec in selected_specs:
        case = by_id.get(spec["id"])
        need(case is not None and case.get("kind") == "package",
             "selected case is missing or no longer a package case")
        truth = case.get("truth", {})
        need(case.get("target") == spec["target"]
             and truth.get("affected") is spec["affected"]
             and truth.get("osv_count") == spec["osv_count"]
             and set(truth.get("osv_ids", [])) == set(spec["osv_ids"])
             and truth.get("source_url") == spec["source_url"],
             "selected case reference changed: " + spec["id"])
        pkg = parse_purl(case["target"])
        key = (pkg.purl_type, pkg.name)
        family = spec["id"].rsplit("-", 1)[0]
        selected[spec["id"]] = {
            "case": case,
            "spec": spec,
            "package": pkg,
            "package_key": key,
            "family": family,
            "expected_status": "affected" if spec["affected"] else "unaffected",
        }
        packages.setdefault(key, []).append(spec["id"])
        unique_ids.update(str(x).upper() for x in truth.get("osv_ids", []))

    need(sum(x["expected_status"] == "affected" for x in selected.values()) == 9
         and sum(x["expected_status"] == "unaffected" for x in selected.values()) == 9,
         "selected cohort is not nine affected/nine clean")
    need(len(packages) == 9, "selected package-family count changed")
    need(sorted(x["family"] for x in selected.values() if x["expected_status"] == "affected")
         == sorted(x["family"] for x in selected.values() if x["expected_status"] == "unaffected"),
         "affected/clean package pairing changed")
    need(set(protocol["source_identity"]["selected_packages"]) ==
         {x["family"] for x in selected.values()},
         "selected package-family roster changed")
    need(len(unique_ids) == protocol["expected_ingestion"]["selected_unique_advisory_ids"] == 98,
         "selected advisory identity count changed")
    need(unique_ids == {x.upper() for x in protocol["source_identity"]["selected_unique_advisory_ids"]},
         "selected advisory ID roster changed")

    inventory = {x.upper() for x in protocol["source_identity"]["falsum_public_inventory"]["identifiers"]}
    phase5cd = {x.upper() for x in protocol["source_identity"]["prior_phase5cd"]["excluded_identifiers"]}
    need(len(inventory) == 35, "frozen public FALSUM inventory changed")
    need(not (unique_ids & inventory), "selected cohort overlaps the frozen public FALSUM inventory")
    need(not (unique_ids & phase5cd), "selected cohort overlaps the Phase 5CD source identities")
    need(protocol["source_identity"]["public_inventory_overlap"] == []
         and protocol["source_identity"]["phase5cd_overlap"] == [],
         "frozen overlap declaration changed")
    need(protocol["source_identity"]["private_anjoman_overlap"] == "UNKNOWN"
         and protocol["source_identity"]["model_training_or_pretraining_overlap"] == "UNKNOWN"
         and protocol["source_identity"]["blind_holdout_eligible"] is False,
         "private/pretraining overlap limits were removed")
    return selected, packages, by_id


def _load_external_calls(
    source_root: Path, protocol: dict, selected: dict
) -> tuple[list[dict], dict]:
    ext = protocol["external_source"]
    rows: list[dict] = []
    round_counts = Counter()
    delivery_counts = Counter()
    provider_labels: set[str] = set()
    provider_ids: set[str] = set()
    for round_spec in ext["rounds"]:
        round_name = round_spec["name"]
        raw = (source_root / round_spec["calls"]["path"]).read_bytes()
        call_rows = _jsonl(raw, round_spec["calls"]["path"])
        for call in call_rows:
            if call.get("case") not in selected:
                continue
            case = selected[call["case"]]["case"]
            need(call.get("target") == case["target"],
                 "paid response target differs from the frozen case")
            miner_id = call.get("miner_id")
            miner_label = call.get("miner")
            need(isinstance(miner_id, (str, int)) and str(miner_id),
                 "selected paid response lacks its stable response join key")
            need(isinstance(miner_label, str) and miner_label.strip(),
                 "selected paid response lacks its published provider label")
            provider_ids.add(str(miner_id))
            provider_labels.add(miner_label.strip())
            round_counts[round_name] += 1
            delivery_counts["null" if call.get("http") is None else str(call.get("http"))] += 1
            rows.append({
                "round": round_name,
                "case_id": call["case"],
                "family": selected[call["case"]]["family"],
                "target": call["target"],
                "http": call.get("http"),
                "_miner_key": str(miner_id),
                "_call": call,
            })

    expected = protocol["expected_ingestion"]
    need(len(rows) == expected["selected_label_rows"] == 1440,
         "selected paid-call row count changed")
    need(dict(round_counts) == expected["selected_round_counts"],
         "selected per-round call counts changed")
    need(dict(delivery_counts) == expected["selected_delivery_counts"],
         "selected HTTP delivery counts changed")
    need(len(provider_labels) == expected["selected_miners"] == 35,
         "selected distinct provider-label count changed")
    need(sum(1 for row in rows if row["http"] == 200) == expected["selected_delivered"] == 476,
         "selected HTTP-200 delivery count changed")

    # The original free OSV baseline is separately pinned for every round.
    for round_spec in ext["rounds"]:
        baseline_rows = _jsonl(
            (source_root / round_spec["osv_baseline"]["path"]).read_bytes(),
            round_spec["osv_baseline"]["path"],
        )
        baseline_by_case = {row.get("case"): row for row in baseline_rows
                            if row.get("case") in selected}
        need(len(baseline_by_case) == 18,
             "original free OSV baseline does not cover all selected package cases")
        for case_id, selected_row in selected.items():
            baseline = baseline_by_case[case_id]
            result = baseline.get("result")
            truth = selected_row["case"]["truth"]
            expected_verdict = "Insecure" if truth["affected"] else "Secure"
            need(baseline.get("target") == selected_row["case"]["target"]
                 and baseline.get("http") == 200
                 and isinstance(result, dict)
                 and result.get("verdict") == expected_verdict
                 and result.get("vulnerability_count") == truth["osv_count"]
                 and set(str(x).upper() for x in result.get("issues", []))
                     == set(str(x).upper() for x in truth["osv_ids"]),
                 "original OSV baseline differs from the frozen case reference")
    return rows, {
        "selected_call_rows": len(rows),
        "selected_round_counts": dict(sorted(round_counts.items())),
        "selected_delivery_counts": dict(sorted(delivery_counts.items())),
        "unique_provider_labels": len(provider_labels),
        "unique_provider_ids": len(provider_ids),
    }


def _replay_verified_ask(
    source_root: Path, protocol: dict, temp_root: Path
) -> tuple[dict[tuple[str, str, str], str], dict]:
    ext = protocol["external_source"]
    baseline = ext["verified_ask"]
    replay_dir = temp_root / "verified-ask-offline"
    replay_dir.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(source_root / baseline["sources_cache"]["path"],
                    replay_dir / "sources-cache.json")
    command = [
        sys.executable, "-m", "verify.replay",
        str(source_root / "bench/out/round-2"),
        str(source_root / "bench/out/round-3"),
        str(source_root / "bench/out/round-4"),
        "--out", str(replay_dir), "--offline",
    ]
    env = os.environ.copy()
    env["PYTHONPATH"] = str(source_root)
    proc = subprocess.run(
        command, cwd=source_root, env=env, capture_output=True,
        text=True, timeout=600, check=False,
    )
    need(proc.returncode == 0, "pinned Verified Ask offline replay failed")
    generated = (replay_dir / "labels.ndjson").read_bytes()
    pinned = (source_root / baseline["labels"]["path"]).read_bytes()
    need(len(generated) == baseline["labels"]["bytes"]
         and git_blob(generated) == baseline["labels"]["git_blob_sha1"]
         and generated == pinned,
         "Verified Ask labels were not reproduced byte-for-byte from pinned code/cache")
    labels = _jsonl(generated, "Verified Ask replay labels")
    by_key = {}
    for row in labels:
        key = (row["round"], row["case"], str(row["miner_id"]))
        need(key not in by_key, "duplicate Verified Ask response identity")
        by_key[key] = row
    return by_key, {
        "offline_replay_matches_published_labels": True,
        "label_rows_replayed": len(labels),
        "labels_git_blob_sha1": baseline["labels"]["git_blob_sha1"],
        "sources_cache_git_blob_sha1": baseline["sources_cache"]["git_blob_sha1"],
        "raw_labels_uploaded": False,
    }


def _load_osv_queries(
    source_root: Path, protocol: dict, selected: dict, packages: dict
) -> tuple[dict, dict, dict, dict]:
    ext = protocol["external_source"]
    sys.path.insert(0, str(source_root))
    from verify.sources import LiveSources  # pinned external baseline's cache reader

    sources = LiveSources(
        source_root / ext["verified_ask"]["sources_cache"]["path"],
        offline=True,
    )
    query_by_case = {}
    status_by_version = {}
    for case_id, item in selected.items():
        pkg = item["package"]
        vulns = sources.osv_query(pkg)
        need(vulns is not None, "pinned OSV query is missing from the source cache")
        ids = {str(v.get("id", "")).upper() for v in vulns}
        ids.discard("")
        truth = item["case"]["truth"]
        expected_ids = {str(x).upper() for x in truth["osv_ids"]}
        need(len(vulns) == truth["osv_count"] and ids == expected_ids,
             "pinned OSV query differs from the frozen package/version reference")
        aliases = set(ids)
        for vuln in vulns:
            for alias in vuln.get("aliases", []) or []:
                if isinstance(alias, str):
                    aliases.add(alias.upper())
        query_by_case[case_id] = {
            "vulns": vulns,
            "ids": ids,
            "allowed_ids": aliases,
            "status": item["expected_status"],
        }
        status_by_version[(pkg.purl_type, pkg.name, pkg.version)] = item["expected_status"]

    # Re-check each paired version against every advisory record from its affected case.
    # Unsupported ranges remain unknown and therefore cannot support a version claim.
    range_claim_status = {}
    range_counts: dict[str, Counter] = defaultdict(Counter)
    range_conflicts = []
    for package_key, case_ids in packages.items():
        affected_id = next(x for x in case_ids if selected[x]["expected_status"] == "affected")
        clean_id = next(x for x in case_ids if selected[x]["expected_status"] == "unaffected")
        affected_item, clean_item = selected[affected_id], selected[clean_id]
        records = query_by_case[affected_id]["vulns"]
        need(bool(records), "affected package case has no OSV records")
        for item, expected in ((affected_item, "affected"), (clean_item, "unaffected")):
            pkg = item["package"]
            observed = []
            for record in records:
                try:
                    status = version_status(record, pkg.ecosystem, pkg.name, pkg.version)
                except (TypeError, ValueError):
                    status = "unknown"
                observed.append(status)
                range_counts[pkg.ecosystem][status] += 1
            supported = bool(observed) and all(x == expected for x in observed)
            range_claim_status[(pkg.purl_type, pkg.name, pkg.version)] = (
                expected if supported else "unknown"
            )
            if any(x != expected for x in observed):
                range_conflicts.append({
                    "family": affected_item["family"],
                    "version_role": expected,
                    "records": len(observed),
                    "affected": observed.count("affected"),
                    "unaffected": observed.count("unaffected"),
                    "unknown": observed.count("unknown"),
                })
    return query_by_case, status_by_version, {
        "per_ecosystem_range_checks": {
            ecosystem: dict(sorted(counts.items()))
            for ecosystem, counts in sorted(range_counts.items())
        },
        "unsupported_or_conflicting_version_families": range_conflicts,
        "range_claim_versions_supported": sum(
            value in {"affected", "unaffected"} for value in range_claim_status.values()
        ),
        "range_claim_versions_total": len(range_claim_status),
    }, range_claim_status


def _score(
    calls: list[dict],
    selected: dict,
    query_by_case: dict,
    range_claim_status: dict,
    verified_labels: dict,
    source_root: Path,
    protocol: dict,
) -> tuple[list[dict], dict]:
    sys.path.insert(0, str(source_root / "bench"))
    from benchlib import answer, grade

    scored = []
    grade_counts = Counter()
    label_counts = Counter()
    reason_counts = Counter()
    for row in calls:
        case_item = selected[row["case_id"]]
        call = row["_call"]
        label_key = (row["round"], row["case_id"], row["_miner_key"])
        baseline = verified_labels.get(label_key)
        need(baseline is not None, "Verified Ask replay omitted a selected response")
        result = answer(call)
        frozen_grade = grade(case_item["case"], call)
        grade_counts[frozen_grade] += 1
        label_counts[baseline["label"]] += 1
        expected_status = case_item["expected_status"]
        verdict_action = verdict_only_decision(result, expected_status)
        verified_action = verified_ask_decision(baseline["label"])
        query = query_by_case[row["case_id"]]
        falsum_action, reason = falsum_decision(
            result,
            package_key=case_item["package_key"],
            expected_status=expected_status,
            allowed_ids=query["allowed_ids"],
            range_claim_status=range_claim_status,
        )
        reason_counts[reason] += 1
        scored.append({
            "round": row["round"],
            "case_id": row["case_id"],
            "family": row["family"],
            "grade": frozen_grade,
            "verdict_only": verdict_action,
            "verified_ask": verified_action,
            "falsum_source_bound": falsum_action,
            "_reason": reason,
        })

    expected = protocol["expected_ingestion"]
    need(dict(grade_counts) == expected["selected_grades"],
         "published benchmark grades differ from frozen protocol")
    need(dict(label_counts) == expected["selected_labels"],
         "Verified Ask label distribution differs from frozen protocol")
    return scored, {
        "grade_counts": dict(sorted(grade_counts.items())),
        "verified_ask_label_counts": dict(sorted(label_counts.items())),
        "falsum_reason_counts": dict(sorted(reason_counts.items())),
    }


def audit(root: Path = ROOT, *, source_root: Path) -> dict:
    protocol = _load_protocol(root)
    source_root = source_root.resolve()
    source_manifest = _source_manifest(source_root, protocol)
    selected, packages, _ = _load_cases(source_root, protocol)
    calls, call_manifest = _load_external_calls(source_root, protocol, selected)

    with tempfile.TemporaryDirectory(prefix="phase5cv-") as temp:
        temp_root = Path(temp)
        verified_labels, baseline_manifest = _replay_verified_ask(
            source_root, protocol, temp_root
        )
        query_by_case, status_by_version, range_report, range_claim_status = (
            _load_osv_queries(source_root, protocol, selected, packages)
        )
        scored, replay_counts = _score(
            calls, selected, query_by_case, range_claim_status,
            verified_labels, source_root, protocol,
        )

    primary = [row for row in scored if row["grade"] in {"correct", "wrong"}]
    need(len(primary) == protocol["expected_ingestion"]["selected_graded"] == 177,
         "primary graded answer sample size changed")
    methods = {}
    for method in ("verdict_only", "verified_ask", "falsum_source_bound"):
        methods[method] = {
            **method_metrics(primary, method),
            "all_selected_call_coverage": all_call_coverage(scored, method),
        }

    per_round = {}
    for round_name in ("round-2", "round-3", "round-4"):
        subset = [row for row in primary if row["round"] == round_name]
        per_round[round_name] = {
            method: method_metrics(subset, method)
            for method in methods
        }

    per_case = {}
    for case_id in sorted(selected):
        subset = [row for row in primary if row["case_id"] == case_id]
        per_case[case_id] = {
            "family": selected[case_id]["family"],
            "rounds_with_valid_answers": len({row["round"] for row in subset}),
            **{
                method: method_metrics(subset, method)
                for method in methods
            },
        }

    per_family_round = {}
    for family in sorted({item["family"] for item in selected.values()}):
        for round_name in ("round-2", "round-3", "round-4"):
            subset = [row for row in primary
                      if row["family"] == family and row["round"] == round_name]
            per_family_round[f"{family}/{round_name}"] = {
                "method_metrics": {
                    method: method_metrics(subset, method)
                    for method in methods
                }
            }

    report = {
        "schema_version": 1,
        "status": STATUS,
        "protocol_git_blob_sha1": PROTOCOL_GIT_BLOB_SHA1,
        "external_source": source_manifest,
        "cohort": {
            "package_families": len(packages),
            "package_version_cases": len(selected),
            "affected_cases": 9,
            "clean_cases": 9,
            "unique_osv_advisory_ids": 98,
            "rounds": 3,
            "unique_provider_labels": call_manifest["unique_provider_labels"],
            "unique_provider_ids": call_manifest["unique_provider_ids"],
            "selected_call_rows": call_manifest["selected_call_rows"],
            "http_200_deliveries": 476,
            "valid_graded_answers": len(primary),
            "correct_reference_answers": 95,
            "wrong_reference_answers": 82,
            "cluster_units": 27,
            "cluster_definition": "package family x round; miner responses are repeated observations, not independent cases",
            "public_inventory_exact_id_overlap": False,
            "phase5cd_exact_id_overlap": False,
            "private_anjoman_overlap": "UNKNOWN",
            "model_training_or_pretraining_overlap": "UNKNOWN",
            "blind_holdout": False,
        },
        "source_replay": {
            **baseline_manifest,
            **call_manifest,
            **replay_counts,
            "osv_query_records_reauthenticated": sum(
                len(query["vulns"]) for query in query_by_case.values()
            ),
            "osv_query_advisory_ids_reauthenticated": len({
                identifier
                for query in query_by_case.values()
                for identifier in query["ids"]
            }),
            "osv_query_versions_reauthenticated": len(status_by_version),
            "range_semantics": range_report,
        },
        "methods": methods,
        "per_round": per_round,
        "per_package_version": per_case,
        "per_package_family_round": per_family_round,
        "interpretation": {
            "falsum_method": "deterministic source-bound consistency policy; no ML model inference",
            "reference": "the external benchmark's frozen OSV package/version status and frozen answer grades",
            "verified_ask": "pinned external context-aware evidence checker, replayed offline from its published source cache",
            "verdict_only": "same delivered result; only verdict compared with frozen OSV affected/clean status",
            "human_appsec_gold": False,
            "private_or_pretraining_contamination_excluded": False,
            "telegraph_material_acceptance": False,
            "telegraph_ranking_change": False,
            "independent_developer_adoption": False,
            "paid_calls": False,
            "wallet_or_signature_actions": False,
            "external_writes": False,
            "official_submission": False,
            "demo_publication": False,
        },
        "limitations": [
            "The 177 valid graded answers are repeated miner responses over 18 package-version cases, 9 package families and 3 rounds; they are not 177 independent security cases.",
            "The package/version reference is OSV's frozen advisory state. It does not establish exploitability, reachability, dependency paths or production deployment risk.",
            "The external Verified Ask labels are baseline outputs, not independent expert gold; the baseline and FALSUM use the same pinned OSV source cache.",
            "The 9 package families are exact-ID disjoint from the frozen public FALSUM inventory and Phase 5CD, but private Anjoman overlap and model pretraining overlap remain UNKNOWN. This is not a blind holdout.",
            "Raw miner response bodies and payment/receipt data are transient inputs only. They are not committed, logged, or included in the uploaded aggregate artifact.",
            "The range-claim parser can only verify versions in the frozen 18-case roster. Ambiguous, range-based, unsupported or out-of-roster claims abstain.",
            "The repository license is MIT, but raw third-party miner responses are not separately licensed; this replay does not redistribute them.",
        ],
    }
    _assert_redacted(report)
    return report


def _write_once(path: Path, report: dict) -> None:
    need(path.suffix == ".json" and not path.exists() and not path.is_symlink(),
         "output must be a fresh write-once JSON file")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(report, handle, indent=2, sort_keys=True, allow_nan=False)
        handle.write("\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        report = audit(source_root=args.source_root)
        _write_once(args.out, report)
        print(json.dumps({
            "status": report["status"],
            "cohort": report["cohort"],
            "methods": report["methods"],
            "private_anjoman_overlap": "UNKNOWN",
            "blind_holdout": False,
            "raw_answers_uploaded": False,
        }, sort_keys=True))
        return 0
    except (OSError, ValueError, TypeError, KeyError, AssertionError, subprocess.SubprocessError) as exc:
        parser.exit(1, "PHASE5CV FAIL-CLOSED REPLAY: " + str(exc)[:320] + "\n")


if __name__ == "__main__":
    raise SystemExit(main())
