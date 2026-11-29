#!/usr/bin/env python3
"""Audit actual candidate claims/actions against a separate reference ledger.

This is deliberately separate from the MiniCheck trainer. It measures whether
the answer's stated status, category and remediation are supported by the
external manual-review label; it does not infer quality from answer length,
candidate name, or a token selected by the label.
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from falsum.phase5e_current_adapter_data import _adjudicate_candidate  # noqa: E402


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _key(row: dict[str, Any]) -> tuple[str, str]:
    provenance = row.get("source_provenance", row)
    return str(provenance["repo_id"]), str(provenance["finding_id"])


def _metrics(rows: list[dict[str, Any]], refs: dict[tuple[str, str], dict[str, Any]]) -> dict[str, Any]:
    strategy_stats: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    pairwise_wins = defaultdict(int)
    for row in rows:
        ref = refs[_key(row)]
        finding = {
            "is_vulnerable": ref["is_vulnerable"],
            "vulnerability_class": ref["vulnerability_class"],
        }
        audit = row["claim_action_audit"]
        scores = {}
        for strategy, candidate in audit["candidates"].items():
            evaluation = _adjudicate_candidate(candidate, finding)
            scores[strategy] = evaluation["score"]
            stats = strategy_stats[strategy]
            expected_status = "issue" if ref["is_vulnerable"] else "no_issue"
            stats["rows"] += 1
            stats["status_correct"] += int(candidate["status"] == expected_status)
            stats["action_correct"] += int(
                candidate["action_kind"] == ("remediate" if ref["is_vulnerable"] else "verify")
            )
            if ref["is_vulnerable"]:
                stats["category_correct"] += int(candidate["category"] == ref["vulnerability_class"])
            max_score = 4 if ref["is_vulnerable"] else 3
            stats["complete_quality"] += int(evaluation["score"] == max_score)
        names = list(scores)
        if len(names) == 2 and scores[names[0]] != scores[names[1]]:
            winner = max(names, key=lambda name: scores[name])
            pairwise_wins[winner] += 1

    baselines = {}
    n = len(rows)
    for name, status in (("always_issue", "issue"), ("always_no_issue", "no_issue")):
        correct = sum((status == ("issue" if refs[_key(row)]["is_vulnerable"] else "no_issue")) for row in rows)
        baselines[name] = {
            "rows": n,
            "status_accuracy": round(correct / n, 4) if n else None,
            "category_accuracy": None,
            "action_accuracy": None,
            "complete_quality_accuracy": None,
        }
    strategies = {}
    for name, stats in strategy_stats.items():
        strategies[name] = {
            "rows": stats["rows"],
            "status_accuracy": round(stats["status_correct"] / stats["rows"], 4),
            "category_accuracy_on_positive_cases": round(
                stats["category_correct"] / sum(refs[_key(row)]["is_vulnerable"] for row in rows), 4
            ) if any(refs[_key(row)]["is_vulnerable"] for row in rows) else None,
            "action_accuracy": round(stats["action_correct"] / stats["rows"], 4),
            "complete_quality_accuracy": round(stats["complete_quality"] / stats["rows"], 4),
        }
    return {
        "rows": n,
        "strategies": strategies,
        "baselines": baselines,
        "pairwise_wins": dict(pairwise_wins),
        "pairwise_discrimination_rows": sum(pairwise_wins.values()),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    output: dict[str, Any] = {
        "status": "READ_ONLY_CLAIM_ACTION_AUDIT",
        "reference_basis": "external RealVuln manual_review ledger",
        "answer_provenance": "FALSUM-derived candidates; not human-authored and not Anjoman material",
        "trained_adapter_score": "not inferred by this script",
        "splits": {},
    }
    for split in ("train", "validation", "holdout"):
        rows_path = args.data_dir / f"{split}.jsonl"
        refs_path = args.data_dir / f"reference_{split}.jsonl"
        rows = _read_jsonl(rows_path)
        refs = {_key(ref): ref for ref in _read_jsonl(refs_path)}
        if set(_key(row) for row in rows) != set(refs):
            raise SystemExit(f"reference mismatch in {split}")
        output["splits"][split] = _metrics(rows, refs)
    print(json.dumps(output, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
