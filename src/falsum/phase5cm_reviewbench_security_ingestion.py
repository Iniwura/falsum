"""Ingest the pinned ReviewBench security subset without scoring candidates or calling models."""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any
from urllib.parse import urlparse
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[2]
PROTOCOL_PATH = ROOT / "data/phase5cm-reviewbench-security-ingestion-protocol.json"
PROTOCOL_BLOB = "178499dbe6955a575ae771ba1ac5298ede4ec945"
MAX_SOURCE_BYTES = 1_000_000


class ReviewBenchIngestionError(RuntimeError):
    """Pinned ReviewBench source or schema failed closed."""


def need(condition: bool, message: str) -> None:
    if not condition:
        raise ReviewBenchIngestionError(message)


def git_blob(data: bytes) -> str:
    header = b"blob " + str(len(data)).encode("ascii") + b"\0"
    return hashlib.sha1(header + data).hexdigest()


def load_protocol() -> dict[str, Any]:
    raw = PROTOCOL_PATH.read_bytes()
    need(git_blob(raw) == PROTOCOL_BLOB, "ReviewBench protocol Git blob changed")
    protocol = json.loads(raw.decode("utf-8", "strict"))
    need(protocol.get("status") == "PHASE5CM_REVIEWBENCH_SECURITY_SOURCE_ROSTER_FROZEN",
         "unexpected ReviewBench protocol status")
    need(protocol.get("frozen_before_candidate_or_ingestion_implementation") is True,
         "ReviewBench source roster was not frozen before implementation")
    need(protocol["selection"]["selected_pr_count"] == 8
         and len(protocol["selection"]["source_identities"]) == 8,
         "ReviewBench selected PR roster changed")
    need(len({x["repo"] for x in protocol["selection"]["source_identities"]}) == 8,
         "ReviewBench source repositories are not unique")
    disjointness = protocol["source_disjointness"]
    need(disjointness.get("status") == "PARTIAL_HISTORICAL_REPOSITORY_NAME_AUDIT_NO_MATCHES"
         and disjointness.get("checked_file_count") == len(disjointness.get("checked_files", [])) == 34
         and disjointness.get("exact_name_matches_found") == 0,
         "ReviewBench historical source-name audit metadata changed")
    need(protocol["expected_counts"] == {
        "security_findings": 52,
        "security_true_positives": 27,
        "security_false_positives": 25,
        "prs_with_security_tp": 8,
        "repositories": 8,
    }, "ReviewBench expected security counts changed")
    export_spec = protocol["dataset"]["test_set_export"]
    need(protocol["scoring_gate"]["candidate_traces"] ==
         "NOT_PUBLISHED_AS_COMPLETE_PRODUCER_SPECIFIC_TRACES"
         and export_spec["interpretation"] ==
         "This is a canonical TP-only gold export, not a raw candidate response trace.",
         "ReviewBench raw candidate-trace limitation changed")
    return protocol


def fetch_pinned(protocol: dict[str, Any], path: str, expected_blob: str) -> bytes:
    need(path and not path.startswith("/") and ".." not in Path(path).parts,
         "invalid pinned ReviewBench path")
    repo = protocol["dataset"]["repository"]
    commit = protocol["dataset"]["commit"]
    url = f"https://raw.githubusercontent.com/{repo}/{commit}/{path}"
    with urlopen(url, timeout=30) as response:
        final_url = getattr(response, "geturl", lambda: url)()
        need(urlparse(final_url).hostname == "raw.githubusercontent.com",
             "unexpected redirect while fetching pinned ReviewBench source")
        raw = response.read(MAX_SOURCE_BYTES + 1)
    need(len(raw) <= MAX_SOURCE_BYTES,
         f"ReviewBench source exceeds bounded 1 MB limit: {path}")
    need(git_blob(raw) == expected_blob,
         f"ReviewBench Git blob mismatch: {path}")
    return raw


def validate_test_set_export(
    protocol: dict[str, Any], manifest: list[dict[str, Any]]
) -> dict[str, Any]:
    spec = protocol["dataset"]["test_set_export"]
    export_raw = fetch_pinned(protocol, spec["path"], spec["git_blob"])
    export = json.loads(export_raw.decode("utf-8", "strict"))
    need(isinstance(export, dict) and len(export) == 25,
         "ReviewBench test findings export must contain 25 PR keys")

    expected_keys = set()
    for entry in manifest:
        repo_key = entry["repo"].replace("https://github.com/", "").replace("/", "_")
        expected_keys.add(f"{repo_key}_{entry['pr_number']}-{entry['head'][:8]}")
    need(set(export) == expected_keys,
         "ReviewBench findings export keys differ from the frozen 25-PR manifest")

    total_findings = 0
    for key, findings in export.items():
        need(isinstance(findings, list), f"ReviewBench export findings are not an array: {key}")
        for item in findings:
            need(isinstance(item, dict), f"ReviewBench export finding is not an object: {key}")
            need("tp_fp" not in item and "producer" not in item,
                 f"ReviewBench export unexpectedly contains candidate/label metadata: {key}")
            total_findings += 1

    generator_raw = fetch_pinned(
        protocol, spec["generator_path"], spec["generator_git_blob"]
    )
    generator = generator_raw.decode("utf-8", "strict")
    need('.filter((finding) => finding.tp_fp === "tp")' in generator
         and ".map(exportFinding)" in generator,
         "ReviewBench test export generator no longer proves TP-only gold projection")

    return {
        "path": spec["path"],
        "git_blob": spec["git_blob"],
        "generator_path": spec["generator_path"],
        "generator_git_blob": spec["generator_git_blob"],
        "pr_keys": len(export),
        "exported_findings": total_findings,
        "tp_fp_fields_present": False,
        "producer_fields_present": False,
        "is_raw_candidate_trace": False,
    }


def _producer_summary(findings: list[dict[str, Any]]) -> dict[str, dict[str, int]]:
    counts: dict[str, Counter[str]] = defaultdict(Counter)
    for item in findings:
        counts[item["producer"]][item["tp_fp"]] += 1
    return {
        producer: {
            "findings": values["tp"] + values["fp"],
            "tp": values["tp"],
            "fp": values["fp"],
        }
        for producer, values in sorted(counts.items())
    }


def ingest(protocol: dict[str, Any]) -> dict[str, Any]:
    dataset = protocol["dataset"]
    manifest_spec = dataset["selection_manifest"]
    manifest_raw = fetch_pinned(protocol, manifest_spec["path"], manifest_spec["git_blob"])
    manifest = json.loads(manifest_raw.decode("utf-8", "strict"))
    need(isinstance(manifest, list) and len(manifest) == 25,
         "pinned ReviewBench test manifest must contain 25 PRs")
    manifest_by_identity = {
        (entry["repo"], entry["pr_number"]): entry
        for entry in manifest
    }
    need(len(manifest_by_identity) == 25,
         "ReviewBench test manifest contains duplicate PR identities")

    picks_spec = dataset["selection_notes"]
    picks_raw = fetch_pinned(protocol, picks_spec["path"], picks_spec["git_blob"])
    picks = picks_raw.decode("utf-8", "strict")
    need("PRs with ≥1 security TP finding**: 8" in picks,
         "ReviewBench security-TP selection note changed")
    export_summary = validate_test_set_export(protocol, manifest)

    selected = protocol["selection"]["source_identities"]
    all_security: list[dict[str, Any]] = []
    per_pr: list[dict[str, Any]] = []
    observed_producers: dict[str, Counter[str]] = defaultdict(Counter)

    for spec in selected:
        need(spec["path"] in picks,
             f"selected golden file is absent from frozen picks: {spec['path']}")
        manifest_entry = manifest_by_identity.get((spec["repo"], spec["pr_number"]))
        need(manifest_entry is not None,
             f"selected PR is absent from the 25-task manifest: {spec['repo']}#{spec['pr_number']}")
        need(manifest_entry["base"] == spec["base"] and manifest_entry["head"] == spec["head"],
             f"manifest commit identity differs: {spec['repo']}#{spec['pr_number']}")

        raw = fetch_pinned(protocol, spec["path"], spec["git_blob"])
        record = json.loads(raw.decode("utf-8", "strict"))
        pr = record.get("pr", {})
        need(pr.get("repo") == spec["repo"]
             and pr.get("pr_number") == spec["pr_number"]
             and pr.get("base") == spec["base"]
             and pr.get("head") == spec["head"],
             f"golden PR identity differs: {spec['repo']}#{spec['pr_number']}")

        findings = record.get("findings")
        need(isinstance(findings, list), f"golden findings are not an array: {spec['path']}")
        security = [item for item in findings if item.get("category") == "security"]
        need(security, f"selected PR has no security findings: {spec['repo']}#{spec['pr_number']}")
        for item in security:
            need(item.get("tp_fp") in {"tp", "fp"},
                 f"security finding lacks TP/FP label: {spec['path']}")
            need(isinstance(item.get("producer"), str) and item["producer"],
                 f"security finding lacks producer: {spec['path']}")
            need(isinstance(item.get("source"), dict)
                 and isinstance(item["source"].get("type"), str)
                 and item["source"]["type"],
                 f"security finding lacks source type: {spec['path']}")
            need(isinstance(item.get("tp_fp_justification"), str)
                 and item["tp_fp_justification"].strip(),
                 f"security finding lacks label justification: {spec['path']}")
            observed_producers[item["producer"]][item["tp_fp"]] += 1

        tp = sum(item["tp_fp"] == "tp" for item in security)
        fp = sum(item["tp_fp"] == "fp" for item in security)
        need(tp > 0, f"selected PR lacks a security TP: {spec['repo']}#{spec['pr_number']}")
        all_security.extend(security)
        per_pr.append({
            "key": spec["key"],
            "repo": spec["repo"],
            "pr_number": spec["pr_number"],
            "base": spec["base"],
            "head": spec["head"],
            "golden_path": spec["path"],
            "golden_git_blob": spec["git_blob"],
            "security_findings": len(security),
            "tp": tp,
            "fp": fp,
        })

    total_tp = sum(item["tp_fp"] == "tp" for item in all_security)
    total_fp = sum(item["tp_fp"] == "fp" for item in all_security)
    expected = protocol["expected_counts"]
    need(len(all_security) == expected["security_findings"],
         "ReviewBench security finding count differs from frozen protocol")
    need(total_tp == expected["security_true_positives"]
         and total_fp == expected["security_false_positives"],
         "ReviewBench security TP/FP counts differ from frozen protocol")
    need(len(per_pr) == expected["prs_with_security_tp"],
         "ReviewBench security-TP PR count differs from frozen protocol")

    producer_counts = {
        producer: {
            "findings": counts["tp"] + counts["fp"],
            "tp": counts["tp"],
            "fp": counts["fp"],
        }
        for producer, counts in sorted(observed_producers.items())
    }
    frozen_producers = {
        item["producer"]: {
            "findings": item["findings"],
            "tp": item["tp"],
            "fp": item["fp"],
        }
        for item in protocol["observed_producer_counts_after_dataset_deduplication"]
    }
    need(producer_counts == frozen_producers,
         "ReviewBench deduplicated producer counts differ from frozen protocol")

    return {
        "status": "PHASE5CM_REVIEWBENCH_SECURITY_INGESTION_VALIDATED",
        "dataset_repository": dataset["repository"],
        "dataset_commit": dataset["commit"],
        "repository_license": dataset["repository_license"],
        "selection_manifest_git_blob": manifest_spec["git_blob"],
        "selection_notes_git_blob": picks_spec["git_blob"],
        "selected_prs": per_pr,
        "counts": {
            "selected_prs": len(per_pr),
            "selected_repositories": len({item["repo"] for item in per_pr}),
            "security_findings": len(all_security),
            "tp": total_tp,
            "fp": total_fp,
        },
        "deduplicated_producer_counts_not_standalone_accuracy": producer_counts,
        "published_test_export": export_summary,
        "candidate_trace_availability": protocol["scoring_gate"]["candidate_traces"],
        "source_disjointness_audit": {
            "status": protocol["source_disjointness"]["status"],
            "falsum_main_commit_checked": protocol["source_disjointness"]["falsum_main_commit_checked"],
            "historical_data_files_checked": protocol["source_disjointness"]["checked_file_count"],
            "exact_repository_name_matches": protocol["source_disjointness"]["exact_name_matches_found"],
            "complete_source_identity_proof": False,
        },
        "evaluation_status": "INGESTION_ONLY_NO_CANDIDATE_SCORING",
        "limits": [
            "Labels are classifier-assisted and human-reviewed, not wholly independent AppSec gold.",
            "Golden findings are deduplicated across producers; per-producer counts are not standalone producer accuracy.",
            "The published findings.json is a TP-only gold projection generated from golden records, not a raw candidate trace.",
            "No complete raw candidate trace per producer is published for this subset.",
            "ReviewBench semantic matching and unmatched-finding classification require model calls; none were made.",
            "Source disjointness against all historical FALSUM cohorts is not yet fully established.",
            "No FALSUM accuracy, measured improvement, adoption or Telegraph network impact is claimed.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    protocol = load_protocol()
    report = ingest(protocol)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
