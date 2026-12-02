"""Phase 5CQ: source-bound evidence gate on frozen IronBee review traces.

The runner reuses the immutable Phase5CO candidate/reference cohort and Phase5CP
exact-prompt reconstruction. It does not run a model or emit a security verdict.
"""
from __future__ import annotations

import argparse
import json
import os
import re
from collections import Counter
from pathlib import Path, PurePosixPath
from typing import Any

from . import phase5co_ironbee_security_ingestion as co
from . import phase5cp_ironbee_prompt_reconstruction as cp

ROOT = Path(__file__).resolve().parents[2]
PROTOCOL_PATH = ROOT / "data/phase5cq-ironbee-source-anchor-protocol.json"
PROTOCOL_BLOB = "c86920b94b365c2620f1400bc6c8d2bfe90077f4"
HUNK_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@", re.MULTILINE)


class SourceAnchorBenchmarkError(RuntimeError):
    """A frozen input, source identity, or comparison invariant failed."""


def need(condition: bool, message: str) -> None:
    if not condition:
        raise SourceAnchorBenchmarkError(message)


def load_protocol() -> dict[str, Any]:
    raw = PROTOCOL_PATH.read_bytes()
    need(co.git_blob_sha(raw) == PROTOCOL_BLOB, "frozen Phase5CQ protocol blob changed")
    protocol = json.loads(raw.decode("utf-8", "strict"))
    need(
        protocol.get("schema_version") == 1
        and protocol.get("status") == "PHASE5CQ_SOURCE_ANCHOR_BENCHMARK_FROZEN",
        "unexpected Phase5CQ protocol identity",
    )
    need(protocol["dataset"]["commit"] == co.DATASET_COMMIT,
         "Phase5CQ and Phase5CO dataset commits differ")
    need(protocol["expected_input_counts"] == {
        "source_prs": 7,
        "source_repositories": 5,
        "changed_files": 144,
        "security_gold_comments": 11,
        "candidate_findings": 46,
        "exact_prompt_reconstructions": 7,
    }, "frozen Phase5CQ input counts changed")
    need(protocol["source_disjointness"]["exact_repository_identity_overlap"] == 0,
         "frozen repository identity overlap changed")
    return protocol


def parse_new_hunk_ranges(patch: object) -> list[tuple[int, int]]:
    """Return inclusive 1-based new-side ranges from unified diff hunks."""
    if type(patch) is not str or not patch:
        return []
    ranges: list[tuple[int, int]] = []
    for match in HUNK_RE.finditer(patch):
        start = int(match.group(1))
        count = int(match.group(2) or "1")
        if start < 1 or count < 1:
            continue
        ranges.append((start, start + count - 1))
    return ranges


def line_in_ranges(line: int, ranges: list[tuple[int, int]]) -> bool:
    return any(start <= line <= end for start, end in ranges)


def safe_relative_path(value: object) -> str | None:
    if type(value) is not str or not value or "\\" in value:
        return None
    raw_parts = value.split("/")
    if value.startswith("/") or any(part in {"", ".", ".."} for part in raw_parts):
        return None
    path = PurePosixPath(value)
    if path.is_absolute():
        return None
    return path.as_posix()


def classify_finding_anchor(
    finding: dict[str, Any],
    changed_files: dict[str, dict[str, Any]],
    source_text_by_path: dict[str, str | None],
) -> dict[str, Any]:
    """Classify only file/line provenance; never infer semantic correctness."""
    path = safe_relative_path(finding.get("file"))
    if path is None:
        return {
            "source_line_exists": False,
            "diff_hunk_anchor": False,
            "reason": "INVALID_PATH",
        }
    file_record = changed_files.get(path)
    if file_record is None:
        return {
            "source_line_exists": False,
            "diff_hunk_anchor": False,
            "reason": "NOT_IN_CHANGED_FILE_LIST",
        }
    if file_record.get("status") == "removed":
        return {
            "source_line_exists": False,
            "diff_hunk_anchor": False,
            "reason": "REMOVED_FILE",
        }
    source_text = source_text_by_path.get(path)
    if source_text is None:
        return {
            "source_line_exists": False,
            "diff_hunk_anchor": False,
            "reason": "SOURCE_UNAVAILABLE",
        }
    line = finding.get("line")
    if type(line) is not int or line < 1:
        return {
            "source_line_exists": False,
            "diff_hunk_anchor": False,
            "reason": "INVALID_LINE",
        }
    line_count = len(source_text.splitlines())
    if line > line_count:
        return {
            "source_line_exists": False,
            "diff_hunk_anchor": False,
            "reason": "LINE_OUT_OF_RANGE",
        }
    ranges = parse_new_hunk_ranges(file_record.get("patch"))
    if not ranges:
        return {
            "source_line_exists": True,
            "diff_hunk_anchor": False,
            "reason": "NO_USABLE_DIFF_HUNK",
        }
    if not line_in_ranges(line, ranges):
        return {
            "source_line_exists": True,
            "diff_hunk_anchor": False,
            "reason": "OUTSIDE_DIFF_HUNK",
        }
    return {
        "source_line_exists": True,
        "diff_hunk_anchor": True,
        "reason": "ANCHORED_TO_CHANGED_HUNK",
    }


def _load_inputs(
    phase5co: dict[str, Any],
) -> tuple[dict[str, dict[str, Any]], dict[str, Any], dict[str, dict[str, dict[str, str]]]]:
    """Re-fetch immutable candidate/reference records after the full Phase5CO gate."""
    candidate_runs: dict[str, dict[str, Any]] = {}
    for spec in phase5co["selection"]["candidate_runs"]:
        raw = co.fetch_pinned(spec["path"], spec["blob"])
        run = json.loads(raw.decode("utf-8", "strict"))
        need(run.get("status") == "ok"
             and run.get("pr_id") == spec["pr_id"]
             and run.get("prompt", {}).get("sha") == spec["prompt_sha"],
             f"candidate trace changed after Phase5CO validation: {spec['pr_id']}")
        co.verify_response_findings(
            run.get("response_text", ""),
            run.get("findings", []),
            spec["pr_id"],
        )
        candidate_runs[spec["pr_id"]] = run

    judge_spec = phase5co["selection"]["judge_result"]
    judge_raw = co.fetch_pinned(judge_spec["path"], judge_spec["blob"])
    judge = json.loads(judge_raw.decode("utf-8", "strict"))
    expected_judges = phase5co["selection"]["judge_panel"]
    actual_judges = [row.get("id") for row in judge.get("judges", [])]
    need(actual_judges == expected_judges, "published judge panel identity changed")

    gold_spec = phase5co["dataset"]["goldens"]
    gold_raw = co.fetch_pinned(gold_spec["path"], gold_spec["blob"])
    gold_rows = co.parse_csv(
        gold_raw, {"golden", "pr", "severity", "category", "text"}, "goldens.csv"
    )
    gold_text_by_pr: dict[str, dict[str, dict[str, str]]] = {}
    for row in gold_rows:
        by_text = gold_text_by_pr.setdefault(row["pr"], {})
        need(row["text"] not in by_text, "duplicate gold text makes source mapping ambiguous")
        by_text[row["text"]] = row
    return candidate_runs, judge, gold_text_by_pr


def _panel_labels(
    phase5co: dict[str, Any],
    candidate_runs: dict[str, dict[str, Any]],
    judge: dict[str, Any],
    gold_text_by_pr: dict[str, dict[str, dict[str, str]]],
) -> dict[str, Any]:
    all_candidates: set[tuple[str, int]] = set()
    security_category_candidates: set[tuple[str, int]] = set()
    panel_security_tp: set[tuple[str, int]] = set()
    panel_nonsecurity_tp: set[tuple[str, int]] = set()
    panel_fp: set[tuple[str, int]] = set()
    security_gold_by_candidate: dict[tuple[str, int], set[str]] = {}
    panel_security_fn_gold: set[str] = set()
    panel_security_tp_gold: set[str] = set()

    for identity in phase5co["selection"]["source_identities"]:
        pr_id = identity["pr_id"]
        findings = candidate_runs[pr_id]["findings"]
        all_candidates.update((pr_id, index) for index in range(len(findings)))
        security_category_candidates.update(
            (pr_id, index) for index, finding in enumerate(findings)
            if finding.get("category") == "security"
        )
        voted = judge.get("voted", {}).get(identity["golden_url"])
        need(isinstance(voted, dict) and voted.get("incomplete") is False,
             f"published judge result missing/incomplete: {pr_id}")

        for item in voted.get("true_positives", []):
            gold_text = item.get("golden_comment", "")
            gold_id = co._gold_id_for_text(
                gold_text, gold_text_by_pr, pr_id, "Phase5CQ true positive"
            )
            gold_row = gold_text_by_pr[pr_id][gold_text]
            index = co._candidate_index(
                item.get("matched_candidate", ""), findings, "Phase5CQ true positive"
            )
            key = (pr_id, index)
            if gold_row["category"] == "security":
                panel_security_tp.add(key)
                panel_security_tp_gold.add(gold_id)
                security_gold_by_candidate.setdefault(key, set()).add(gold_id)
            else:
                panel_nonsecurity_tp.add(key)

        for item in voted.get("false_negatives", []):
            gold_text = item.get("golden_comment", "")
            gold_id = co._gold_id_for_text(
                gold_text, gold_text_by_pr, pr_id, "Phase5CQ false negative"
            )
            gold_row = gold_text_by_pr[pr_id][gold_text]
            if gold_row["category"] == "security":
                panel_security_fn_gold.add(gold_id)

        for item in voted.get("false_positives", []):
            index = co._candidate_index(
                item.get("candidate", ""), findings, "Phase5CQ false positive"
            )
            panel_fp.add((pr_id, index))

    expected_gold_ids = set(phase5co["selection"]["security_gold_ids"])
    need(panel_security_tp_gold.isdisjoint(panel_security_fn_gold),
         "published panel double-counts a security gold")
    need(panel_security_tp_gold | panel_security_fn_gold == expected_gold_ids,
         "published panel does not partition the 11 frozen security references")
    need(panel_security_tp.isdisjoint(panel_fp),
         "published panel candidate is both security TP and FP")
    need(panel_nonsecurity_tp.isdisjoint(panel_fp),
         "published panel candidate is both non-security TP and FP")
    need(panel_security_tp_gold == set().union(*security_gold_by_candidate.values()),
         "panel security gold-to-candidate mapping is inconsistent")

    security_category_nonmatch = security_category_candidates - panel_security_tp
    return {
        "all_candidates": all_candidates,
        "security_category_candidates": security_category_candidates,
        "security_category_nonmatch": security_category_nonmatch,
        "panel_security_tp": panel_security_tp,
        "panel_nonsecurity_tp": panel_nonsecurity_tp,
        "panel_fp": panel_fp,
        "security_gold_by_candidate": security_gold_by_candidate,
        "panel_security_tp_gold": panel_security_tp_gold,
        "panel_security_fn_gold": panel_security_fn_gold,
    }


def _gate_metrics(
    name: str,
    accepted: set[tuple[str, int]],
    labels: dict[str, Any],
    candidate_count: int,
) -> dict[str, Any]:
    all_candidates = labels["all_candidates"]
    need(accepted <= all_candidates, f"{name}: accepted candidate escapes frozen input set")
    abstained = all_candidates - accepted
    tp = labels["panel_security_tp"]
    nonsecurity_tp = labels["panel_nonsecurity_tp"]
    fp = labels["panel_fp"]
    gold_by_candidate = labels["security_gold_by_candidate"]

    retained_gold_ids: set[str] = set()
    for key in accepted & tp:
        retained_gold_ids.update(gold_by_candidate.get(key, set()))
    all_panel_tp_gold = labels["panel_security_tp_gold"]
    return {
        "accepted_candidates": len(accepted),
        "abstained_candidates": len(abstained),
        "coverage": f"{len(accepted)}/{candidate_count}",
        "abstention_rate": f"{len(abstained)}/{candidate_count}",
        "panel_security_tp_candidates_retained": len(accepted & tp),
        "panel_security_tp_candidates_abstained": len(abstained & tp),
        "panel_false_positive_candidates_retained": len(accepted & fp),
        "panel_false_positive_candidates_abstained": len(abstained & fp),
        "security_category_nonmatch_candidates_retained": len(
            accepted & labels["security_category_nonmatch"]
        ),
        "security_category_nonmatch_candidates_abstained": len(
            abstained & labels["security_category_nonmatch"]
        ),
        "security_reference_nonmatch_candidates_retained": len(accepted - tp),
        "security_reference_nonmatch_candidates_abstained": len(abstained - tp),
        "panel_nonsecurity_tp_candidates_retained": len(accepted & nonsecurity_tp),
        "panel_nonsecurity_tp_candidates_abstained": len(abstained & nonsecurity_tp),
        "panel_unlabelled_candidates_retained": len(
            accepted - tp - nonsecurity_tp - fp
        ),
        "panel_unlabelled_candidates_abstained": len(
            abstained - tp - nonsecurity_tp - fp
        ),
        "panel_matched_security_gold_retained": len(retained_gold_ids),
        "panel_matched_security_gold_abstained": len(all_panel_tp_gold - retained_gold_ids),
        "panel_unmatched_security_gold_by_judges": len(labels["panel_security_fn_gold"]),
        "panel_relative_false_accepts": len(accepted & fp),
        "panel_relative_false_rejects": len(abstained & tp),
        "interpretation": (
            "False accepts/rejects are relative to the published three-model panel, "
            "not independent human-ground-truth errors."
        ),
    }


def _per_pr_gate_metrics(
    pr_id: str,
    name: str,
    accepted: set[tuple[str, int]],
    labels: dict[str, Any],
) -> dict[str, Any]:
    local_candidates = {
        key for key in labels["all_candidates"] if key[0] == pr_id
    }
    local_tp = labels["panel_security_tp"] & local_candidates
    local_nonsecurity_tp = labels["panel_nonsecurity_tp"] & local_candidates
    local_fp = labels["panel_fp"] & local_candidates
    local_security_category_nonmatch = (
        labels["security_category_nonmatch"] & local_candidates
    )
    local_gold_by_candidate = {
        key: labels["security_gold_by_candidate"][key]
        for key in local_tp
    }
    local_tp_gold = set().union(*local_gold_by_candidate.values()) if local_gold_by_candidate else set()
    local_fn_gold = {
        gold_id for gold_id in labels["panel_security_fn_gold"]
        if gold_id.rsplit("#", 1)[0] == pr_id
    }
    local_labels = {
        "all_candidates": local_candidates,
        "panel_security_tp": local_tp,
        "panel_nonsecurity_tp": local_nonsecurity_tp,
        "panel_fp": local_fp,
        "security_category_nonmatch": local_security_category_nonmatch,
        "security_gold_by_candidate": local_gold_by_candidate,
        "panel_security_tp_gold": local_tp_gold,
        "panel_security_fn_gold": local_fn_gold,
    }
    return _gate_metrics(
        name, accepted & local_candidates, local_labels, len(local_candidates)
    )


def run_benchmark(protocol: dict[str, Any], token: str) -> dict[str, Any]:
    need(bool(token.strip()), "GITHUB_TOKEN is required for pinned source-mirror reads")
    phase5co = co.load_protocol()
    phase5cp = cp.load_protocol()
    need(co.git_blob_sha(co.PROTOCOL_PATH.read_bytes()) ==
         protocol["dataset"]["phase5co_protocol_blob"],
         "Phase5CQ Phase5CO prerequisite blob changed")
    need(co.git_blob_sha(cp.PROTOCOL_PATH.read_bytes()) ==
         protocol["dataset"]["phase5cp_protocol_blob"],
         "Phase5CQ Phase5CP prerequisite blob changed")
    need(phase5co["dataset"]["repository"] == protocol["dataset"]["repository"]
         and phase5co["dataset"]["commit"] == protocol["dataset"]["commit"]
         and phase5cp["dataset"]["commit"] == protocol["dataset"]["commit"],
         "Phase5CQ dataset identity differs from a prerequisite")
    need(phase5co["dataset"]["goldens"]["blob"] == protocol["dataset"]["goldens_blob"]
         and phase5co["selection"]["judge_result"]["blob"] == protocol["dataset"]["judge_blob"],
         "Phase5CQ gold/reference blobs differ from Phase5CO")
    candidate_config = phase5co["selection"]["candidate_config"]
    need(candidate_config.get("model_id") == protocol["dataset"]["candidate_model"]
         and candidate_config.get("tier") == protocol["dataset"]["candidate_tier"]
         and candidate_config.get("repeat") == protocol["dataset"]["candidate_repeat"],
         "candidate model configuration changed")
    frozen_runs = {row["pr_id"]: row for row in phase5co["selection"]["candidate_runs"]}
    frozen_sources = {row["pr_id"]: row for row in protocol["inclusion"]["source_identities"]}
    need(set(frozen_runs) == set(frozen_sources),
         "Phase5CQ source roster differs from Phase5CO candidate roster")
    need(len(frozen_sources) == protocol["inclusion"]["source_pr_count"] == 7
         and phase5co["selection"]["source_repository_count"] ==
         protocol["inclusion"]["source_repository_count"] == 5
         and len(phase5co["selection"]["security_gold_ids"]) ==
         protocol["inclusion"]["security_gold_comment_count"] == 11,
         "Phase5CQ frozen source/gold counts differ from Phase5CO")
    prior_repositories = set(protocol["source_disjointness"]["prior_reviewbench_repositories"])
    current_repositories = {
        row["source_repository"] for row in protocol["inclusion"]["source_identities"]
    }
    need(current_repositories == set(protocol["source_disjointness"]["current_repositories"]),
         "Phase5CQ source-disjointness repository roster differs from the frozen inclusion roster")
    need(len(current_repositories) == 5
         and not (prior_repositories & current_repositories),
         "Phase5CQ repository identities overlap the prior ReviewBench cohort")
    for identity in phase5co["selection"]["source_identities"]:
        frozen = frozen_sources[identity["pr_id"]]
        mirror = re.fullmatch(
            r"https://github\.com/([^/]+/[^/]+)/pull/(\d+)",
            identity["mirror_pr_url"],
        )
        run_spec = frozen_runs[identity["pr_id"]]
        need(mirror is not None, f"invalid Phase5CO mirror PR URL: {identity['pr_id']}")
        need(identity["repo"].removeprefix("https://github.com/") == frozen["source_repository"]
             and mirror.group(1) == frozen["mirror_repository"]
             and int(mirror.group(2)) == frozen["mirror_pr_number"]
             and identity["base"] == frozen["base"]
             and identity["head"] == frozen["head"]
             and run_spec["prompt_sha"] == frozen["prompt_sha"]
             and run_spec["path"] == frozen["candidate_path"]
             and run_spec["blob"] == frozen["candidate_blob"],
             f"Phase5CQ frozen source identity differs from Phase5CO: {identity['pr_id']}")

    # Re-run both prerequisite gates on the exact frozen inputs.
    ingestion = co.run_ingestion(phase5co)
    need(ingestion["status"] == "INGESTION_VERIFIED"
         and ingestion["source_pr_count"] == 7
         and ingestion["source_repository_count"] == 5
         and ingestion["security_gold_comment_count"] == 11
         and ingestion["candidate_finding_count"] == 46,
         "Phase5CO pinned candidate/reference ingestion did not reproduce the frozen cohort")
    prompt_audit = cp.run_audit(phase5cp, token)
    need(prompt_audit["exact_prompt_reconstruction_count"] == 7
         and prompt_audit["source_pr_count"] == 7
         and prompt_audit["source_file_count"] == 144,
         "Phase5CP did not reconstruct all seven exact prompts and 144 changed files")

    candidate_runs, judge, gold_text_by_pr = _load_inputs(phase5co)
    labels = _panel_labels(phase5co, candidate_runs, judge, gold_text_by_pr)
    identities = phase5co["selection"]["source_identities"]

    pr_metadata_spec = phase5co["dataset"]["pr_metadata"]
    metadata_raw = co.fetch_pinned(
        pr_metadata_spec["path"], pr_metadata_spec["blob"]
    )
    metadata_rows = co.parse_csv(
        metadata_raw, {"pr", "changed_files", "source_repo", "language"}, "prs.csv"
    )
    metadata_by_pr = {row["pr"]: row for row in metadata_rows}

    source_line_accepted: set[tuple[str, int]] = set()
    falsum_accepted: set[tuple[str, int]] = set()
    verdict_only_accepted: set[tuple[str, int]] = set()
    per_pr: list[dict[str, Any]] = []
    reason_counts: Counter[str] = Counter()
    changed_file_total = 0
    source_file_fetch_count = 0
    source_file_unavailable_count = 0

    for identity in identities:
        pr_id = identity["pr_id"]
        frozen_source = frozen_sources[pr_id]
        mirror_repo = frozen_source["mirror_repository"]
        pr_number = frozen_source["mirror_pr_number"]
        expected_changed_files = int(metadata_by_pr[pr_id]["changed_files"])

        pr = cp.github_json(f"/repos/{mirror_repo}/pulls/{pr_number}", token)
        need(pr.get("base", {}).get("sha") == identity["base"]
             and pr.get("head", {}).get("sha") == identity["head"],
             f"source PR base/head changed: {pr_id}")
        need(pr.get("head", {}).get("repo", {}).get("full_name") == mirror_repo,
             f"source PR mirror repository changed: {pr_id}")
        files_payload = cp.github_json(
            f"/repos/{mirror_repo}/pulls/{pr_number}/files?per_page=100", token
        )
        need(isinstance(files_payload, list)
             and pr.get("changed_files") == expected_changed_files
             and len(files_payload) == expected_changed_files
             and len(files_payload) < 100,
             f"changed-file list is incomplete or changed: {pr_id}")
        changed_file_total += len(files_payload)
        changed_files = {
            row["filename"]: row for row in files_payload
            if isinstance(row, dict) and isinstance(row.get("filename"), str)
        }
        need(len(changed_files) == len(files_payload),
             f"duplicate/invalid changed-file path: {pr_id}")

        source_text_by_path: dict[str, str | None] = {}
        for finding in candidate_runs[pr_id]["findings"]:
            path = safe_relative_path(finding.get("file"))
            if path is None or path not in changed_files:
                continue
            record = changed_files[path]
            if record.get("status") == "removed" or path in source_text_by_path:
                continue
            source_file_fetch_count += 1
            source_text_by_path[path] = cp.fetch_source_text(
                mirror_repo, identity["head"], path
            )
            if source_text_by_path[path] is None:
                source_file_unavailable_count += 1

        pr_all: set[tuple[str, int]] = set()
        pr_source_line: set[tuple[str, int]] = set()
        pr_falsum: set[tuple[str, int]] = set()
        pr_verdict: set[tuple[str, int]] = set()
        pr_reasons: Counter[str] = Counter()
        for index, finding in enumerate(candidate_runs[pr_id]["findings"]):
            key = (pr_id, index)
            pr_all.add(key)
            if finding.get("category") == "security":
                verdict_only_accepted.add(key)
                pr_verdict.add(key)
            anchor = classify_finding_anchor(
                finding, changed_files, source_text_by_path
            )
            pr_reasons[anchor["reason"]] += 1
            reason_counts[anchor["reason"]] += 1
            if anchor["source_line_exists"]:
                source_line_accepted.add(key)
                pr_source_line.add(key)
            if anchor["diff_hunk_anchor"]:
                falsum_accepted.add(key)
                pr_falsum.add(key)

        per_pr.append({
            "pr_id": pr_id,
            "source_repository": frozen_source["source_repository"],
            "changed_files": len(changed_files),
            "candidate_findings": len(pr_all),
            "source_files_fetched": len(source_text_by_path),
            "source_files_unavailable": sum(
                1 for value in source_text_by_path.values() if value is None
            ),
            "anchor_reasons": dict(sorted(pr_reasons.items())),
            "verdict_only_security_category": {
                "accepted": len(pr_verdict),
                "abstained": len(pr_all - pr_verdict),
            },
            "source_line_exists_baseline": {
                "accepted": len(pr_source_line),
                "abstained": len(pr_all - pr_source_line),
            },
            "falsum_diff_hunk_anchor": {
                "accepted": len(pr_falsum),
                "abstained": len(pr_all - pr_falsum),
            },
            "panel_relative": {
                "verdict_only": _per_pr_gate_metrics(
                    pr_id, "verdict_only", verdict_only_accepted, labels
                ),
                "source_line_exists": _per_pr_gate_metrics(
                    pr_id, "source_line_exists", source_line_accepted, labels
                ),
                "falsum_diff_hunk_anchor": _per_pr_gate_metrics(
                    pr_id, "falsum_diff_hunk_anchor", falsum_accepted, labels
                ),
            },
        })

    all_candidates = labels["all_candidates"]
    need(len(all_candidates) == 46, "candidate finding count differs from frozen 46")
    need(changed_file_total == 144, "changed-file count differs from exact Phase5CP roster")
    need(len(labels["panel_security_tp_gold"]) == 9
         and len(labels["panel_security_fn_gold"]) == 2,
         "published security judge-panel result differs from frozen 9/11 baseline")
    need(len(verdict_only_accepted) == 6,
         "verdict-only security-category baseline differs from frozen six candidates")
    need(len(verdict_only_accepted & labels["panel_security_tp"]) == 5
         and len(verdict_only_accepted - labels["panel_security_tp"]) == 1,
         "verdict-only baseline no longer reproduces the frozen 5 security matches / 1 security-category nonmatch")

    panel_fp_security = verdict_only_accepted & labels["panel_fp"]
    baseline_results = {
        "verdict_only_security_category": _gate_metrics(
            "verdict_only_security_category",
            verdict_only_accepted, labels, len(all_candidates)
        ),
        "context_aware_source_line_exists": _gate_metrics(
            "context_aware_source_line_exists",
            source_line_accepted, labels, len(all_candidates)
        ),
        "falsum_source_bound_diff_hunk": _gate_metrics(
            "falsum_source_bound_diff_hunk",
            falsum_accepted, labels, len(all_candidates)
        ),
    }
    panel_summary = {
        "judge_ids": phase5co["selection"]["judge_panel"],
        "security_gold_comments": 11,
        "security_gold_matched": len(labels["panel_security_tp_gold"]),
        "security_gold_unmatched": len(labels["panel_security_fn_gold"]),
        "security_tp_candidate_findings": len(labels["panel_security_tp"]),
        "nonsecurity_tp_candidate_findings": len(labels["panel_nonsecurity_tp"]),
        "all_panel_false_positive_candidates": len(labels["panel_fp"]),
        "security_category_candidate_findings": len(verdict_only_accepted),
        "security_category_candidates_matched_to_security_gold": len(
            verdict_only_accepted & labels["panel_security_tp"]
        ),
        "security_category_nonmatch_candidates": len(labels["security_category_nonmatch"]),
        "security_category_nonmatch_candidates_selected_by_verdict_only": len(
            verdict_only_accepted & labels["security_category_nonmatch"]
        ),
        "security_category_panel_explicit_false_positive_candidates": len(panel_fp_security),
        "is_independent_human_adjudication": False,
    }

    return {
        "status": "PHASE5CQ_SOURCE_ANCHOR_BENCHMARK_COMPLETED",
        "dataset": {
            "repository": co.DATASET_REPOSITORY,
            "commit": co.DATASET_COMMIT,
            "license": "MIT",
            "candidate_model": phase5co["selection"]["candidate_config"],
            "source_pr_count": len(identities),
            "source_repository_count": 5,
            "changed_file_count": changed_file_total,
            "candidate_finding_count": len(all_candidates),
            "security_gold_comment_count": 11,
            "exact_prompt_reconstruction_count": prompt_audit["exact_prompt_reconstruction_count"],
            "reconstructed_source_file_count": prompt_audit["source_file_count"],
            "source_file_fetch_count": source_file_fetch_count,
            "source_file_unavailable_count": source_file_unavailable_count,
        },
        "source_disjointness": protocol["source_disjointness"],
        "published_context_aware_panel": panel_summary,
        "baselines": baseline_results,
        "anchor_reason_counts": dict(sorted(reason_counts.items())),
        "per_pr": per_pr,
        "limitations": [
            "The 11 references are human-checked dataset comments, but candidate-to-reference matching is the published three-model LLM panel, not independent human AppSec adjudication.",
            "The candidate Claude Sonnet 5.5 / low configuration was selected on the full 50-PR benchmark that includes these seven cases; this is not a blind model-selection holdout.",
            "Only repeat 1 is frozen; repeat variance is not measured.",
            "The bounded historical source audit reports zero exact matches in its scanned scope, but complete source independence is not proven; private Anjoman overlap and semantic overlap remain unknown.",
            "The source-line baseline validates only exact changed-file path and line existence at the pinned head; it does not check whether the finding is semantically correct.",
            "FALSUM adds the requirement that the exact line lies in a new-side unified-diff hunk. A valid finding about unchanged context may therefore be abstained.",
            "The candidate response contains no structured source snippet. No snippet is inferred from prose and no fuzzy source matching is performed.",
            "Panel-relative false accepts/rejects are not human-ground-truth false acceptance/rejection.",
            "The gate only validates source anchoring. It never emits Secure/Insecure and does not establish exploitability.",
            "No candidate model inference, paid call, Telegraph upload, wallet/signature action, external repository write, official submission or demo publication was performed.",
        ],
        "interpretation": (
            "This is a source-disjoint-by-repository-identity, bounded retrospective component test "
            "on seven external PRs. It compares category-only, source-line existence and FALSUM "
            "changed-hunk anchoring on the same 46 published candidate findings. The published "
            "three-model panel is a semantic reference, not independent human gold. Results are "
            "descriptive and do not establish generalized accuracy or Telegraph ranking improvement."
        ),
        "raw_candidate_responses_published": False,
        "raw_source_code_published": False,
        "model_inference_performed": False,
        "paid_calls_permitted": False,
        "telegraph_upload_performed": False,
        "official_submission_performed": False,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        protocol = load_protocol()
        report = run_benchmark(protocol, os.environ.get("GITHUB_TOKEN", ""))
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(
            json.dumps(report, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        print(json.dumps({
            "status": report["status"],
            "source_pr_count": report["dataset"]["source_pr_count"],
            "candidate_finding_count": report["dataset"]["candidate_finding_count"],
            "security_gold_comment_count": report["dataset"]["security_gold_comment_count"],
            "exact_prompt_reconstruction_count": report["dataset"]["exact_prompt_reconstruction_count"],
            "baselines": report["baselines"],
            "anchor_reason_counts": report["anchor_reason_counts"],
        }, sort_keys=True))
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError,
            co.IronBeeIngestionError, cp.PromptReconstructionError,
            SourceAnchorBenchmarkError) as exc:
        print(f"FALSUM Phase5CQ rejected benchmark input: {exc}")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
