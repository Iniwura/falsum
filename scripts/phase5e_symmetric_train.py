#!/usr/bin/env python3
"""Development-only category-symmetric contrast generation; aggregate output only."""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
from phase5e_train_diagnostic import ROOT, PROTOCOL, COHORT, BUILDER, blob, data

DESIGN = ROOT / "data/phase5e-symmetric-train-protocol.json"
# Sink categories are hypotheses, not proof of attacker-controlled reachability.
PATTERNS = {
    "sql_injection": r"\b(?:execute|executemany)\s*\(|\b(?:SELECT|INSERT\s+INTO|UPDATE|DELETE\s+FROM)\b",
    "command_injection": r"\b(?:os\.(?:system|popen)|subprocess\.(?:run|call|Popen|check_output|check_call))\s*\(",
    "path_traversal": r"\b(?:open|send_file|read_file|send_from_directory)\s*\(",
    "reflected_xss": r"\{\{|\|\s*safe\b|\b(?:mark_safe|innerHTML|dangerouslySetInnerHTML)\b",
    "xxe": r"\b(?:XMLParser|fromstring|parseString|etree\.parse)\s*\(",
    "code_injection": r"\b(?:eval|exec)\s*\(",
}

def category_anchor(prompt):
    if "\nContext:\n" not in prompt:
        return None
    source = prompt.split("\nContext:\n", 1)[1]
    lines = []
    for line in source.splitlines():
        m = re.fullmatch(r"(\d+): (.*)", line)
        if m:
            lines.append((int(m.group(1)), m.group(2)))
    found = {}
    for category, pattern in PATTERNS.items():
        hits = [number for number, line in lines if re.search(pattern, line, re.I)]
        if hits:
            found[category] = min(hits)
    if len(found) != 1:
        return None
    return next(iter(found.items()))

def hypotheses(category, line):
    name = category.replace("_", " ")
    prefix = f"Review scope: {name}. Source anchor: line {line}. "
    suffix = " Recommendation: trace the relevant input and sink, verify reachability, and apply a scoped fix if confirmed."
    return {
        True: prefix + "Assessment: the shown context supports this finding." + suffix,
        False: prefix + "Assessment: the shown context does not establish this finding." + suffix,
    }

def build(rows):
    groups = Counter(r["prompt"] for r in rows)
    retained, reasons = [], Counter()
    for row in rows:
        if groups[row["prompt"]] != 1:
            reasons["duplicate_context"] += 1
            continue
        anchor = category_anchor(row["prompt"])
        if anchor is None:
            reasons["no_unique_source_category"] += 1
            continue
        category, line = anchor
        answers = hypotheses(category, line)
        ref = row["_reference"]
        truth = ref["is_vulnerable"]
        if type(truth) is not bool or ref["vulnerability_class"] != category:
            reasons["reference_category_or_status_mismatch"] += 1
            continue
        retained.append({
            "category": category, "status": truth, "chosen": answers[truth],
            "rejected": answers[not truth], "old": row,
            "key": hashlib.sha256(row["prompt"].encode("utf-8")).hexdigest(),
        })
    return retained, dict(reasons)

def balance(rows):
    groups = defaultdict(lambda: {True: [], False: []})
    for row in rows:
        groups[row["category"]][row["status"]].append(row)
    result = []
    for category in sorted(groups):
        group = groups[category]
        n = min(len(group[True]), len(group[False]))
        for status in (True, False):
            result.extend(sorted(group[status], key=lambda r: r["key"])[:n])
    return result

def metrics(rows, original=False):
    totals = Counter()
    by_category = Counter()
    for row in rows:
        by_category[row["category"] + ("/issue" if row["status"] else "/no_issue")] += 1
        if original:
            old = row["old"]
            chosen, rejected = old["chosen"], old["rejected"]
            audit = old["claim_action_audit"]
            cs = audit["candidates"][audit["preferred_strategy"]]
            rs = audit["candidates"][audit["rejected_strategy"]]
            chosen_specific = cs["category"] != "security_issue"
            rejected_specific = rs["category"] != "security_issue"
            chosen_issue = cs["status"] == "issue"
            rejected_issue = rs["status"] == "issue"
        else:
            chosen, rejected = row["chosen"], row["rejected"]
            chosen_specific = rejected_specific = True
            chosen_issue, rejected_issue = row["status"], not row["status"]
        for name, a, b in (
            ("longer", len(chosen), len(rejected)),
            ("shorter", -len(chosen), -len(rejected)),
            ("specific_category", chosen_specific, rejected_specific),
            ("issue_status", chosen_issue, rejected_issue),
            ("no_issue_status", not chosen_issue, not rejected_issue),
            ("filler_present", " Additional context" in chosen, " Additional context" in rejected),
            ("filler_absent", " Additional context" not in chosen, " Additional context" not in rejected),
        ):
            totals[name] += 2 if a > b else 1 if a == b else 0
    return {
        "rows": len(rows),
        "category_status_counts": dict(by_category),
        "probe_accuracy_ties_half": {
            k: round(v / (2 * len(rows)), 6) for k, v in totals.items()
        } if rows else {},
    }

def self_test():
    def fixture(prompt, truth, category="sql_injection"):
        return {"prompt": prompt, "_reference": {"is_vulnerable": truth, "vulnerability_class": category}}
    p = "Review\nContext:\n0001: db.execute(query)"
    q = "Review\nContext:\n0002: db.execute(query)"
    assert category_anchor(p) == ("sql_injection", 1)
    assert category_anchor(p + "\n0002: os.system(cmd)") is None
    assert category_anchor("Review\nContext:\n0001: x = 1") is None
    rows, why = build([fixture(p, True), fixture(q, False)])
    assert len(rows) == 2 and not why
    assert len(balance(rows)) == 2
    assert all(v == .5 for v in metrics(rows)["probe_accuracy_ties_half"].values())
    rows, why = build([fixture(p, True), fixture(p, False), fixture(q, True, "xxe")])
    assert not rows and why == {"duplicate_context": 2, "reference_category_or_status_mismatch": 1}
    assert "Additional context" not in str(hypotheses("sql_injection", 1))

def load_training():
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
    return rows, fetch_counts

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    self_test()
    if args.self_test:
        print("Constructed symmetry, ambiguity, duplicate and balanced-probe assertions passed")
        return
    if args.output is None:
        parser.error("--output required")
    design = json.loads(DESIGN.read_text())
    if blob(BUILDER) != design["original_builder_blob"] or blob(COHORT) != design["original_cohort_blob"]:
        raise RuntimeError("development design identity mismatch")
    old, fetches = load_training()
    retained, exclusions = build(old)
    balanced = balance(retained)
    assert len(old) == len(retained) + sum(exclusions.values())
    report = {
        "classification": "DEVELOPMENT_ONLY_SYMMETRIC_CONTRASTS",
        "original_rows": len(old), "fetch_counts": dict(fetches),
        "excluded": exclusions,
        "retained_repositories": len({r["old"]["source_provenance"]["repo_id"] for r in retained}),
        "balanced_repositories": len({r["old"]["source_provenance"]["repo_id"] for r in balanced}),
        "full_retained_original": metrics(retained, True),
        "full_retained_revised": metrics(retained),
        "balanced_original": metrics(balanced, True),
        "balanced_revised": metrics(balanced),
        "validation_or_holdout_sources_fetched": False,
        "official_gate_rerun": False, "model_training": False,
        "package_export": False, "independent_gold": False,
        "performance_improvement_claimed": False,
        "limitations": ["same reference labels; generated binary contrasts, not independent answers",
                        "category regex and line anchor do not prove data flow or reachability",
                        "balanced subset is selected using training labels; probe values are design diagnostics only",
                        "natural length differences remain; no padding or gate tuning"],
    }
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print(json.dumps(report, sort_keys=True))

if __name__ == "__main__":
    main()
