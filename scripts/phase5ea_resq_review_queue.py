#!/usr/bin/env python3
"""Create an unadjudicated pointer-only queue from a validated SolSec response."""
from __future__ import annotations
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
from urllib.parse import quote

PROTOCOL = Path(__file__).resolve().parents[1] / "data/phase5ea-resq-review-queue.json"

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()

def build(response, roster, protocol):
    commit = protocol["source_commit"]
    repo = protocol["source_repo"]
    if roster["commit"] != commit or roster["repository"] != repo:
        raise ValueError("source identity mismatch")
    samples = roster["samples"]
    files = {x["path"]: x for x in samples}
    if len(files) != len(samples) or len(files) != protocol["expected_files"]:
        raise ValueError("source roster count mismatch")
    issues = response["issues"]
    if response["verdict"] != "Needs changes" or type(response["vulnerability_count"]) is not int or response["vulnerability_count"] != len(issues):
        raise ValueError("response accounting or verdict mismatch")
    if dict(Counter(x["rule"] for x in issues)) != protocol["expected_rules"]:
        raise ValueError("historical rule counts differ; preserve as drift, not equivalent")
    queue = []
    seen = set()
    for x in issues:
        path = x["file"]
        rel = PurePosixPath(path)
        line = x["line"]
        if rel.is_absolute() or ".." in rel.parts or path not in files or type(line) is not int or line < 1:
            raise ValueError("invalid finding anchor")
        if x["verification"] != "unverified_tool_finding" or x["source"]["commit"] != commit:
            raise ValueError("unexpected verification or source identity")
        blob = files[path]["git_blob_sha"]
        if not re.fullmatch(r"[0-9a-f]{40}", blob):
            raise ValueError("invalid source blob")
        identity = digest([repo, commit, protocol["scanner_commit"], path, line, x["column"], x["rule"], x["severity"], x["description"], x["evidence"]])
        if identity in seen:
            raise ValueError("duplicate finding identity")
        seen.add(identity)
        queue.append({"finding_id": identity, "source_url": f"https://github.com/{repo}/blob/{commit}/{quote(path, safe='/')}#L{line}",
                      "source_blob": blob, "path": path, "line": line, "rule": x["rule"],
                      "review_status": "UNREVIEWED"})
    queue.sort(key=lambda x: x["finding_id"])
    return {"classification": "UNADJUDICATED_SOURCE_POINTER_QUEUE", "source_commit": commit,
            "scanner_commit": protocol["scanner_commit"], "finding_count": len(queue),
            "queue_sha256": digest(queue), "findings": queue,
            "independent_review_completed": False, "security_clearance": False}

def validate_review(queue, submission):
    if submission["queue_sha256"] != queue["queue_sha256"]:
        raise ValueError("review queue digest mismatch")
    if digest(queue["findings"]) != queue["queue_sha256"]:
        raise ValueError("queue contents changed")
    expected = {x["finding_id"] for x in queue["findings"]}
    seen = set()
    counts = Counter()
    for item in submission["decisions"]:
        key, decision = item["finding_id"], item["decision"]
        if key not in expected or key in seen:
            raise ValueError("unknown or duplicate review identity")
        if decision not in {"supported", "contradicted", "insufficient_evidence"}:
            raise ValueError("invalid decision")
        if not isinstance(item["rationale"], str) or not item["rationale"].strip():
            raise ValueError("review rationale required")
        if not isinstance(item["source_evidence"], str) or not item["source_evidence"].strip():
            raise ValueError("source evidence required")
        seen.add(key)
        counts[decision] += 1
    return {"classification": "REVIEW_SUBMISSION_ACCOUNTING_ONLY", "counts": dict(counts),
            "missing": len(expected - seen), "complete": seen == expected,
            "reviewer_identity_verified": False, "reviewer_independence_verified": False,
            "security_clearance": False, "accuracy_claimed": False}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--response", type=Path, required=True)
    p.add_argument("--roster", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    result = build(json.loads(args.response.read_text()), json.loads(args.roster.read_text()), json.loads(PROTOCOL.read_text()))
    with args.output.open("x", encoding="utf-8") as f:
        json.dump(result, f, indent=2, sort_keys=True)
        f.write("\n")
    print(json.dumps({k:v for k,v in result.items() if k != "findings"}, sort_keys=True))

if __name__ == "__main__":
    main()
