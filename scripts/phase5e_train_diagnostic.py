#!/usr/bin/env python3
"""Aggregate-only diagnostic of the frozen Phase5E training split."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from falsum import phase5e_current_adapter_data as data

PROTOCOL = ROOT / "data/phase5e-train-diagnostic-protocol.json"
COHORT = ROOT / "data/phase5e-expanded-source-disjoint-protocol.json"
BUILDER = ROOT / "src/falsum/phase5e_current_adapter_data.py"


def blob(path):
    return subprocess.check_output(
        ["git", "hash-object", str(path)], cwd=ROOT, text=True
    ).strip()


def analyze(rows):
    groups = defaultdict(list)
    strategies, statuses, specifics, padding, reference_strategy = (
        Counter(), Counter(), Counter(), Counter(), Counter()
    )
    for row in rows:
        groups[row["prompt"]].append(row)
        audit = row["claim_action_audit"]
        preferred, rejected = audit["preferred_strategy"], audit["rejected_strategy"]
        strategies[preferred] += 1
        reference_strategy[
            ("issue" if row["_reference"]["is_vulnerable"] else "no_issue") + "/" + preferred
        ] += 1
        for side, name in (("chosen", preferred), ("rejected", rejected)):
            candidate = audit["candidates"][name]
            statuses[side + "/" + candidate["status"]] += 1
            specifics[side + "/" + ("generic" if candidate["category"] == "security_issue" else "specific")] += 1
            padding[side + "/contains_filler_prefix"] += int(
                " Additional context" in row[side]
            )
    duplicates = [v for v in groups.values() if len(v) > 1]
    return {
        "rows": len(rows),
        "unique_exact_prompts": len(groups),
        "duplicate_prompt_groups": len(duplicates),
        "rows_in_duplicate_groups": sum(map(len, duplicates)),
        "duplicate_excess_rows": sum(len(v) - 1 for v in duplicates),
        "cross_repository_duplicate_groups": sum(
            len({r["source_provenance"]["repo_id"] for r in v}) > 1 for v in duplicates
        ),
        "mixed_reference_status_duplicate_groups": sum(
            len({r["_reference"]["is_vulnerable"] for r in v}) > 1 for v in duplicates
        ),
        "preferred_strategy": dict(strategies),
        "candidate_status": dict(statuses),
        "candidate_category_specificity": dict(specifics),
        "filler_prefix_counts": dict(padding),
        "reference_status_by_preferred_strategy": dict(reference_strategy),
    }


def self_test():
    def row(repo, truth):
        return {
            "prompt": "fictional repeated prompt",
            "chosen": "answer",
            "rejected": "answer Additional context",
            "source_provenance": {"repo_id": repo},
            "_reference": {"is_vulnerable": truth},
            "claim_action_audit": {
                "preferred_strategy": "dataflow", "rejected_strategy": "keyword_surface",
                "candidates": {
                    "dataflow": {"status": "no_issue", "category": "security_issue"},
                    "keyword_surface": {"status": "issue", "category": "security_issue"},
                },
            },
        }
    result = analyze([row("one", False), row("two", True)])
    assert result["duplicate_prompt_groups"] == 1
    assert result["duplicate_excess_rows"] == 1
    assert result["cross_repository_duplicate_groups"] == 1
    assert result["mixed_reference_status_duplicate_groups"] == 1
    assert result["filler_prefix_counts"]["rejected/contains_filler_prefix"] == 2
    assert result["preferred_strategy"] == {"dataflow": 2}
    assert "fictional repeated prompt" not in json.dumps(result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    self_test()
    if args.self_test:
        print("Synthetic aggregate diagnostic assertions passed")
        return
    if args.output is None:
        parser.error("--output required")
    protocol = json.loads(PROTOCOL.read_text())
    cohort = json.loads(COHORT.read_text())
    if blob(BUILDER) != protocol["builder_git_blob"] or blob(COHORT) != protocol["cohort_git_blob"]:
        raise RuntimeError("frozen source blob mismatch")
    train = cohort["split_plan"]["train"]
    other = set(cohort["split_plan"]["validation"] + cohort["split_plan"]["holdout"])
    if len(train) != 18 or len(set(train)) != 18 or set(train) & other:
        raise RuntimeError("invalid frozen training scope")
    expected = {r["id"]: r for r in cohort["repositories"] if r["id"] in train}
    truth_urls = {data._ground_truth_url(repo) for repo in train}
    source_prefixes = {
        "https://raw.githubusercontent.com/" + "/".join(
            (*data._raw_repo_parts(r["repo_url"]), r["commit_sha"])
        ) + "/" for r in expected.values()
    }
    fetch_counts = Counter()

    def fetch(url):
        if url == data.REALVULN_MANIFEST_URL:
            kind = "manifest_metadata"
        elif url in truth_urls:
            kind = "train_truth"
        elif any(url.startswith(prefix) for prefix in source_prefixes):
            kind = "train_source"
        else:
            raise RuntimeError("fetch outside frozen training allowlist")
        fetch_counts[kind] += 1
        return data._fetch(url)

    rows = data.build_rows(
        train, fetcher=fetch,
        max_findings_per_repository=cohort["cohort_summary"]["max_findings_per_repository"],
        expected_sources=expected,
        expected_ground_truth_hash=cohort["external"]["ground_truth_content_hash"],
    )
    if len(rows) != protocol["historical_train_count"]:
        raise RuntimeError("training row count drift; diagnostic not comparable")
    if {r["source_provenance"]["repo_id"] for r in rows} != set(train):
        raise RuntimeError("training repository coverage drift")
    report = {
        "classification": "TRAIN_ONLY_DIAGNOSTIC",
        "frozen_builder_blob": blob(BUILDER),
        "frozen_cohort_blob": blob(COHORT),
        "train_repositories": len(train),
        "fetch_counts": dict(fetch_counts),
        "metrics": analyze(rows),
        "validation_or_holdout_sources_fetched": False,
        "official_gate_rerun": False,
        "model_training": False,
        "package_export": False,
        "independent_gold": False,
        "performance_improvement_claimed": False,
    }
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
