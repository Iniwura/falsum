"""Phase 5CQ: exploratory FALSUM transfer on compact IronBee source contexts.

The original IronBee prompts are larger than the official 512-token node cap.
This runner therefore freezes a separate local-context task. It scores the same
candidate finding and exact source excerpt with FALSUM and a BM25 baseline.
The published three-judge panel is a panel-relative reference, not human gold.
Raw prompts, candidate bodies and source code are never written to the report.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .model_eval import ModernBertAdapterScorer, adapter_artifact_manifest, render
from .phase5co_ironbee_security_ingestion import (
    ROOT,
    _candidate_index,
    fetch_pinned,
    git_blob_sha,
    load_protocol as load_phase5co_protocol,
    normalize_candidate,
    parse_csv,
    run_ingestion,
)
from .phase5cp_ironbee_prompt_reconstruction import (
    github_json,
    load_protocol as load_phase5cp_protocol,
    run_audit as run_prompt_audit,
)

PROTOCOL_PATH = ROOT / "data/phase5cq-ironbee-panel-relative-transfer-protocol.json"
PROTOCOL_BLOB = "2d296a185ca355c2c20046b41a431a7d5f7997cb"
STATUS = "PHASE5CQ_RESEARCH_ONLY_PANEL_RELATIVE_LOCAL_CONTEXT_TRANSFER"
STOPWORDS = {
    "about", "above", "after", "again", "against", "all", "also", "among",
    "and", "any", "are", "around", "as", "at", "back", "be", "because",
    "been", "before", "being", "below", "between", "both", "but", "by",
    "can", "could", "did", "do", "does", "doing", "down", "during", "each",
    "either", "else", "few", "for", "from", "further", "get", "got", "had",
    "has", "have", "having", "he", "her", "here", "hers", "him", "his",
    "how", "however", "if", "in", "into", "is", "it", "its", "itself",
    "just", "may", "might", "more", "most", "much", "must", "my", "near",
    "no", "nor", "not", "now", "of", "off", "on", "once", "one", "only",
    "or", "other", "our", "out", "over", "own", "per", "same", "she",
    "should", "since", "so", "some", "such", "than", "that", "the", "their",
    "them", "then", "there", "these", "they", "this", "those", "through",
    "to", "too", "under", "until", "up", "use", "used", "using", "very",
    "was", "we", "were", "what", "when", "where", "which", "while", "who",
    "why", "will", "with", "within", "would", "you", "your",
}


class TransferError(RuntimeError):
    """A pinned source, adapter, or scoring invariant failed."""


def need(condition: bool, message: str) -> None:
    if not condition:
        raise TransferError(message)


def load_protocol() -> dict[str, Any]:
    raw = PROTOCOL_PATH.read_bytes()
    need(git_blob_sha(raw) == PROTOCOL_BLOB, "frozen Phase5CQ protocol blob changed")
    data = json.loads(raw.decode("utf-8", "strict"))
    need(data.get("schema_version") == 1
         and data.get("status") == "PHASE5CQ_IRONBEE_LOCAL_CONTEXT_TRANSFER_PROTOCOL_FROZEN",
         "unexpected Phase5CQ protocol identity")
    need(data.get("frozen_before_candidate_inference") is True,
         "Phase5CQ protocol was not frozen before candidate inference")
    need(data.get("freeze_base_commit") == "5cf1272da8d8d0586d07aa79d0b724d661e12bf3",
         "Phase5CQ freeze base changed")
    need(data.get("no_paid_calls") is True
         and data.get("no_network_write") is True
         and data.get("no_official_submission") is True,
         "Phase5CQ safety constraints changed")
    return data


def parse_patch_lines(patch: str) -> dict[int, tuple[str, bool]]:
    """Map new-file line numbers to (text, is_added) from a unified diff."""
    output: dict[int, tuple[str, bool]] = {}
    new_line: int | None = None
    for raw in patch.splitlines():
        if raw.startswith("@@"):
            match = re.search(r"\+(\d+)(?:,\d+)?", raw)
            need(match is not None, "malformed unified-diff hunk header")
            new_line = int(match.group(1)) - 1
        elif raw.startswith(("+++ ", "--- ", "\\")):
            continue
        elif raw.startswith("+"):
            need(new_line is not None, "addition appeared outside a diff hunk")
            new_line += 1
            output[new_line] = (raw[1:], True)
        elif raw.startswith("-"):
            need(new_line is not None, "deletion appeared outside a diff hunk")
        elif raw.startswith(" "):
            need(new_line is not None, "context appeared outside a diff hunk")
            new_line += 1
            output[new_line] = (raw[1:], False)
    return output


def source_context(patch: str, cited_line: int, before: int, after: int) -> str:
    lines = parse_patch_lines(patch)
    need(cited_line in lines, "candidate line is absent from the pinned unified diff")
    need(lines[cited_line][1], "candidate line does not point to an added source line")
    selected = [
        (number, lines[number][0])
        for number in sorted(lines)
        if cited_line - before <= number <= cited_line + after
    ]
    need(any(number == cited_line for number, _ in selected),
         "source context lost the candidate line")
    return "\n".join(f"{number}: {text}" for number, text in selected)


def _tokens(value: str) -> list[str]:
    """Deterministic code-aware lexical tokens for the BM25 baseline."""
    raw = re.findall(r"[A-Za-z_][A-Za-z0-9_]*|[A-Za-z]{2,}", value)
    result: list[str] = []
    for item in raw:
        split_camel = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", item)
        for part in re.split(r"[_\s]+", split_camel.casefold()):
            if len(part) >= 3 and part not in STOPWORDS:
                result.append(part)
    return result


def bm25_scores(records: list[dict[str, Any]], *, k1: float = 1.2, b: float = 0.75) -> list[float]:
    """BM25 query=finding, document=the exact local source excerpt."""
    documents = [_tokens(row["source_context"]) for row in records]
    queries = [_tokens(row["candidate_text"]) for row in records]
    count = len(documents)
    if not count:
        return []
    lengths = [len(doc) for doc in documents]
    average_length = sum(lengths) / count if sum(lengths) else 1.0
    document_frequency: Counter[str] = Counter()
    term_frequency = [Counter(doc) for doc in documents]
    for doc in documents:
        document_frequency.update(set(doc))
    scores: list[float] = []
    for index, query in enumerate(queries):
        tf = term_frequency[index]
        score = 0.0
        for term in set(query):
            frequency = tf.get(term, 0)
            if not frequency:
                continue
            df = document_frequency[term]
            inverse = math.log(1.0 + (count - df + 0.5) / (df + 0.5))
            denominator = frequency + k1 * (
                1.0 - b + b * lengths[index] / average_length
            )
            score += inverse * (frequency * (k1 + 1.0)) / denominator
        scores.append(float(score))
    return scores


def pairwise_metrics(records: list[dict[str, Any]], score_key: str) -> dict[str, Any]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in records:
        if row.get(score_key) is not None:
            grouped[row["pr_id"]].append(row)
    per_pr = []
    total_pairs = 0
    total_correct = 0.0
    macro_values = []
    for pr_id in sorted({row["pr_id"] for row in records}):
        group = grouped.get(pr_id, [])
        positives = [row for row in group if row["panel_security_positive"]]
        negatives = [row for row in group if not row["panel_security_positive"]]
        pairs = len(positives) * len(negatives)
        correct = 0.0
        if pairs:
            for positive in positives:
                for negative in negatives:
                    left = float(positive[score_key])
                    right = float(negative[score_key])
                    correct += 1.0 if left > right else 0.5 if left == right else 0.0
            accuracy = correct / pairs
            macro_values.append(accuracy)
            total_pairs += pairs
            total_correct += correct
        else:
            accuracy = None
        per_pr.append({
            "pr_id": pr_id,
            "positive_candidates_scored": len(positives),
            "negative_candidates_scored": len(negatives),
            "pair_count": pairs,
            "pairwise_concordance": round(accuracy, 6) if accuracy is not None else None,
        })
    return {
        "score": score_key,
        "scored_candidates": sum(len(rows) for rows in grouped.values()),
        "pair_count": total_pairs,
        "correct_pair_equivalents": round(total_correct, 6),
        "micro_pairwise_concordance": round(total_correct / total_pairs, 6) if total_pairs else None,
        "macro_pr_pairwise_concordance": round(sum(macro_values) / len(macro_values), 6) if macro_values else None,
        "per_pr": per_pr,
    }


def _sha_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _read_adapter_evidence(artifact_root: Path, adapter_dir: Path, protocol: dict[str, Any]) -> dict[str, Any]:
    adapter = protocol["adapter"]
    manifest = adapter_artifact_manifest(adapter_dir)
    need(manifest["sha256"] == adapter["adapter_manifest_sha256"],
         "downloaded LoRA adapter differs from the frozen research artifact")
    weight = next((row for row in manifest["files"]
                   if row["path"] == "adapter_model.safetensors"), None)
    need(weight is not None
         and weight["sha256"] == adapter["adapter_model_safetensors_sha256"],
         "adapter weights differ from the frozen artifact hash")
    model_root = artifact_root / "falsum-pilot-model" / "SECURITY_REVIEW_GENERAL"
    training_result = json.loads((model_root / "result.json").read_text(encoding="utf-8"))
    research_root = artifact_root / "falsum-pilot"
    quarantine = json.loads(
        (research_root / "PILOT-QUARANTINE-MANIFEST.json").read_text(encoding="utf-8")
    )
    counterfactual = json.loads(
        (research_root / "COUNTERFACTUAL-MODEL-RESULT.json").read_text(encoding="utf-8")
    )
    need(training_result.get("intent") == "SECURITY_REVIEW_GENERAL"
         and training_result.get("train_pairs") == 52
         and training_result.get("n_eval") == 6
         and training_result.get("verdict") == "PASS",
         "research model training result differs from the frozen pilot")
    need(quarantine.get("human_reviews") == 0
         and quarantine.get("network_eligible") is False
         and quarantine.get("research_only") is True
         and quarantine.get("training_authorized_for_submission") is False,
         "research-only quarantine manifest was weakened")
    need(counterfactual.get("model_training_provenance_verified") is False
         and counterfactual.get("not_network_eligible") is True,
         "counterfactual report no longer marks the model research-only")
    return {
        "adapter_manifest": manifest,
        "training_result": {
            "train_pairs": training_result["train_pairs"],
            "test_pairs": training_result["n_eval"],
            "pairwise_accuracy": training_result["pairwise_accuracy"],
            "verdict": training_result["verdict"],
        },
        "training_provenance_verified": False,
        "human_reviews": 0,
        "network_eligible": False,
        "counterfactual_context_families_correct": sum(
            1 for row in counterfactual["counterfactual_families"].values()
            if row.get("both_contexts_correct")
        ),
        "counterfactual_context_families_total": len(counterfactual["counterfactual_families"]),
        "answer_only_ablation": counterfactual["answer_only_ablation"],
    }


def build_records(
    protocol: dict[str, Any],
    co_protocol: dict[str, Any],
    token: str,
) -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, Any]]:
    ingestion = run_ingestion(co_protocol)
    cp_protocol = load_phase5cp_protocol()
    prompt_audit = run_prompt_audit(cp_protocol, token)
    need(len(prompt_audit.get("per_pr", [])) == protocol["dataset"]["source_pr_count"],
         "exact prompt reconstruction did not cover the frozen source roster")
    need(all(all(checks.values()) for row in prompt_audit["per_pr"]
             for checks in [row["checks"]]),
         "one or more exact IronBee prompts failed reconstruction")

    dataset = co_protocol["dataset"]
    selection = co_protocol["selection"]
    gold_rows = parse_csv(
        fetch_pinned(dataset["goldens"]["path"], dataset["goldens"]["blob"]),
        {"golden", "pr", "severity", "category", "text"},
        "goldens.csv",
    )
    metadata_rows = parse_csv(
        fetch_pinned(dataset["pr_metadata"]["path"], dataset["pr_metadata"]["blob"]),
        {"pr", "title", "golden_url", "source_repo", "changed_files"},
        "prs.csv",
    )
    metadata_by_pr = {row["pr"]: row for row in metadata_rows}
    runs_by_pr: dict[str, dict[str, Any]] = {}
    for spec in selection["candidate_runs"]:
        raw = fetch_pinned(spec["path"], spec["blob"])
        run = json.loads(raw.decode("utf-8", "strict"))
        runs_by_pr[run["pr_id"]] = run
    judge_spec = selection["judge_result"]
    judge = json.loads(fetch_pinned(judge_spec["path"], judge_spec["blob"]).decode("utf-8", "strict"))

    before = int(protocol["evaluation_task"]["source_context_window_before_lines"])
    after = int(protocol["evaluation_task"]["source_context_window_after_lines"])
    records: list[dict[str, Any]] = []
    per_pr = []
    security_gold_tp = 0
    security_gold_fn = 0
    line_grounded = 0

    for identity in co_protocol["selection"]["source_identities"]:
        pr_id = identity["pr_id"]
        metadata = metadata_by_pr.get(pr_id)
        run = runs_by_pr.get(pr_id)
        need(metadata is not None and run is not None,
             f"pinned metadata or candidate run missing: {pr_id}")
        mirror_match = re.fullmatch(
            r"https://github\.com/(code-review-benchmark/[A-Za-z0-9_.-]+)/pull/(\d+)",
            identity["mirror_pr_url"],
        )
        need(mirror_match is not None, f"invalid frozen source mirror URL: {pr_id}")
        mirror_repo, pr_number = mirror_match.group(1), int(mirror_match.group(2))
        pr = github_json(f"/repos/{mirror_repo}/pulls/{pr_number}", token)
        need(pr.get("base", {}).get("sha") == identity["base"]
             and pr.get("head", {}).get("sha") == identity["head"],
             f"source mirror base/head changed: {pr_id}")
        need(pr.get("title") == metadata["title"],
             f"source mirror title differs from pinned metadata: {pr_id}")
        files = github_json(
            f"/repos/{mirror_repo}/pulls/{pr_number}/files?per_page=100", token
        )
        need(isinstance(files, list)
             and len(files) == int(metadata["changed_files"])
             and len(files) < 100,
             f"source mirror file list is incomplete: {pr_id}")
        patches = {
            row.get("filename"): row.get("patch")
            for row in files
            if isinstance(row, dict) and isinstance(row.get("filename"), str)
        }

        voted = judge.get("voted", {}).get(identity["golden_url"])
        need(isinstance(voted, dict) and voted.get("incomplete") is False,
             f"published judge panel is incomplete: {pr_id}")
        findings = run["findings"]
        positive_indices: set[int] = set()
        local_gold_tp = 0
        local_gold_fn = 0
        for item in voted.get("true_positives", []):
            if item.get("category") == "security":
                need(len(item.get("judges_yes", [])) >= 2,
                     f"security reference lacks a panel majority: {pr_id}")
                index = _candidate_index(
                    item.get("matched_candidate", ""), findings, "security true positive"
                )
                positive_indices.add(index)
                local_gold_tp += 1
        for item in voted.get("false_negatives", []):
            if item.get("category") == "security":
                local_gold_fn += 1
        security_gold_tp += local_gold_tp
        security_gold_fn += local_gold_fn

        local_records = []
        for index, finding in enumerate(findings):
            path = finding["file"]
            patch = patches.get(path)
            need(isinstance(patch, str) and patch,
                 f"candidate finding has no textual changed-file patch: {pr_id}/{index}")
            context = source_context(patch, int(finding["line"]), before, after)
            line_grounded += 1
            candidate_text = "\n".join((
                str(finding.get("title", "")),
                "Category: " + str(finding.get("category", "")),
                "Severity: " + str(finding.get("severity", "")),
                str(finding.get("body", "")),
            ))
            context_document = "\n".join((
                "Repository: " + metadata["source_repo"],
                "Pull request: " + metadata["title"],
                "Changed file: " + path,
                "Candidate new-file line: " + str(finding["line"]),
                "Source excerpt:",
                context,
            ))
            prompt = "\n".join((
                "Intent: SECURITY_REVIEW_GENERAL",
                "Task: Assess whether this candidate security finding is supported by the exact local source excerpt. Do not infer behavior outside the excerpt.",
                context_document,
            ))
            record = {
                "case_id": f"{pr_id}:{index}",
                "pr_id": pr_id,
                "finding_index": index,
                "panel_security_positive": index in positive_indices,
                "candidate_category": str(finding.get("category", "")),
                "category_score": 1.0 if finding.get("category") == "security" else 0.0,
                "candidate_text": candidate_text,
                "source_context": context_document,
                "prompt": prompt,
                "answer": candidate_text,
            }
            local_records.append(record)
        local_positive = sum(1 for row in local_records if row["panel_security_positive"])
        local_negative = len(local_records) - local_positive
        category_tp = sum(
            1 for row in local_records
            if row["panel_security_positive"] and row["category_score"] == 1.0
        )
        category_fp = sum(
            1 for row in local_records
            if not row["panel_security_positive"] and row["category_score"] == 1.0
        )
        category_fn = sum(
            1 for row in local_records
            if row["panel_security_positive"] and row["category_score"] == 0.0
        )
        category_tn = sum(
            1 for row in local_records
            if not row["panel_security_positive"] and row["category_score"] == 0.0
        )
        per_pr.append({
            "pr_id": pr_id,
            "candidate_findings": len(local_records),
            "panel_positive_candidates": local_positive,
            "panel_negative_candidates": local_negative,
            "security_gold_matches": local_gold_tp,
            "security_gold_unmatched": local_gold_fn,
            "category_only_confusion": {
                "true_positive": category_tp,
                "false_positive": category_fp,
                "false_negative": category_fn,
                "true_negative": category_tn,
            },
        })
        records.extend(local_records)

    need(len(records) == protocol["panel_reference"]["expected_candidate_findings"],
         "candidate finding count differs from the frozen Phase5CQ protocol")
    positives = sum(1 for row in records if row["panel_security_positive"])
    need(positives == protocol["panel_reference"]["expected_unique_positive_candidate_findings"],
         "unique panel-positive candidate count differs from the frozen protocol")
    need(security_gold_tp == protocol["panel_reference"]["expected_security_gold_matches"]
         and security_gold_fn == protocol["panel_reference"]["expected_security_gold_unmatched"],
         "security gold panel match counts differ from the frozen protocol")
    need(line_grounded == len(records),
         "one or more candidate findings failed exact added-line grounding")
    total_confusion = {
        key: sum(row["category_only_confusion"][key] for row in per_pr)
        for key in ("true_positive", "false_positive", "false_negative", "true_negative")
    }
    need(total_confusion == protocol["panel_reference"]["category_only_confusion"],
         "literal category-only confusion matrix differs from the frozen protocol")
    need(ingestion.get("candidate_finding_count") == len(records)
         and ingestion.get("panel_security_gold_matches") == security_gold_tp
         and ingestion.get("panel_security_gold_unmatched") == security_gold_fn,
         "Phase5CO ingestion report disagrees with Phase5CQ reconstruction")
    return records, {
        "candidate_findings": len(records),
        "panel_positive_candidates": positives,
        "panel_negative_candidates": len(records) - positives,
        "security_gold_matches": security_gold_tp,
        "security_gold_unmatched": security_gold_fn,
        "category_only_confusion": total_confusion,
        "source_lines_in_added_hunks": line_grounded,
        "per_pr": per_pr,
    }, {
        "phase5co_status": ingestion["status"],
        "phase5cp_prompt_reconstruction": {
            "passed": sum(1 for row in prompt_audit["per_pr"]
                          if all(row["checks"].values())),
            "total": len(prompt_audit["per_pr"]),
            "per_pr": [
                {
                    "pr_id": row["pr_id"],
                    "prompt_sha_prefix": row["candidate_prompt_sha_prefix"],
                    "prompt_chars": row["candidate_prompt_chars"],
                    "changed_file_count": row["changed_file_count"],
                }
                for row in prompt_audit["per_pr"]
            ],
        },
    }


def run_benchmark(adapter_dir: Path, artifact_root: Path, token: str) -> dict[str, Any]:
    protocol = load_protocol()
    co_protocol = load_phase5co_protocol()
    need(git_blob_sha(
        (ROOT / "data/phase5co-ironbee-security-ingestion-protocol.json").read_bytes()
    ) == protocol["dataset"]["phase5co_protocol_blob"],
        "Phase5CO protocol blob differs from the frozen Phase5CQ reference")
    need(git_blob_sha(
        (ROOT / "data/phase5cp-ironbee-prompt-reconstruction-protocol.json").read_bytes()
    ) == protocol["dataset"]["phase5cp_protocol_blob"],
        "Phase5CP protocol blob differs from the frozen Phase5CQ reference")
    need(bool(token.strip()), "GITHUB_TOKEN is required for pinned source-mirror reads")

    adapter_evidence = _read_adapter_evidence(artifact_root, adapter_dir, protocol)
    records, sample, provenance = build_records(protocol, co_protocol, token)
    records.sort(key=lambda row: (row["pr_id"], row["finding_index"]))
    bm25 = bm25_scores(records)
    for row, score in zip(records, bm25):
        row["bm25_score"] = score
        row["falsum_score"] = None
        row["answer_only_score"] = None
        row["token_count"] = None
        row["abstention"] = None

    scorer = ModernBertAdapterScorer(str(adapter_dir), max_tokens=512)
    scored = 0
    abstained = 0
    for row in records:
        rendered = render(row["prompt"], row["answer"])
        token_count = int(scorer.tokenizer(
            rendered, add_special_tokens=True, return_tensors="pt", truncation=False
        )["input_ids"].shape[-1])
        row["token_count"] = token_count
        if token_count > 512:
            row["abstention"] = "FULL_LOCAL_CONTEXT_EXCEEDS_512_TOKEN_CAP"
            abstained += 1
        else:
            row["falsum_score"] = scorer(row["prompt"], row["answer"])
            scored += 1
        answer_rendered = render("", row["answer"])
        answer_tokens = int(scorer.tokenizer(
            answer_rendered, add_special_tokens=True, return_tensors="pt", truncation=False
        )["input_ids"].shape[-1])
        if answer_tokens <= 512:
            row["answer_only_score"] = scorer("", row["answer"])
        elif row["abstention"] is None:
            row["abstention"] = "ANSWER_ONLY_EXCEEDS_512_TOKEN_CAP"

    report_rows = [
        {
            "case_id": row["case_id"],
            "pr_id": row["pr_id"],
            "finding_index": row["finding_index"],
            "panel_security_positive": row["panel_security_positive"],
            "candidate_category": row["candidate_category"],
            "category_score": row["category_score"],
            "bm25_score": round(row["bm25_score"], 8),
            "falsum_score": round(row["falsum_score"], 8) if row["falsum_score"] is not None else None,
            "answer_only_score": round(row["answer_only_score"], 8) if row["answer_only_score"] is not None else None,
            "token_count": row["token_count"],
            "abstention": row["abstention"],
            "source_context_sha256": _sha_text(row["source_context"]),
            "evaluation_input_sha256": _sha_text(render(row["prompt"], row["answer"])),
        }
        for row in records
    ]
    ranking = {
        "verdict_only_category": pairwise_metrics(records, "category_score"),
        "context_aware_bm25": pairwise_metrics(records, "bm25_score"),
        "falsum_context": pairwise_metrics(records, "falsum_score"),
        "falsum_answer_only_ablation": pairwise_metrics(records, "answer_only_score"),
    }
    return {
        "schema_version": 1,
        "status": STATUS,
        "observed_utc": datetime.now(timezone.utc).isoformat(),
        "protocol_git_blob_sha1": PROTOCOL_BLOB,
        "dataset": protocol["dataset"],
        "source_disjointness": protocol["source_disjointness"],
        "sample": sample,
        "provenance": provenance,
        "adapter": {
            "training_run_id": protocol["adapter"]["training_run_id"],
            "training_run_attempt": protocol["adapter"]["training_run_attempt"],
            "training_artifact_id": protocol["adapter"]["training_artifact_id"],
            "adapter_manifest_sha256": adapter_evidence["adapter_manifest"]["sha256"],
            "adapter_model_safetensors_sha256": protocol["adapter"]["adapter_model_safetensors_sha256"],
            "base_model": protocol["adapter"]["base_model"],
            "training_result": adapter_evidence["training_result"],
            "training_provenance_verified": adapter_evidence["training_provenance_verified"],
            "human_reviews": adapter_evidence["human_reviews"],
            "network_eligible": adapter_evidence["network_eligible"],
            "counterfactual_context_families_correct": adapter_evidence["counterfactual_context_families_correct"],
            "counterfactual_context_families_total": adapter_evidence["counterfactual_context_families_total"],
            "answer_only_ablation": adapter_evidence["answer_only_ablation"],
        },
        "evaluation": {
            "task": protocol["evaluation_task"]["name"],
            "scope": protocol["evaluation_task"]["scope"],
            "max_tokens": protocol["adapter"]["max_tokens"],
            "scored_with_context": scored,
            "context_abstentions": abstained,
            "coverage": f"{scored}/{len(records)}",
            "false_acceptances": None,
            "false_rejections": None,
            "threshold_status": protocol["metrics"]["false_acceptance_and_false_rejection"],
            "ranking_metrics": ranking,
        },
        "panel_reference": protocol["panel_reference"],
        "baselines": protocol["baselines"],
        "per_candidate_scores": report_rows,
        "raw_candidate_response_bodies_published": False,
        "source_code_published": False,
        "full_original_prompts_published": False,
        "model_training_provenance_verified": False,
        "network_eligible": False,
        "paid_calls": 0,
        "network_writes": 0,
        "official_submission": False,
        "limits": protocol["limitations"] + [
            "A panel-relative ranking result is not independent human AppSec accuracy.",
            "The evaluator scores candidate findings only; it cannot recover findings the candidate model never generated.",
            "The score is a raw reward-model logit. No threshold was selected on this evaluation cohort.",
            "The BM25 baseline measures lexical overlap with local source context, not semantic vulnerability correctness.",
            "The local source excerpt is derived from the pinned diff and is narrower than the full reconstructed candidate prompt."
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run the frozen Phase5CQ IronBee panel-relative local-context transfer test."
    )
    parser.add_argument("--adapter", type=Path, required=True)
    parser.add_argument("--artifact-root", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    token = os.environ.get("GITHUB_TOKEN", "")
    report = run_benchmark(args.adapter, args.artifact_root, token)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "candidate_findings": report["sample"]["candidate_findings"],
        "panel_positive_candidates": report["sample"]["panel_positive_candidates"],
        "coverage": report["evaluation"]["coverage"],
        "ranking_metrics": report["evaluation"]["ranking_metrics"],
        "report_sha256": hashlib.sha256(args.out.read_bytes()).hexdigest(),
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
