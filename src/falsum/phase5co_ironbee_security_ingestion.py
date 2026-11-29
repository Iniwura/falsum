"""Phase 5CO: pinned ingestion of real external security-review traces and references.

This module verifies an immutable, read-only subset of IronBee's public raw
LLM code-review benchmark. It does not run a model, publish raw responses, or
claim FALSUM accuracy. The three-judge panel is retained as a context-aware
reference, while the simple category-only projection is reported separately.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from .phase5cn_reviewbench_source_disjointness import (
    build_queries,
    github_get_json,
    scan_git_history,
)

ROOT = Path(__file__).resolve().parents[2]
PROTOCOL_PATH = ROOT / "data/phase5co-ironbee-security-ingestion-protocol.json"
PROTOCOL_BLOB = "df4ba0236043f16da25e3cb976764124ac9fb662"
DATASET_REPOSITORY = "ironbee-ai/code-review-benchmarks"
DATASET_COMMIT = "d7300e86b568dad527f501f50510ab5bdbff3bb5"
RAW_BASE = f"https://raw.githubusercontent.com/{DATASET_REPOSITORY}/{DATASET_COMMIT}/"
API_BASE = "https://api.github.com"
MAX_BLOB_BYTES = 1_500_000
MAX_HISTORY_BLOB_BYTES = 5_000_000


class IronBeeIngestionError(RuntimeError):
    """A pinned external source or paired record failed validation."""


def need(condition: bool, message: str) -> None:
    if not condition:
        raise IronBeeIngestionError(message)


def git_blob_sha(raw: bytes) -> str:
    header = b"blob " + str(len(raw)).encode("ascii") + b"\0"
    return hashlib.sha1(header + raw).hexdigest()


def load_protocol(root: Path = ROOT) -> dict[str, Any]:
    raw = (root / PROTOCOL_PATH.relative_to(ROOT)).read_bytes()
    need(git_blob_sha(raw) == PROTOCOL_BLOB, "frozen Phase5CO protocol blob changed")
    protocol = json.loads(raw.decode("utf-8", "strict"))
    need(protocol.get("schema_version") == 1
         and protocol.get("status") == "PHASE5CO_IRONBEE_SECURITY_SOURCE_ROSTER_FROZEN",
         "unexpected Phase5CO protocol identity")
    dataset = protocol.get("dataset")
    need(isinstance(dataset, dict)
         and dataset.get("repository") == DATASET_REPOSITORY
         and dataset.get("commit") == DATASET_COMMIT
         and dataset.get("repository_license") == "MIT",
         "dataset identity or license changed")
    selection = protocol.get("selection")
    need(isinstance(selection, dict)
         and selection.get("source_pr_count") == 7
         and selection.get("source_repository_count") == 5
         and selection.get("security_gold_comment_count") == 11,
         "frozen Phase5CO selection contract changed")
    identities = selection.get("source_identities")
    runs = selection.get("candidate_runs")
    need(isinstance(identities, list) and len(identities) == 7,
         "frozen source identity roster changed")
    need(isinstance(runs, list) and len(runs) == 7,
         "frozen candidate run roster changed")
    pr_ids = [row.get("pr_id") for row in identities if isinstance(row, dict)]
    need(len(pr_ids) == 7 and len(set(pr_ids)) == 7,
         "source PR identities are not unique")
    need({row.get("pr_id") for row in runs if isinstance(row, dict)} == set(pr_ids),
         "candidate runs do not cover the frozen source roster")
    need(all(re.fullmatch(r"[0-9a-f]{16}", row.get("prompt_sha", "")) for row in runs),
         "each candidate run must pin its own 16-character prompt SHA")
    need(protocol.get("candidate_inference_performed") is False
         and protocol.get("paid_calls_permitted") is False,
         "Phase5CO must remain read-only and unpaid")
    return protocol


def fetch_pinned(path: str, expected_blob: str, max_bytes: int = MAX_BLOB_BYTES) -> bytes:
    need(path and not path.startswith("/") and ".." not in Path(path).parts,
         "unapproved external source path")
    url = RAW_BASE + path
    request = Request(url, headers={
        "Accept": "application/octet-stream",
        "User-Agent": "FALSUM-Phase5CO-ReadOnly-Ingestion/1.0",
    })
    try:
        with urlopen(request, timeout=30) as response:
            need(response.status == 200 and response.geturl() == url,
                 "pinned source unavailable or redirected")
            raw = response.read(max_bytes + 1)
    except (HTTPError, URLError, TimeoutError) as exc:
        raise IronBeeIngestionError(f"pinned source fetch failed: {path}") from exc
    need(0 < len(raw) <= max_bytes, f"pinned source exceeds byte cap: {path}")
    need(git_blob_sha(raw) == expected_blob, f"Git blob identity mismatch: {path}")
    return raw


def parse_csv(raw: bytes, required_columns: set[str], label: str) -> list[dict[str, str]]:
    try:
        text = raw.decode("utf-8", "strict")
        rows = list(csv.DictReader(io.StringIO(text, newline="")))
    except (UnicodeDecodeError, csv.Error) as exc:
        raise IronBeeIngestionError(f"malformed UTF-8 CSV: {label}") from exc
    need(bool(rows), f"empty CSV: {label}")
    need(required_columns.issubset(set(rows[0])), f"CSV columns missing: {label}")
    return rows


def normalize_candidate(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _candidate_index(candidate: str, findings: list[dict[str, Any]], label: str) -> int:
    needle = normalize_candidate(candidate)
    matches = [
        index for index, finding in enumerate(findings)
        if normalize_candidate(
            str(finding.get("title", "")) + "\n\n" + str(finding.get("body", ""))
        ) == needle
    ]
    need(len(matches) == 1, f"{label}: judge candidate does not map uniquely to raw response")
    return matches[0]


def verify_response_findings(
    response_text: str,
    normalized_findings: list[dict[str, Any]],
    label: str,
) -> dict[str, Any]:
    try:
        response = json.loads(response_text)
    except json.JSONDecodeError as exc:
        raise IronBeeIngestionError(f"{label}: raw response is not valid JSON") from exc
    need(isinstance(response, dict)
         and isinstance(response.get("findings"), list),
         f"{label}: raw response findings are missing")
    raw_findings = response["findings"]
    need(len(raw_findings) == len(normalized_findings),
         f"{label}: raw and normalized finding counts diverge")
    for index, (raw, normalized) in enumerate(zip(raw_findings, normalized_findings)):
        need(isinstance(raw, dict) and isinstance(normalized, dict),
             f"{label}: malformed raw or normalized finding")
        need(normalized.get("index") == index,
             f"{label}: normalized finding index is not deterministic")
        stripped = {key: value for key, value in normalized.items() if key != "index"}
        need(stripped == raw,
             f"{label}: raw response and normalized finding content diverge")
    return response


def _gold_id_for_text(
    text: str,
    rows_by_pr: dict[str, dict[str, dict[str, str]]],
    pr_id: str,
    label: str,
) -> str:
    row = rows_by_pr.get(pr_id, {}).get(text)
    need(row is not None, f"{label}: judge reference is absent from pinned human-checked golds")
    return row["golden"]


def _fetch_metadata(protocol: dict[str, Any], fetcher: Callable[..., bytes]) -> dict[str, bytes]:
    dataset = protocol["dataset"]
    return {
        "license": fetcher("LICENSE", dataset["license_blob"]),
        "readme": fetcher("README.md", dataset["readme_blob"]),
        "manifest": fetcher(dataset["manifest"]["path"], dataset["manifest"]["blob"]),
        "goldens": fetcher(dataset["goldens"]["path"], dataset["goldens"]["blob"]),
        "pr_metadata": fetcher(dataset["pr_metadata"]["path"], dataset["pr_metadata"]["blob"]),
        "report": fetcher(dataset["published_full_report"]["path"], dataset["published_full_report"]["blob"]),
        "martian_commit": fetcher(
            dataset["martian_source_commit_file"],
            dataset["martian_source_commit_file_blob"],
        ),
    }


def run_ingestion(
    protocol: dict[str, Any],
    fetcher: Callable[..., bytes] = fetch_pinned,
) -> dict[str, Any]:
    selection = protocol["selection"]
    metadata = _fetch_metadata(protocol, fetcher)

    need(metadata["license"].startswith(b"MIT License"),
         "pinned benchmark repository no longer presents the expected MIT license")
    readme = metadata["readme"].decode("utf-8", "strict")
    need("173 human-checked golden comments" in readme
         and "Every review ran three times" in readme,
         "benchmark methodology description changed")
    report_text = metadata["report"].decode("utf-8", "strict")
    need("claude-sonnet-5.5 | low" in report_text and "64.4" in report_text,
         "published model-selection report changed")
    need(metadata["martian_commit"].decode("ascii", "strict").strip()
         == protocol["dataset"]["martian_source_commit"],
         "underlying Martian dataset commit changed")

    manifest = json.loads(metadata["manifest"].decode("utf-8", "strict"))
    need(isinstance(manifest, list), "pinned PR manifest is not a list")
    manifest_by_id = {row.get("id"): row for row in manifest if isinstance(row, dict)}
    need(len(manifest_by_id) == 50, "pinned full-set manifest no longer contains 50 PRs")

    gold_rows = parse_csv(
        metadata["goldens"], {"golden", "pr", "severity", "category", "text"}, "goldens.csv"
    )
    selected_ids = {row["pr_id"] for row in selection["source_identities"]}
    security_rows = [
        row for row in gold_rows
        if row["category"] == "security" and row["pr"] in selected_ids
    ]
    security_ids = sorted(row["golden"] for row in security_rows)
    need(security_ids == sorted(selection["security_gold_ids"]),
         "security-category gold roster differs from frozen IDs")
    need(len(security_rows) == 11, "security-category gold count differs from frozen protocol")

    pr_rows = parse_csv(
        metadata["pr_metadata"], {"pr", "golden_url", "source_repo"}, "prs.csv"
    )
    pr_metadata_by_id = {row["pr"]: row for row in pr_rows}
    gold_text_by_pr: dict[str, dict[str, dict[str, str]]] = {}
    for row in gold_rows:
        pr_map = gold_text_by_pr.setdefault(row["pr"], {})
        need(row["text"] not in pr_map, "duplicate golden text within one PR is ambiguous")
        pr_map[row["text"]] = row

    manifest_by_source: dict[str, dict[str, Any]] = {}
    for identity in selection["source_identities"]:
        pr_id = identity["pr_id"]
        manifest_row = manifest_by_id.get(pr_id)
        need(manifest_row is not None, f"source PR missing from pinned manifest: {pr_id}")
        need(manifest_row.get("golden_url") == identity["golden_url"]
             and manifest_row.get("fork_pr_url") == identity["mirror_pr_url"],
             f"source URL identity mismatch: {pr_id}")
        pr_meta = pr_metadata_by_id.get(pr_id)
        need(pr_meta is not None and pr_meta.get("golden_url") == identity["golden_url"],
             f"source metadata URL mismatch: {pr_id}")
        manifest_by_source[pr_id] = manifest_row

    run_records: dict[str, dict[str, Any]] = {}
    run_blob_records: list[dict[str, str]] = []
    candidate_findings_total = 0
    candidate_security_findings_total = 0
    for source in selection["candidate_runs"]:
        pr_id = source["pr_id"]
        raw = fetcher(source["path"], source["blob"])
        run = json.loads(raw.decode("utf-8", "strict"))
        config = selection["candidate_config"]
        need(run.get("status") == "ok"
             and run.get("model_id") == config["model_id"]
             and run.get("tier") == config["tier"]
             and run.get("repeat") == config["repeat"]
             and run.get("pr_id") == pr_id
             and run.get("prompt", {}).get("sha") == source["prompt_sha"],
             f"candidate trace envelope mismatch: {pr_id}")
        need(run.get("run_id") == f'{config["model_id"]}__{config["tier"]}__{pr_id}__r{config["repeat"]}',
             f"candidate run ID mismatch: {pr_id}")
        findings = run.get("findings")
        need(isinstance(findings, list), f"candidate findings missing: {pr_id}")
        for finding in findings:
            need(isinstance(finding, dict)
                 and isinstance(finding.get("file"), str)
                 and isinstance(finding.get("line"), int)
                 and isinstance(finding.get("category"), str)
                 and isinstance(finding.get("title"), str)
                 and isinstance(finding.get("body"), str),
                 f"malformed candidate finding: {pr_id}")
        response_text = run.get("response_text")
        need(isinstance(response_text, str), f"raw response text missing: {pr_id}")
        verify_response_findings(response_text, findings, pr_id)
        run_records[pr_id] = run
        candidate_findings_total += len(findings)
        candidate_security_findings_total += sum(
            1 for finding in findings if finding.get("category") == "security"
        )
        run_blob_records.append({"pr_id": pr_id, "path": source["path"], "blob": source["blob"]})

    judge_source = selection["judge_result"]
    judge_raw = fetcher(judge_source["path"], judge_source["blob"])
    judge = json.loads(judge_raw.decode("utf-8", "strict"))
    config = selection["candidate_config"]
    need(judge.get("tool") == f'{config["model_id"]}__{config["tier"]}__r{config["repeat"]}',
         "judge result is not bound to the frozen candidate configuration")
    expected_judges = selection["judge_panel"]
    actual_judges = [row.get("id") for row in judge.get("judges", [])]
    need(actual_judges == expected_judges, "three-judge panel identity changed")

    panel_security_tp_ids: set[str] = set()
    panel_security_fn_ids: set[str] = set()
    category_only_matched_security_ids: set[str] = set()
    panel_security_tp_candidate_keys: set[tuple[str, int]] = set()
    category_only_tp_candidate_keys: set[tuple[str, int]] = set()
    category_only_fp_candidate_keys: set[tuple[str, int]] = set()
    category_mismatch_tp_ids: set[str] = set()
    vote_distribution: dict[str, int] = {}
    per_pr: list[dict[str, Any]] = []
    all_gold_text_by_pr = gold_text_by_pr

    for identity in selection["source_identities"]:
        pr_id = identity["pr_id"]
        run = run_records[pr_id]
        findings = run["findings"]
        voted = judge.get("voted", {}).get(identity["golden_url"])
        need(isinstance(voted, dict) and voted.get("repo_name") == pr_id
             and voted.get("incomplete") is False,
             f"judge result missing or incomplete for {pr_id}")

        pr_security_gold_ids = {
            row["golden"] for row in security_rows if row["pr"] == pr_id
        }
        local_tp_security: set[str] = set()
        local_fn_security: set[str] = set()
        local_all_tp_gold_ids: set[str] = set()
        local_all_fn_gold_ids: set[str] = set()
        local_tp_candidate_keys: set[tuple[str, int]] = set()
        local_all_tp_candidate_keys: set[tuple[str, int]] = set()
        local_fp_candidate_keys: set[tuple[str, int]] = set()
        local_category_only_gold_ids: set[str] = set()
        local_category_mismatch: set[str] = set()
        local_vote_counts: list[int] = []

        for item in voted.get("true_positives", []):
            gold_text = item.get("golden_comment", "")
            gold_id = _gold_id_for_text(
                gold_text, all_gold_text_by_pr, pr_id, "true positive"
            )
            gold_row = all_gold_text_by_pr[pr_id][gold_text]
            need(item.get("category") == gold_row["category"]
                 and item.get("severity") == gold_row["severity"],
                 f"true-positive reference metadata mismatch: {pr_id}")
            need(len(item.get("judges_yes", [])) >= 2
                 and set(item.get("judges_yes", [])).issubset(set(expected_judges)),
                 f"true-positive panel vote is not a valid majority: {pr_id}")
            local_all_tp_gold_ids.add(gold_id)
            candidate_index = _candidate_index(
                item.get("matched_candidate", ""), findings, "true positive"
            )
            local_all_tp_candidate_keys.add((pr_id, candidate_index))
            if item.get("category") == "security":
                local_tp_security.add(gold_id)
                local_tp_candidate_keys.add((pr_id, candidate_index))
                local_vote_counts.append(len(item.get("judges_yes", [])))
                if findings[candidate_index].get("category") == "security":
                    local_category_only_gold_ids.add(gold_id)
                    category_only_tp_candidate_keys.add((pr_id, candidate_index))
                else:
                    local_category_mismatch.add(gold_id)

        for item in voted.get("false_negatives", []):
            gold_text = item.get("golden_comment", "")
            gold_id = _gold_id_for_text(
                gold_text, all_gold_text_by_pr, pr_id, "false negative"
            )
            gold_row = all_gold_text_by_pr[pr_id][gold_text]
            need(item.get("category") == gold_row["category"]
                 and item.get("severity") == gold_row["severity"],
                 f"false-negative reference metadata mismatch: {pr_id}")
            need(set(item.get("judges_yes", [])).issubset(set(expected_judges)),
                 f"false-negative panel votes contain an unknown judge: {pr_id}")
            local_all_fn_gold_ids.add(gold_id)
            if item.get("category") == "security":
                local_fn_security.add(gold_id)

        for item in voted.get("false_positives", []):
            candidate_index = _candidate_index(item.get("candidate", ""), findings, "false positive")
            need(len(item.get("judges_fp", [])) >= 2
                 and set(item.get("judges_fp", [])).issubset(set(expected_judges)),
                 f"false-positive panel vote is not a valid majority: {pr_id}")
            local_fp_candidate_keys.add((pr_id, candidate_index))

        expected_all_gold_ids = {
            row["golden"] for row in gold_rows if row["pr"] == pr_id
        }
        need(local_all_tp_gold_ids.isdisjoint(local_all_fn_gold_ids)
             and local_all_tp_gold_ids | local_all_fn_gold_ids == expected_all_gold_ids,
             f"judge result does not partition every pinned gold exactly once: {pr_id}")
        need(voted.get("total_golden") == len(expected_all_gold_ids)
             and isinstance(voted.get("total_candidates"), int),
             f"judge totals do not match pinned PR data: {pr_id}")
        need(local_all_tp_candidate_keys.isdisjoint(local_fp_candidate_keys),
             f"candidate is both panel TP and FP: {pr_id}")
        need(local_tp_security.isdisjoint(local_fn_security),
             f"security gold appears as both TP and FN: {pr_id}")
        need(local_tp_security | local_fn_security <= pr_security_gold_ids,
             f"judge security references escape frozen gold roster: {pr_id}")

        panel_security_tp_ids.update(local_tp_security)
        panel_security_fn_ids.update(local_fn_security)
        panel_security_tp_candidate_keys.update(local_tp_candidate_keys)
        category_only_matched_security_ids.update(local_category_only_gold_ids)
        category_mismatch_tp_ids.update(local_category_mismatch)
        for count in local_vote_counts:
            vote_distribution[str(count)] = vote_distribution.get(str(count), 0) + 1

        security_candidates = [
            (index, finding) for index, finding in enumerate(findings)
            if finding.get("category") == "security"
        ]
        local_category_security_indices = {index for index, _ in security_candidates}
        local_security_tp_indices = {
            index for repo_id, index in local_tp_candidate_keys if repo_id == pr_id
        }
        local_category_only_fp_indices = local_category_security_indices - local_security_tp_indices
        category_only_fp_count = len(local_category_only_fp_indices)
        category_only_fp_candidate_keys.update(
            (pr_id, index) for index in local_category_only_fp_indices
        )
        category_only_tp_count = len(
            local_category_security_indices & local_security_tp_indices
        )
        per_pr.append({
            "pr_id": pr_id,
            "security_gold_count": len(pr_security_gold_ids),
            "candidate_finding_count": len(findings),
            "panel_deduplicated_candidate_count": voted["total_candidates"],
            "panel_total_gold_count": voted["total_golden"],
            "panel_total_true_positive_count": voted["tp"],
            "panel_total_false_positive_count": voted["fp"],
            "panel_total_false_negative_count": voted["fn"],
            "candidate_security_category_count": len(security_candidates),
            "panel_security_gold_matches": len(local_tp_security),
            "panel_security_gold_unmatched": len(local_fn_security),
            "panel_security_candidate_false_positives": category_only_fp_count,
            "category_only_security_candidate_true_positives": category_only_tp_count,
            "category_only_security_candidate_false_positives": category_only_fp_count,
            "category_only_security_gold_coverage": len(local_category_only_gold_ids),
            "category_mismatch_security_gold_matches": len(local_category_mismatch),
        })

    need(panel_security_tp_ids.isdisjoint(panel_security_fn_ids),
         "security gold appears in both panel TP and FN totals")
    need(panel_security_tp_ids | panel_security_fn_ids == set(selection["security_gold_ids"]),
         "three-judge panel does not account for every frozen security gold")

    source_repositories = {
        identity["repo"] for identity in selection["source_identities"]
    }
    category_only_unmatched = set(selection["security_gold_ids"]) - category_only_matched_security_ids
    return {
        "status": "INGESTION_VERIFIED",
        "audited_at_utc": datetime.now(timezone.utc).isoformat(),
        "dataset_repository": DATASET_REPOSITORY,
        "dataset_commit": DATASET_COMMIT,
        "dataset_license": "MIT",
        "source_pr_count": len(selection["source_identities"]),
        "source_repository_count": len(source_repositories),
        "security_gold_comment_count": len(security_rows),
        "candidate_model": selection["candidate_config"],
        "candidate_run_count": len(run_records),
        "candidate_finding_count": candidate_findings_total,
        "candidate_security_category_finding_count": candidate_security_findings_total,
        "judge_panel": actual_judges,
        "panel_security_gold_matches": len(panel_security_tp_ids),
        "panel_security_gold_unmatched": len(panel_security_fn_ids),
        "panel_security_category_false_positive_candidates": len(category_only_fp_candidate_keys),
        "panel_security_matched_candidate_count": len(panel_security_tp_candidate_keys),
        "panel_security_gold_coverage": f"{len(panel_security_tp_ids)}/{len(security_rows)}",
        "category_only_security_gold_coverage": f"{len(category_only_matched_security_ids)}/{len(security_rows)}",
        "category_only_security_gold_unmatched": len(category_only_unmatched),
        "category_only_security_candidate_true_positives": len(category_only_tp_candidate_keys),
        "category_only_security_candidate_false_positives": len(category_only_fp_candidate_keys),
        "category_mismatch_security_gold_matches": len(category_mismatch_tp_ids),
        "panel_vote_distribution": vote_distribution,
        "per_pr": per_pr,
        "verified_candidate_run_blobs": run_blob_records,
        "verified_judge_blob": {"path": judge_source["path"], "blob": judge_source["blob"]},
        "raw_candidate_response_bodies_published": False,
        "source_code_published": False,
        "falsum_accuracy_evaluated": False,
        "limits": [
            "The candidate-to-reference matches are decided by the benchmark's three-model judge panel, not independent human adjudication.",
            "Only one candidate model configuration and repeat 1 are ingested; repeat variance and model-to-model comparison are not measured here.",
            "The selected model was ranked on the full benchmark that includes these PRs; this is not a blind model-selection holdout.",
            "The security category is used literally. All eleven category rows remain included; possible label-scope issues are not post-hoc removed.",
            "This ingestion does not establish FALSUM accuracy, human AppSec accuracy, complete security coverage, Anjoman pool acceptance, or Telegraph ranking use.",
            "Underlying PR source code remains under each source project's license and is not copied into this repository.",
        ],
    }


def run_source_audit(
    protocol: dict[str, Any],
    token: str,
    exclude_issue_number: int = 0,
    repo_dir: Path = ROOT,
) -> dict[str, Any]:
    need(bool(token.strip()), "GITHUB_TOKEN is required for the source-identity audit")
    source = protocol["source_disjointness"]
    identities = protocol["selection"]["source_identities"]
    history = scan_git_history(
        identities,
        cutoff_sha=source["history_cutoff_commit"],
        repo_dir=repo_dir,
        max_blob_bytes=MAX_HISTORY_BLOB_BYTES,
    )
    queries = build_queries({"selection": {"source_identities": identities}})
    results: list[dict[str, Any]] = []
    incomplete = False
    issue_hits = 0
    excluded_self_hits = 0
    for index, query in enumerate(queries):
        payload = github_get_json("/search/issues", token, query=query["query"])
        count = payload.get("total_count")
        items = payload.get("items")
        partial = payload.get("incomplete_results")
        need(isinstance(count, int) and count >= 0
             and isinstance(items, list) and isinstance(partial, bool),
             "GitHub issue search returned an incomplete response")
        self_hits = [
            item for item in items
            if exclude_issue_number and item.get("number") == exclude_issue_number
        ]
        excluded_self_hits += len(self_hits)
        filtered = [item for item in items if item not in self_hits]
        effective_count = max(0, count - len(self_hits))
        truncated = count > len(items)
        incomplete = incomplete or partial or truncated
        issue_hits += effective_count
        results.append({
            "source": query["source"],
            "raw_total_count": count,
            "excluded_current_carrier_pr_hits": len(self_hits),
            "effective_total_count": effective_count,
            "incomplete_results": partial,
            "truncated": truncated,
            "items": [
                {
                    "number": item.get("number"),
                    "title": item.get("title"),
                    "html_url": item.get("html_url"),
                    "is_pull_request": "pull_request" in item,
                }
                for item in filtered
            ],
        })
        if index + 1 < len(queries):
            time.sleep(2.5)
    if incomplete:
        status = "INCOMPLETE_SEARCH"
    elif history["match_count"] or issue_hits:
        status = "MATCHES_REQUIRE_MANUAL_CLASSIFICATION"
    else:
        status = "NO_EXACT_MATCHES_IN_SCANNED_PRE_ROSTER_HISTORY_OR_SEARCHABLE_ISSUES"
    return {
        "status": status,
        "history_cutoff_commit": source["history_cutoff_commit"],
        "history_scan": history,
        "issue_query_count": len(queries),
        "issue_search_hit_count_excluding_current_pr": issue_hits,
        "excluded_current_carrier_pr_hits": excluded_self_hits,
        "source_results": results,
        "complete_source_identity_proof": False,
        "limits": [
            "Git history covers objects reachable from the exact pre-roster main commit, including deleted files in that ancestry; non-ancestor branches and unmerged PR refs are excluded.",
            "Only UTF-8 text blobs up to the fixed 5,000,000-byte cap are scanned; binary, non-UTF8 and larger blobs are counted but skipped.",
            "GitHub issue search covers searchable issue/PR titles and bodies, not every review comment, review diff, attachment or archived artifact.",
            "Private Anjoman material, external aliases, forks and semantic similarity are not searched.",
            "The current carrier PR is excluded from issue-search results to prevent the frozen roster from self-matching.",
            "Zero exact matches are not complete proof of source independence.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--exclude-issue-number", type=int, default=0)
    args = parser.parse_args()
    protocol = load_protocol()
    ingestion = run_ingestion(protocol)
    exclude_issue_number = args.exclude_issue_number or protocol["source_disjointness"].get("carrier_pr_number", 0)
    source_audit = run_source_audit(
        protocol,
        os.environ.get("GITHUB_TOKEN", ""),
        exclude_issue_number=exclude_issue_number,
    )
    report = {
        "status": (
            "INGESTION_VERIFIED_SOURCE_AUDIT_INCOMPLETE"
            if source_audit["status"] == "INCOMPLETE_SEARCH"
            else "INGESTION_VERIFIED_MATCHES_REQUIRE_CLASSIFICATION"
            if source_audit["status"] == "MATCHES_REQUIRE_MANUAL_CLASSIFICATION"
            else "INGESTION_VERIFIED_NO_EXACT_IDENTITIES_IN_SCANNED_SCOPE"
        ),
        "ingestion": ingestion,
        "source_disjointness": source_audit,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "status": report["status"],
        "source_pr_count": ingestion["source_pr_count"],
        "security_gold_comment_count": ingestion["security_gold_comment_count"],
        "candidate_finding_count": ingestion["candidate_finding_count"],
        "candidate_security_category_finding_count": ingestion["candidate_security_category_finding_count"],
        "panel_security_gold_coverage": ingestion["panel_security_gold_coverage"],
        "category_only_security_gold_coverage": ingestion["category_only_security_gold_coverage"],
        "category_mismatch_security_gold_matches": ingestion["category_mismatch_security_gold_matches"],
        "history_identity_matches": source_audit["history_scan"]["match_count"],
        "issue_search_hits": source_audit["issue_search_hit_count_excluding_current_pr"],
        "complete_source_identity_proof": source_audit["complete_source_identity_proof"],
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
