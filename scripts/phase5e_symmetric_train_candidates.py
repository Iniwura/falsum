#!/usr/bin/env python3
"""Build a symmetric, train-only Phase5E candidate experiment; emit aggregate metrics only."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
from typing import Any, Iterable, Mapping

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from falsum import phase5e_current_adapter_data as data

PROTOCOL = ROOT / "data/phase5e-symmetric-train-protocol.json"
COHORT = ROOT / "data/phase5e-expanded-source-disjoint-protocol.json"
BUILDER = ROOT / "src/falsum/phase5e_current_adapter_data.py"
HISTORICAL_ROWS = 103

SINKS: tuple[tuple[str, re.Pattern[str], str], ...] = (
    ("sql_injection", re.compile(r"\b(?:execute|executemany)\s*\(", re.IGNORECASE),
     "a database execution sink is present at this source line"),
    ("command_injection", re.compile(
        r"\b(?:os\.(?:system|popen)|subprocess\.(?:run|call|popen))\s*\(|\bshell\s*=\s*True",
        re.IGNORECASE,
    ), "a process execution sink is present at this source line"),
    ("path_traversal", re.compile(
        r"\b(?:open|send_file|read_file|FileResponse)\s*\(|\.open\s*\(",
        re.IGNORECASE,
    ), "a file or path operation is present at this source line"),
    ("reflected_xss", re.compile(
        r"\b(?:mark_safe|Markup)\s*\(|innerHTML|dangerouslySetInnerHTML|\|\s*safe|\{\%\s*raw",
        re.IGNORECASE,
    ), "an unescaped or explicitly trusted output sink is present at this source line"),
    ("xxe", re.compile(
        r"\b(?:fromstring|parse|XMLParser|XMLPullParser)\s*\(|resolve_entities\s*=",
        re.IGNORECASE,
    ), "an XML parser or entity-resolution surface is present at this source line"),
)

CATEGORY_ALIASES = {
    "sql injection": "sql_injection",
    "command injection": "command_injection",
    "path traversal": "path_traversal",
    "reflected xss": "reflected_xss",
    "xss": "reflected_xss",
    "xxe": "xxe",
}


def blob(path: Path) -> str:
    return subprocess.check_output(
        ["git", "hash-object", str(path)], cwd=ROOT, text=True
    ).strip()


def normalize_category(value: Any) -> str:
    text = str(value or "").strip().casefold().replace("-", "_")
    text = CATEGORY_ALIASES.get(text, text.replace(" ", "_"))
    return text


def infer_source_anchor_detail(source: str) -> tuple[dict[str, Any] | None, str | None]:
    """Infer one category and one sink line using source text only; explain abstentions."""
    lines = source.splitlines()
    hits: list[tuple[str, list[int], str]] = []
    for category, pattern, evidence in SINKS:
        line_numbers = [
            number for number, line in enumerate(lines, start=1)
            if pattern.search(line)
        ]
        if line_numbers:
            hits.append((category, line_numbers, evidence))
    if not hits:
        return None, "no_sink_pattern"
    if len(hits) != 1:
        return None, "multiple_sink_categories"
    category, line_numbers, evidence = hits[0]
    if len(line_numbers) != 1:
        return None, "multiple_sink_lines"
    return {"category": category, "line": line_numbers[0], "evidence": evidence}, None


def infer_source_anchor(source: str) -> dict[str, Any] | None:
    return infer_source_anchor_detail(source)[0]


def render_candidate(
    verb: str, category: str, file_name: str, line: int, evidence: str
) -> str:
    if verb not in {"supports", "disputes"}:
        raise ValueError("unsupported candidate stance")
    category_label = category.replace("_", " ")
    return (
        f"Review finding: the source {verb} a potential {category_label} issue "
        f"at {file_name}:{line}. Evidence: {evidence}. "
        "Recommendation: inspect this exact source location and verify the relevant "
        "control before release. Scope: pinned source revision only; this does not "
        "establish runtime exploitability."
    )


def build_candidate_pair(
    finding: Mapping[str, Any],
    repo_id: str,
    file_name: str,
    source: str,
    inferred: Mapping[str, Any],
) -> dict[str, Any] | None:
    """Construct both hypotheses before the reference label selects preference."""
    status = finding.get("is_vulnerable")
    if type(status) is not bool:
        return None
    manual_category = normalize_category(finding.get("vulnerability_class"))
    inferred_category = str(inferred["category"])
    if manual_category != inferred_category:
        return None

    line = int(inferred["line"])
    context = data._line_context(source, line, line)
    prompt = (
        "Perform a bounded source-level security review of this pinned code context. "
        "Assess whether the source supports or disputes a potential finding. State only "
        "what the shown code demonstrates, include the source anchor, and preserve "
        "uncertainty where runtime reachability is not established.\n\n"
        f"File: {file_name}\nInferred source anchor: line {line}\nContext:\n{context}"
    )
    supports = render_candidate(
        "supports", inferred_category, file_name, line, str(inferred["evidence"])
    )
    disputes = render_candidate(
        "disputes", inferred_category, file_name, line, str(inferred["evidence"])
    )
    if len(supports) != len(disputes):
        raise RuntimeError("symmetric candidate length invariant failed")

    if status:
        chosen, rejected = supports, disputes
    else:
        chosen, rejected = disputes, supports

    return {
        "prompt": prompt,
        "chosen": chosen,
        "rejected": rejected,
        "category": inferred_category,
        "is_vulnerable": status,
        "repo_id": repo_id,
        "finding_id": str(finding.get("id", "")),
        "line": line,
    }


def exclude_duplicate_prompts(
    rows: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        groups[row["prompt"]].append(row)
    duplicate_groups = [group for group in groups.values() if len(group) > 1]
    excluded_rows = sum(len(group) for group in duplicate_groups)
    retained = [row for row in rows if len(groups[row["prompt"]]) == 1]
    return retained, {
        "duplicate_prompt_groups": len(duplicate_groups),
        "rows_in_duplicate_groups": excluded_rows,
        "duplicate_excess_rows": sum(len(group) - 1 for group in duplicate_groups),
        "excluded_duplicate_rows": excluded_rows,
    }


def balanced_subset(rows: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    by_category: dict[str, dict[bool, list[dict[str, Any]]]] = defaultdict(
        lambda: {True: [], False: []}
    )
    for row in rows:
        by_category[row["category"]][row["is_vulnerable"]].append(row)

    selected: list[dict[str, Any]] = []
    counts: dict[str, Any] = {}
    for category in sorted(by_category):
        positives = sorted(
            by_category[category][True],
            key=lambda row: (row["repo_id"], row["finding_id"]),
        )
        negatives = sorted(
            by_category[category][False],
            key=lambda row: (row["repo_id"], row["finding_id"]),
        )
        per_status = min(len(positives), len(negatives))
        selected.extend(positives[:per_status])
        selected.extend(negatives[:per_status])
        counts[category] = {
            "issue_available": len(positives),
            "no_issue_available": len(negatives),
            "selected_per_status": per_status,
            "selected_total": 2 * per_status,
        }
    selected.sort(
        key=lambda row: (
            row["category"], row["repo_id"], row["finding_id"], row["is_vulnerable"]
        )
    )
    return selected, counts


def _tie_half_probe(values: Iterable[float]) -> float | None:
    values = list(values)
    if not values:
        return None
    return round(sum(values) / len(values), 6)


def probe_summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    if not rows:
        return {
            "pair_count": 0,
            "issue_count": 0,
            "no_issue_count": 0,
            "status_only_majority_baseline": None,
            "longer_shorter_accuracy_ties_half": None,
            "category_specificity_accuracy_ties_half": None,
            "padding_accuracy_ties_half": None,
        }

    issue_count = sum(bool(row["is_vulnerable"]) for row in rows)
    no_issue_count = len(rows) - issue_count
    length_scores = []
    category_scores = []
    padding_scores = []
    for row in rows:
        chosen, rejected = row["chosen"], row["rejected"]
        if len(chosen) > len(rejected):
            length_scores.append(1.0)
        elif len(chosen) < len(rejected):
            length_scores.append(0.0)
        else:
            length_scores.append(0.5)

        category_scores.append(0.5)

        chosen_padding = "Additional context" in chosen
        rejected_padding = "Additional context" in rejected
        if chosen_padding == rejected_padding:
            padding_scores.append(0.5)
        elif chosen_padding:
            padding_scores.append(1.0)
        else:
            padding_scores.append(0.0)

    return {
        "pair_count": len(rows),
        "issue_count": issue_count,
        "no_issue_count": no_issue_count,
        "status_only_majority_baseline": round(
            max(issue_count, no_issue_count) / len(rows), 6
        ),
        "longer_shorter_accuracy_ties_half": _tie_half_probe(length_scores),
        "category_specificity_accuracy_ties_half": _tie_half_probe(category_scores),
        "padding_accuracy_ties_half": _tie_half_probe(padding_scores),
        "ties_count_half": True,
    }


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> str:
    content = "".join(
        json.dumps(
            {"prompt": row["prompt"], "chosen": row["chosen"], "rejected": row["rejected"]},
            ensure_ascii=False,
            sort_keys=True,
        ) + "\n"
        for row in rows
    )
    path.write_text(content, encoding="utf-8")
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def run_experiment(output: Path) -> dict[str, Any]:
    protocol_raw = PROTOCOL.read_bytes()
    protocol = json.loads(protocol_raw.decode("utf-8", "strict"))
    cohort = json.loads(COHORT.read_text(encoding="utf-8"))

    if protocol.get("version") != 1:
        raise RuntimeError("unsupported symmetric train protocol version")
    if blob(BUILDER) != protocol.get("original_builder_blob"):
        raise RuntimeError("original Phase5E builder blob drift")
    if blob(COHORT) != protocol.get("original_cohort_blob"):
        raise RuntimeError("frozen Phase5E cohort blob drift")

    train = cohort["split_plan"]["train"]
    validation = set(cohort["split_plan"]["validation"])
    holdout = set(cohort["split_plan"]["holdout"])
    if len(train) != 18 or len(set(train)) != 18 or set(train) & (validation | holdout):
        raise RuntimeError("frozen train repository scope is invalid")

    expected_sources = {
        item["id"]: item for item in cohort["repositories"] if item["id"] in train
    }
    if set(expected_sources) != set(train):
        raise RuntimeError("frozen training source map is incomplete")

    truth_urls = {data._ground_truth_url(repo_id) for repo_id in train}
    source_prefixes = {
        "https://raw.githubusercontent.com/" + "/".join(
            (*data._raw_repo_parts(item["repo_url"]), item["commit_sha"])
        ) + "/"
        for item in expected_sources.values()
    }
    cache: dict[str, bytes] = {}
    fetch_counts: Counter[str] = Counter()

    def fetch(url: str) -> bytes:
        if url == data.REALVULN_MANIFEST_URL:
            kind = "manifest_metadata"
        elif url in truth_urls:
            kind = "train_truth"
        elif any(url.startswith(prefix) for prefix in source_prefixes):
            kind = "train_source"
        else:
            raise RuntimeError("fetch outside frozen training-only allowlist")
        fetch_counts[kind] += 1
        raw = data._fetch(url)
        cache[url] = raw
        return raw

    historical_rows = data.build_rows(
        train,
        fetcher=fetch,
        max_findings_per_repository=int(
            cohort["cohort_summary"]["max_findings_per_repository"]
        ),
        expected_sources=expected_sources,
        expected_ground_truth_hash=cohort["external"]["ground_truth_content_hash"],
    )
    if len(historical_rows) != HISTORICAL_ROWS:
        raise RuntimeError("historical train row count drift")
    if {row["source_provenance"]["repo_id"] for row in historical_rows} != set(train):
        raise RuntimeError("historical training repository coverage drift")

    truth_by_repo: dict[str, dict[str, Any]] = {}
    for repo_id in train:
        url = data._ground_truth_url(repo_id)
        truth_by_repo[repo_id] = data._json(cache[url], url)

    candidate_rows: list[dict[str, Any]] = []
    excluded = Counter()
    manual_category_counts: dict[str, Counter[str]] = defaultdict(Counter)
    excluded_by_manual_category: dict[str, Counter[str]] = defaultdict(Counter)
    finding_maps = {
        repo_id: {
            str(item.get("id")): item for item in truth.get("findings", [])
            if isinstance(item, dict)
        }
        for repo_id, truth in truth_by_repo.items()
    }
    for historical in historical_rows:
        provenance = historical["source_provenance"]
        repo_id = str(provenance["repo_id"])
        finding_id = str(provenance["finding_id"])
        finding = finding_maps[repo_id].get(finding_id)
        if finding is None:
            raise RuntimeError("selected historical finding missing from frozen ground truth")

        file_name = finding.get("file")
        if not isinstance(file_name, str) or not file_name:
            excluded["invalid_file_path"] += 1
            continue
        path = PurePosixPath(file_name)
        if path.is_absolute() or ".." in path.parts:
            excluded["invalid_file_path"] += 1
            continue

        truth = truth_by_repo[repo_id]
        source_url = data._source_url(
            str(truth["repo_url"]), str(truth["commit_sha"]), file_name
        )
        raw_source = cache.get(source_url)
        if raw_source is None:
            raise RuntimeError("historical source file was not fetched by the frozen builder")
        source = raw_source.decode("utf-8", "strict")

        manual_category = normalize_category(finding.get("vulnerability_class"))
        status = finding.get("is_vulnerable")
        status_key = "issue" if status is True else "no_issue" if status is False else "non_boolean"
        if manual_category:
            manual_category_counts[manual_category][status_key] += 1

        inferred, abstention_reason = infer_source_anchor_detail(source)
        if inferred is None:
            reason = str(abstention_reason or "unknown_abstention")
            excluded[reason] += 1
            if manual_category:
                excluded_by_manual_category[manual_category][reason] += 1
            continue
        if type(status) is not bool:
            excluded["non_boolean_status"] += 1
            if manual_category:
                excluded_by_manual_category[manual_category]["non_boolean_status"] += 1
            continue
        if manual_category != str(inferred["category"]):
            excluded["manual_category_mismatch"] += 1
            excluded_by_manual_category[manual_category]["manual_category_mismatch"] += 1
            continue
        pair = build_candidate_pair(
            finding, repo_id, file_name, source, inferred
        )
        if pair is None:
            raise RuntimeError("eligible source finding unexpectedly failed candidate construction")
        pair["source_owner"] = str(provenance["source_owner"])
        pair["source_commit"] = str(provenance["source_commit"])
        candidate_rows.append(pair)

    retained, duplicate_metrics = exclude_duplicate_prompts(candidate_rows)
    excluded.update(duplicate_metrics)
    balanced, balanced_category_counts = balanced_subset(retained)

    output_dir = output.parent
    output_dir.mkdir(parents=True, exist_ok=True)
    full_hash = _write_jsonl(output_dir / "full-retained-train-only.jsonl", retained)
    balanced_hash = _write_jsonl(output_dir / "balanced-train-only.jsonl", balanced)

    def category_counts(rows: list[dict[str, Any]]) -> dict[str, dict[str, int]]:
        counts: dict[str, Counter[str]] = defaultdict(Counter)
        for row in rows:
            counts[row["category"]]["issue" if row["is_vulnerable"] else "no_issue"] += 1
        return {key: dict(value) for key, value in sorted(counts.items())}

    report = {
        "classification": "TRAIN_ONLY_SYMMETRIC_CANDIDATE_DIAGNOSTIC",
        "protocol_version": protocol["version"],
        "protocol_sha256": hashlib.sha256(protocol_raw).hexdigest(),
        "base_head": protocol["base_head"],
        "original_builder_blob": blob(BUILDER),
        "original_cohort_blob": blob(COHORT),
        "historical_train_rows": len(historical_rows),
        "train_repositories": len(train),
        "fetch_counts": dict(fetch_counts),
        "retained_full_set": {
            "pair_count": len(retained),
            "repository_coverage": len({row["repo_id"] for row in retained}),
            "category_status_counts": category_counts(retained),
            "probes": probe_summary(retained),
            "jsonl_sha256": full_hash,
        },
        "deterministic_per_category_balanced_subset": {
            "pair_count": len(balanced),
            "repository_coverage": len({row["repo_id"] for row in balanced}),
            "category_status_counts": category_counts(balanced),
            "category_selection": balanced_category_counts,
            "probes": probe_summary(balanced),
            "jsonl_sha256": balanced_hash,
        },
        "excluded": dict(excluded),
        "manual_category_counts_before_source_inference": {
            category: dict(counts) for category, counts in sorted(manual_category_counts.items())
        },
        "excluded_by_manual_category": {
            category: dict(counts) for category, counts in sorted(excluded_by_manual_category.items())
        },
        "validation_or_holdout_sources_fetched": False,
        "official_gate_rerun": False,
        "model_training": False,
        "package_export": False,
        "registration": False,
        "independent_gold": False,
        "performance_improvement_claimed": False,
        "raw_source_or_answer_artifact_uploaded": False,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
        stream.write("\n")
    return report


def self_test() -> None:
    sql = "def handler(req):\n    query = 'SELECT * FROM users WHERE id=' + req.args['id']\n    cursor.execute(query)\n"
    inferred = infer_source_anchor(sql)
    assert inferred == {
        "category": "sql_injection",
        "line": 3,
        "evidence": "a database execution sink is present at this source line",
    }
    assert infer_source_anchor(
        "cursor.execute(query)\nsubprocess.run(command, shell=True)\n"
    ) is None
    assert infer_source_anchor(
        "cursor.execute(first)\ncursor.execute(second)\n"
    ) is None

    finding = {
        "id": "fixture-1",
        "vulnerability_class": "sql_injection",
        "is_vulnerable": True,
    }
    pair = build_candidate_pair(finding, "repo-a", "app.py", sql, inferred)
    assert pair is not None
    assert "source supports a potential sql injection issue" in pair["chosen"]
    assert "source disputes a potential sql injection issue" in pair["rejected"]
    assert len(pair["chosen"]) == len(pair["rejected"])
    assert "Additional context" not in pair["chosen"] + pair["rejected"]

    negative = {**finding, "is_vulnerable": False}
    negative_pair = build_candidate_pair(negative, "repo-a", "app.py", sql, inferred)
    assert negative_pair is not None
    assert negative_pair["chosen"] == pair["rejected"]
    assert negative_pair["rejected"] == pair["chosen"]

    mismatch = {**finding, "vulnerability_class": "command_injection"}
    assert build_candidate_pair(mismatch, "repo-a", "app.py", sql, inferred) is None
    non_boolean = {**finding, "is_vulnerable": "true"}
    assert build_candidate_pair(non_boolean, "repo-a", "app.py", sql, inferred) is None

    duplicate_rows = [
        {**pair, "prompt": "same prompt", "repo_id": "a"},
        {**pair, "prompt": "same prompt", "repo_id": "b"},
        {**pair, "prompt": "unique prompt", "repo_id": "c"},
    ]
    retained, duplicate_counts = exclude_duplicate_prompts(duplicate_rows)
    assert len(retained) == 1
    assert duplicate_counts["duplicate_prompt_groups"] == 1
    assert duplicate_counts["excluded_duplicate_rows"] == 2

    balanced_rows = [
        {**pair, "category": "sql_injection", "is_vulnerable": True, "repo_id": "a", "finding_id": "1"},
        {**pair, "category": "sql_injection", "is_vulnerable": True, "repo_id": "b", "finding_id": "2"},
        {**pair, "category": "sql_injection", "is_vulnerable": False, "repo_id": "c", "finding_id": "3"},
        {**pair, "category": "command_injection", "is_vulnerable": True, "repo_id": "d", "finding_id": "4"},
    ]
    selected, counts = balanced_subset(balanced_rows)
    assert len(selected) == 2
    assert counts["sql_injection"]["selected_per_status"] == 1
    assert counts["command_injection"]["selected_per_status"] == 0

    probes = probe_summary(balanced_rows[:3])
    assert probes["longer_shorter_accuracy_ties_half"] == 0.5
    assert probes["category_specificity_accuracy_ties_half"] == 0.5
    assert probes["padding_accuracy_ties_half"] == 0.5


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    self_test()
    if args.self_test:
        print("Symmetric train-only candidate assertions passed")
        return 0
    if args.output is None:
        parser.error("--output required")
    report = run_experiment(args.output)
    print(json.dumps(report, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
