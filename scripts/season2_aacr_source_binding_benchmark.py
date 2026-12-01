#!/usr/bin/env python3
"""Read-only external annotated security-comment source-grounding study.

No model calls, labels used only for measurement, no raw source/notes emitted.
This is a retrospective evidence-triage comparison, not security correctness.
"""
from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
from urllib.parse import quote, urlparse
from urllib.request import Request, urlopen

from falsum.phase5bp_public_answer_quality import _extract_claims

DATA_COMMIT = "0b5d09141b068c59cc614f41ad51fe434fd335f2"
DATA_REPO = "alibaba/aacr-bench"
BLOBS = {
    1: ("dataset/v1/positive_samples.json", "053adcb264857b13e62d62d5d223341cbb09ec97", 196, 1506, 36),
    0: ("dataset/v1/negative_samples.json", "c986541917d820bdca529fa276c5b2570e512396", 155, 639, 17),
}
PR = re.compile(r"https://github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)/pull/([1-9][0-9]*)$")
SHA = re.compile(r"[a-f0-9]{40}")
# Inline backtick literals only; never transform text or manufacture a quote.
# Four-character minimum and one ASCII letter/underscore reduce punctuation-only anchors.
INLINE = re.compile(r"(?<!\x60)\x60([^\x60\r\n]{4,240})\x60(?!\x60)")
MAX_BYTES = 8_000_000


def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def git_blob(raw: bytes) -> str:
    return hashlib.sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest()


def get(repo: str, commit: str, path: str) -> bytes:
    assert re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo)
    assert SHA.fullmatch(commit)
    p = PurePosixPath(path)
    assert path and not p.is_absolute() and ".." not in p.parts and "\\" not in path
    url = f"https://raw.githubusercontent.com/{repo}/{commit}/{quote(path, safe='/')}"
    with urlopen(Request(url, headers={"User-Agent": "FALSUM-external-evidence-study/1.0"}), timeout=25) as response:
        if response.status != 200 or response.geturl() != url:
            raise ValueError("unexpected source response")
        raw = response.read(MAX_BYTES + 1)
    if not 0 < len(raw) <= MAX_BYTES:
        raise ValueError("source length outside bound")
    return raw


def cohort() -> list[dict]:
    rows = []
    for label, (path, expected_blob, pr_count, comment_count, ai_security_count) in BLOBS.items():
        raw = get(DATA_REPO, DATA_COMMIT, path)
        assert git_blob(raw) == expected_blob, "dataset Git blob mismatch"
        prs = json.loads(raw)
        assert len(prs) == pr_count
        assert sum(len(p["comments"]) for p in prs) == comment_count
        n = 0
        for p in prs:
            m = PR.fullmatch(p["githubPrUrl"])
            assert m
            for index, c in enumerate(p["comments"]):
                if c["category"] != "Security Vulnerability" or c["is_ai_comment"] is not True:
                    continue
                assert c["side"] == "right", "upstream converter maps target_commit to head"
                assert isinstance(c["note"], str)
                rows.append({"repo": m[1], "pr": int(m[2]), "head": p["target_commit"],
                             "path": c["path"], "start": c["from_line"], "end": c["to_line"],
                             "note": c["note"], "label": label,
                             "source_model": c["source_model"], "context": c["context"],
                             "source_file_blob": expected_blob, "comment_index": index})
                n += 1
        assert n == ai_security_count
    # Do not permit the same exact comment at a target to count twice.
    ids = [(r["repo"],r["head"],r["path"],r["start"],r["end"],r["note"]) for r in rows]
    assert len(set(ids)) == len(ids), "duplicate or conflicting annotated comment"
    return rows


def source(key):
    repo, head, path = key
    try:
        raw = get(repo, head, path)
        return raw.decode("utf-8", "strict"), sha256(raw), None
    except (OSError, ValueError, UnicodeError, AssertionError) as exc:
        return None, None, type(exc).__name__


def observe(row, fetched):
    # Labels never enter the FALSUM call or select the candidate evidence.
    text = row["note"]
    quotes = sorted({m.group(1) for m in INLINE.finditer(text)
                     if re.search(r"[A-Za-z_]", m.group(1)) and m.group(1).strip() == m.group(1)})
    file_text, digest, failure = fetched
    record = {"repo": row["repo"], "pr": row["pr"], "head": row["head"], "path": row["path"],
              "start": row["start"], "end": row["end"], "note_sha256": sha256(text.encode("utf-8")),
              "source_file_sha256": digest, "source_available": file_text is not None,
              "source_error": failure, "quote_count": len(quotes), "span_available": False,
              "quote_presence": bool(quotes), "file_binding": False, "span_binding": False,
              "source_model": row["source_model"], "context": row["context"]}
    if file_text is not None:
        # Evidence consists solely of literal inline snippets from the original review.
        # Use the actual merged Phase5BP exact-target evidence check, not labels or
        # fabricated structured finding/rule identities. A snippet can be a proposed
        # replacement, so the result is only an evidence-selection signal.
        candidate = {"answer": {"findings": []},
                     "evidence": [{"excerpt": q} for q in quotes]}
        record["file_binding"] = bool(_extract_claims(candidate, file_text)["exact_target_evidence_count"])
        lines = file_text.splitlines()
        start, end = row["start"], row["end"]
        if type(start) is int and type(end) is int and 1 <= start <= end <= len(lines):
            record["span_available"] = True
            span = "\n".join(lines[start-1:end])
            record["span_binding"] = bool(_extract_claims(candidate, span)["exact_target_evidence_count"])
    record["external_label"] = row["label"]
    return record


def metrics(rows, policy):
    selected = [r for r in rows if policy(r)]
    tp = sum(r["external_label"] == 1 for r in selected)
    fp = len(selected) - tp
    positive = sum(r["external_label"] == 1 for r in rows)
    negative = len(rows) - positive
    return {"total": len(rows), "accepted_labels": positive, "rejected_labels": negative,
            "selected": len(selected), "selected_accepted": tp, "selected_rejected": fp,
            "held_accepted": positive-tp, "held_rejected": negative-fp,
            "selected_precision": tp/len(selected) if selected else None,
            "accepted_retention": tp/positive if positive else None,
            "rejected_suppression": (negative-fp)/negative if negative else None,
            "coverage": len(selected)/len(rows) if rows else None}


def compare(rows):
    return {k: metrics(rows, fn) for k, fn in {
        "accept_all": lambda r: True,
        "inline_quote_presence_only": lambda r: r["quote_presence"],
        "falsum_exact_file_binding": lambda r: r["file_binding"],
        "falsum_exact_claimed_span_binding": lambda r: r["span_binding"],
    }.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    raw = cohort()
    keys = sorted({(r["repo"],r["head"],r["path"]) for r in raw})
    with ThreadPoolExecutor(max_workers=6) as pool:
        cache = dict(zip(keys,pool.map(source,keys)))
    rows = [observe(r,cache[(r["repo"],r["head"],r["path"])]) for r in raw]
    available = [r for r in rows if r["source_available"]]
    spans = [r for r in rows if r["span_available"]]
    assert len(rows) == 53 and sum(r["external_label"] for r in rows) == 36
    report = {
        "classification": "EXTERNAL_ANNOTATED_RETROSPECTIVE_EVIDENCE_TRIAGE",
        "dataset_repo": DATA_REPO, "dataset_commit": DATA_COMMIT,
        "dataset_blob_sha1": [v[1] for v in BLOBS.values()],
        "source_target_mapping": "upstream converter maps target_commit to head_commit; all selected comments right side",
        "cohort": {"comments": len(rows), "accepted": 36, "rejected": 17,
                   "pr_count": len({(r["repo"],r["pr"]) for r in rows}),
                   "repo_count": len({r["repo"] for r in rows}),
                   "unique_source_files": len(keys),
                   "retrieved_source_files": sum(v[0] is not None for v in cache.values()),
                   "source_available_rows": len(available), "span_available_rows": len(spans),
                   "source_errors": dict(Counter(r["source_error"] for r in rows if r["source_error"]))},
        "all_rows": compare(rows),
        "source_available_only": compare(available),
        "span_available_only": compare(spans),
        "records": rows,
        "limitations": [
            "Expert-annotated AACR labels are outside references, not a blinded study or Telegraph Intent outputs.",
            "Selection tests literal quote presence and exact target containment only; no finding-level semantic adjudication.",
            "A quoted string may be a recommendation, and an accurate finding may contain no quote.",
            "Holds are not true negatives or invalid findings. Missing source and invalid coordinates are separately counted.",
            "No parameter tuning on labels; no training, model, network ranking, official evaluator acceptance or security clearance.",
            "No raw notes, code, model credentials or payment fields published; source content retrieved at named head commits and SHA256 recorded, not independently signed."
        ],
    }
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with args.out.open("x",encoding="utf-8") as f:
        json.dump(report,f,indent=2,sort_keys=True)
        f.write("\n")
    print(json.dumps({k:v for k,v in report.items() if k not in ("records","limitations")},sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
