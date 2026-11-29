"""Phase 5CT metadata-only CSV and pre-roster source-overlap audit."""
from __future__ import annotations
import argparse, json, re, subprocess
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any
from falsum.phase5ct_hartel_preflight import get_final_label, load_csv, load_jsonl, sha256_bytes

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CUTOFF = "428b297f156268ca6247d154618873ca1e730449"
MAX_BLOB_BYTES = 5_000_000

class AuditError(RuntimeError):
    pass

def need(condition: bool, message: str) -> None:
    if not condition:
        raise AuditError(message)

def _key(row: dict[str, Any]) -> tuple[str, str]:
    return (str(row.get("repo") or "").strip().casefold(), str(row.get("url") or "").strip())

def _body_hash(row: dict[str, Any]) -> str:
    body = row.get("body")
    return sha256_bytes((body if isinstance(body, str) else "").encode("utf-8"))

def audit_csv_export(source_root: str | Path) -> dict[str, Any]:
    root = Path(source_root)
    final_path, csv_path = root / "data/final.json", root / "data/final.csv"
    need(final_path.is_file() and csv_path.is_file(), "pinned final JSONL and CSV are required")
    json_rows = load_jsonl(final_path)
    csv_rows, csv_columns = load_csv(csv_path)
    label_field = next((name for name in ("tag_post_qa", "tag", "label") if name in csv_columns), None)
    need(label_field is not None, "final.csv has no recognized label field")
    need({"repo", "url", "body"}.issubset(set(csv_columns)), "final.csv is missing identity/body columns")
    json_by_key: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    csv_by_key: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in json_rows:
        json_by_key[_key(row)].append(row)
    for row in csv_rows:
        csv_by_key[_key(row)].append(row)
    json_labels = Counter(get_final_label(row) or "missing" for row in json_rows)
    csv_labels = Counter(str(row.get(label_field) or "").strip().lower() or "missing" for row in csv_rows)
    json_only = sorted(set(json_by_key) - set(csv_by_key))
    csv_only = sorted(set(csv_by_key) - set(json_by_key))
    common = sorted(set(json_by_key) & set(csv_by_key))
    dup_json = sum(max(0, len(rows) - 1) for rows in json_by_key.values())
    dup_csv = sum(max(0, len(rows) - 1) for rows in csv_by_key.values())
    label_mismatch = body_mismatch = 0
    for key in common:
        for jrow, crow in zip(json_by_key[key], csv_by_key[key]):
            if get_final_label(jrow) != str(crow.get(label_field) or "").strip().lower():
                label_mismatch += 1
            if _body_hash(jrow) != _body_hash(crow):
                body_mismatch += 1
    json_only_labels = Counter(get_final_label(row) or "missing" for key in json_only for row in json_by_key[key])
    csv_only_labels = Counter(str(row.get(label_field) or "").strip().lower() or "missing"
                              for key in csv_only for row in csv_by_key[key])
    exact_subset = not csv_only and not dup_json and not dup_csv and not label_mismatch and not body_mismatch
    full_match = exact_subset and not json_only
    return {
        "status": "EXACT_FULL_MATCH" if full_match else "EXACT_CSV_SUBSET_OF_JSON" if exact_subset else "RECONCILIATION_MISMATCH",
        "csv_rows": len(csv_rows), "json_rows": len(json_rows), "csv_label_field": label_field,
        "csv_label_counts": dict(sorted(csv_labels.items())), "json_label_counts": dict(sorted(json_labels.items())),
        "matched_identity_keys": len(common),
        "json_only_rows": sum(len(json_by_key[k]) for k in json_only),
        "csv_only_rows": sum(len(csv_by_key[k]) for k in csv_only),
        "json_only_label_counts": dict(sorted(json_only_labels.items())),
        "csv_only_label_counts": dict(sorted(csv_only_labels.items())),
        "duplicate_json_identity_rows": dup_json, "duplicate_csv_identity_rows": dup_csv,
        "label_mismatch_rows": label_mismatch, "body_hash_mismatch_rows": body_mismatch,
        "csv_is_exact_subset_of_json": exact_subset, "full_file_reconciliation": full_match,
        "identity_key": ["casefold(repo)", "exact url"],
        "body_comparison": "SHA-256 only; raw review text is never emitted",
        "interpretation": "A subset is reported as a subset only. No omitted label class is assumed intentional until source export semantics are verified."
    }

def _git_bytes(repo_dir: Path, *args: str) -> bytes:
    try:
        return subprocess.run(["git", "-C", str(repo_dir), *args], check=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout
    except (OSError, subprocess.CalledProcessError) as exc:
        raise AuditError("Git history command failed") from exc

def _read_exact(stream: Any, size: int) -> bytes:
    chunks, remaining = [], size
    while remaining:
        chunk = stream.read(min(65536, remaining))
        need(bool(chunk), "truncated Git object stream")
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)

def _discard_exact(stream: Any, size: int) -> None:
    remaining = size
    while remaining:
        chunk = stream.read(min(65536, remaining))
        need(bool(chunk), "truncated Git object stream")
        remaining -= len(chunk)

def _repo_pattern(repo_names: list[str]):
    canonical = {}
    for name in repo_names:
        value = str(name).strip()
        need(value.count("/") == 1 and all(value.split("/")), "invalid repository identity: " + value)
        canonical.setdefault(value.casefold(), value)
    terms = sorted(canonical, key=len, reverse=True)
    expr = rb"(?<![A-Za-z0-9_.-])(" + b"|".join(re.escape(x.encode("utf-8")) for x in terms) + rb")(?![A-Za-z0-9_.-])"
    return re.compile(expr, re.IGNORECASE), canonical

def scan_git_history(repo_names: list[str], *, cutoff_sha: str = DEFAULT_CUTOFF,
                     repo_dir: str | Path = ROOT, max_blob_bytes: int = MAX_BLOB_BYTES) -> dict[str, Any]:
    root = Path(repo_dir)
    pattern, canonical = _repo_pattern(repo_names)
    need(bool(canonical), "source roster contains no repositories")
    _git_bytes(root, "cat-file", "-e", cutoff_sha + "^{commit}")
    raw_objects = _git_bytes(root, "rev-list", "--objects", cutoff_sha)
    objects = {}
    for line in raw_objects.splitlines():
        oid_raw, sep, path_raw = line.partition(b" ")
        objects.setdefault(oid_raw.decode("ascii"), path_raw.decode("utf-8", "replace") if sep else None)
    need(bool(objects), "frozen cutoff contains no reachable Git objects")
    blob_matches = defaultdict(lambda: {"paths": set(), "blob_shas": set()})
    blob_count = scanned = skipped_large = skipped_binary = skipped_non_utf8 = 0
    process = subprocess.Popen(["git", "-C", str(root), "cat-file", "--batch"],
                               stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        assert process.stdin is not None and process.stdout is not None
        for oid, path in objects.items():
            process.stdin.write(oid.encode("ascii") + b"\n")
            process.stdin.flush()
            header = process.stdout.readline()
            need(header.endswith(b"\n"), "truncated Git cat-file header")
            parts = header.rstrip(b"\n").split()
            need(len(parts) == 3, "invalid Git cat-file header")
            kind, size = parts[1], int(parts[2])
            if kind == b"blob":
                if size > max_blob_bytes:
                    _discard_exact(process.stdout, size)
                    need(process.stdout.read(1) == b"\n", "missing object terminator")
                    blob_count += 1
                    skipped_large += 1
                    continue
                raw = _read_exact(process.stdout, size)
                need(process.stdout.read(1) == b"\n", "missing object terminator")
                blob_count += 1
                if b"\0" in raw:
                    skipped_binary += 1
                    continue
                try:
                    raw.decode("utf-8", "strict")
                except UnicodeDecodeError:
                    skipped_non_utf8 += 1
                    continue
                scanned += 1
                found = {m.group(1).decode("utf-8").casefold() for m in pattern.finditer(raw)}
                for name in found:
                    if name in canonical:
                        blob_matches[name]["paths"].add(path or "(path unavailable)")
                        blob_matches[name]["blob_shas"].add(oid)
            else:
                _discard_exact(process.stdout, size)
                need(process.stdout.read(1) == b"\n", "missing object terminator")
    except Exception:
        if process.poll() is None:
            process.terminate()
        raise
    finally:
        if process.stdin and not process.stdin.closed:
            process.stdin.close()
        process.wait()
        if process.stdout:
            process.stdout.close()
        if process.stderr:
            process.stderr.close()
    raw_log = _git_bytes(root, "log", "--format=%H%x00%B%x00", cutoff_sha)
    chunks = raw_log.split(b"\0")
    commit_count = 0
    commit_matches = defaultdict(set)
    for index in range(0, len(chunks) - 1, 2):
        commit_sha = chunks[index].strip().decode("ascii", "strict")
        message = chunks[index + 1]
        if not commit_sha:
            continue
        commit_count += 1
        found = {m.group(1).decode("utf-8").casefold() for m in pattern.finditer(message)}
        for name in found:
            if name in canonical:
                commit_matches[name].add(commit_sha)
    matched = []
    for key in sorted(set(blob_matches) | set(commit_matches)):
        matched.append({
            "repository": canonical[key], "blob_count": len(blob_matches[key]["blob_shas"]),
            "commit_message_count": len(commit_matches[key]),
            "paths": sorted(blob_matches[key]["paths"])[:25],
            "blob_shas": sorted(blob_matches[key]["blob_shas"])[:25],
            "commit_shas": sorted(commit_matches[key])[:25]
        })
    return {
        "status": "MATCHES_REQUIRE_MANUAL_CLASSIFICATION" if matched else "NO_EXACT_REPOSITORY_NAMES_IN_SCANNED_HISTORY",
        "cutoff_commit": cutoff_sha, "source_repository_count": len(canonical),
        "matched_repository_count": len(matched), "matched_repositories": matched,
        "commit_count": commit_count, "git_object_count": len(objects), "blob_count": blob_count,
        "eligible_utf8_text_blobs_scanned": scanned, "skipped_large_blobs": skipped_large,
        "skipped_binary_blobs": skipped_binary, "skipped_non_utf8_blobs": skipped_non_utf8,
        "complete_source_identity_proof": False,
        "scope": "Exact repository-name matches in unique Git objects reachable from the pinned pre-roster main commit: bounded UTF-8 text blobs and commit messages.",
        "limitations": [
            "Non-ancestor branches and unmerged pull-request refs are outside the pinned main-history graph.",
            "Issue/PR bodies, review comments, review diffs, attachments and archived artifacts are not searched.",
            "Private Anjoman material, aliases, forks and semantic overlap remain unknown.",
            "Binary, non-UTF-8 and oversized blobs are counted but not searched.",
            "Positive hits require manual classification; zero hits would not prove semantic independence."
        ]
    }

def build_audit(source_root: str | Path, roster_path: str | Path, *,
                cutoff_sha: str = DEFAULT_CUTOFF, repo_dir: str | Path = ROOT) -> dict[str, Any]:
    roster_doc = json.loads(Path(roster_path).read_text(encoding="utf-8"))
    records = roster_doc.get("records")
    need(isinstance(records, list) and records, "frozen source roster is empty or invalid")
    repo_names = sorted({str(row.get("repository_full_name") or "").strip()
                         for row in records if row.get("repository_full_name")})
    overlap = scan_git_history(repo_names, cutoff_sha=cutoff_sha, repo_dir=repo_dir)
    counts_by_repo, splits_by_repo = defaultdict(Counter), defaultdict(Counter)
    for row in records:
        name = str(row.get("repository_full_name") or "").strip()
        if name:
            counts_by_repo[name.casefold()][str(row.get("tag_post_qa") or "missing")] += 1
            splits_by_repo[name.casefold()][str(row.get("repository_split") or "unassigned")] += 1
    for match in overlap["matched_repositories"]:
        key = match["repository"].casefold()
        match["roster_rows"] = sum(counts_by_repo[key].values())
        match["roster_label_counts"] = dict(sorted(counts_by_repo[key].items()))
        match["roster_split_counts"] = dict(sorted(splits_by_repo[key].items()))
    return {
        "schema_version": 1, "phase": "5CT",
        "status": "INGESTION_ONLY__CSV_AND_SOURCE_OVERLAP_DIAGNOSTICS",
        "csv_diagnostics": audit_csv_export(source_root), "source_overlap": overlap,
        "task_alignment": {
            "decision": "NOT_SAME_INTENT_PRIMARY_RESPONSE_EVALUATION",
            "published_task": "Classify a natural-language code-review comment as discussing a potential security defect, not discussing one, or unclear.",
            "has_provider_answer_pairs": False, "has_better_worse_answer_pairs": False,
            "has_per_answer_correctness_references": False, "has_raw_candidate_provider_traces": False,
            "same_intent_security_review_general_response_benchmark": False,
            "allowed_interpretation": "Auxiliary comment-triage corpus only; a separate output contract and valid baseline would be required before inference.",
            "reason": "The labels describe review-comment topic, not whether a provider security-review answer is correct, complete, or preferable."
        },
        "source_roster_sha256": roster_doc.get("source_roster_sha256"),
        "candidate_inference_performed": False, "accuracy_claim": None,
        "private_anjoman_overlap": "UNKNOWN", "complete_source_identity_proof": False,
        "raw_review_text_uploaded": False, "raw_diff_hunk_uploaded": False,
        "decision": "Do not use this dataset as a primary matched-input SECURITY_REVIEW_GENERAL answer-quality benchmark. Preserve it as auxiliary source-pinned material only."
    }

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", required=True, type=Path)
    parser.add_argument("--roster", required=True, type=Path)
    parser.add_argument("--repo-root", type=Path, default=ROOT)
    parser.add_argument("--cutoff-sha", default=DEFAULT_CUTOFF)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(argv)
    report = build_audit(args.source_root, args.roster, cutoff_sha=args.cutoff_sha, repo_dir=args.repo_root)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    csv_result, overlap = report["csv_diagnostics"], report["source_overlap"]
    print(json.dumps({
        "task_alignment": report["task_alignment"]["decision"],
        "csv_status": csv_result["status"], "csv_rows": csv_result["csv_rows"],
        "json_rows": csv_result["json_rows"], "json_only_label_counts": csv_result["json_only_label_counts"],
        "history_cutoff": overlap["cutoff_commit"], "source_repositories": overlap["source_repository_count"],
        "matched_repositories": overlap["matched_repository_count"],
        "matches": overlap["matched_repositories"], "candidate_inference_performed": False
    }, indent=2, sort_keys=True))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
