"""Phase 5CT: source-pinned Härtel labeled review ingestion and roster freeze.

Reads only the MIT GitHub mirror's labeled JSONL/CSV files. It emits public
source identifiers, labels, repository splits and hashes, never review text.
No candidate model inference or source-context download occurs here.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import subprocess
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PROTOCOL = ROOT / "data" / "phase5ct-hartel-security-review-protocol.json"
SPLIT_SALT = "FALSUM_PHASE5CT_REPO_SPLIT_V1"
EXPECTED_FILES = ("data/final.json", "data/final.csv", "data/preqa.json", "LICENSE")
URL_RE = re.compile(
    r"^https?://github\.com/(?P<repo>[^/]+/[^/]+)/pulls?/(?P<pr>\d+).*?discussion_r(?P<comment>\d+)",
    re.IGNORECASE,
)


class PreflightError(ValueError):
    """Unexpected source commit, schema, or source identity."""


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _git(root: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(root), *args],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    with path.open("r", encoding="utf-8-sig") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise PreflightError(f"{path.name}:{line_number}: invalid JSONL") from exc
            if not isinstance(row, dict):
                raise PreflightError(f"{path.name}:{line_number}: expected JSON object")
            rows.append(row)
    return rows


def load_csv(path: Path) -> tuple[list[dict[str, str]], list[str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise PreflightError("final.csv has no header")
        return list(reader), list(reader.fieldnames)


def get_final_label(row: dict[str, Any]) -> str:
    value = row.get("tag_post_qa")
    if value is None:
        value = row.get("tag")
    return str(value).strip().lower() if value is not None else ""


def parse_review_url(repo: str, url: str) -> dict[str, Any]:
    match = URL_RE.search(url or "")
    if not match:
        return {
            "url_repo": None,
            "pull_request_number": None,
            "review_comment_id": None,
            "identity_status": "UNPARSEABLE_URL",
        }
    url_repo = match.group("repo")
    repo_matches = bool(repo) and repo.casefold() == url_repo.casefold()
    return {
        "url_repo": url_repo,
        "pull_request_number": int(match.group("pr")),
        "review_comment_id": int(match.group("comment")),
        "identity_status": "OK" if repo_matches else "REPOSITORY_MISMATCH",
    }


def split_for_repo(repo: str) -> str:
    if not repo:
        return "unassigned"
    digest = hashlib.sha256(f"{SPLIT_SALT}\0{repo.casefold()}".encode("utf-8")).hexdigest()
    bucket = int(digest[:8], 16) % 100
    if bucket < 60:
        return "train"
    if bucket < 80:
        return "validation"
    return "holdout"


def _count_by(rows: list[dict[str, Any]], field: str) -> dict[str, int]:
    counts = Counter(str(row.get(field) or "missing").strip().lower() for row in rows)
    return dict(sorted(counts.items()))


def build_source_roster(rows: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    roster = []
    seen = set()
    duplicate_keys = []
    missing_identity = 0
    repo_mismatch = 0
    missing_body = 0

    for row in rows:
        repo = str(row.get("repo") or "").strip()
        url = str(row.get("url") or "").strip()
        body = row.get("body")
        body_text = body if isinstance(body, str) else ""
        label = get_final_label(row)
        parsed = parse_review_url(repo, url)
        if parsed["identity_status"] == "UNPARSEABLE_URL" or not repo:
            missing_identity += 1
        if parsed["identity_status"] == "REPOSITORY_MISMATCH":
            repo_mismatch += 1
        if not body_text.strip():
            missing_body += 1

        comment_id = parsed["review_comment_id"]
        if repo and comment_id is not None:
            identity_key = (repo.casefold(), comment_id)
            if identity_key in seen:
                duplicate_keys.append(identity_key)
            seen.add(identity_key)

        roster.append({
            "repository_full_name": repo,
            "url": url,
            "pull_request_number": parsed["pull_request_number"],
            "review_comment_id": comment_id,
            "identity_status": parsed["identity_status"],
            "tag_pre_qa": str(row.get("tag_pre_qa") or "").strip().lower(),
            "tag_post_qa": label,
            "binary_reference": (
                "POSITIVE" if label == "yes" else
                "NEGATIVE" if label == "no" else
                "REFERENCE_UNCLEAR" if label == "unclear" else
                "EXCLUDED" if label in {"language", "bot", "broken"} else
                "UNKNOWN_LABEL"
            ),
            "eligible_for_binary_metrics": label in {"yes", "no"},
            "repository_split": split_for_repo(repo),
            "iteration": row.get("iteration"),
            "body_sha256": sha256_bytes(body_text.encode("utf-8")),
        })

    roster.sort(key=lambda item: (
        item["repository_full_name"].casefold(),
        item["pull_request_number"] or -1,
        item["review_comment_id"] or -1,
        item["url"],
        item["body_sha256"],
    ))

    split_repos: dict[str, set[str]] = defaultdict(set)
    split_labels: dict[str, Counter] = defaultdict(Counter)
    for item in roster:
        repo = item["repository_full_name"]
        split = item["repository_split"]
        if repo:
            split_repos[split].add(repo.casefold())
        split_labels[split][item["tag_post_qa"] or "missing"] += 1

    owners: dict[str, set[str]] = defaultdict(set)
    for split, repos in split_repos.items():
        for repo in repos:
            owners[repo].add(split)
    cross_split_repos = sorted(repo for repo, splits in owners.items() if len(splits) > 1)

    urls = [str(row.get("url") or "") for row in rows if str(row.get("url") or "").strip()]
    summary = {
        "rows": len(rows),
        "label_counts": _count_by(rows, "tag_post_qa"),
        "pre_qa_label_counts": _count_by(rows, "tag_pre_qa"),
        "unique_repositories": len({str(row.get("repo") or "").casefold() for row in rows if row.get("repo")}),
        "unique_review_urls": len(set(urls)),
        "duplicate_review_urls": len(urls) - len(set(urls)),
        "missing_source_identity_rows": missing_identity,
        "repository_mismatch_rows": repo_mismatch,
        "missing_review_body_rows": missing_body,
        "duplicate_repository_comment_keys": len(duplicate_keys),
        "cross_split_repositories": cross_split_repos,
        "split_counts": {
            split: {
                "rows": sum(split_labels[split].values()),
                "repositories": len(split_repos[split]),
                "labels": dict(sorted(split_labels[split].items())),
            }
            for split in ("train", "validation", "holdout", "unassigned")
        },
    }
    return roster, summary


def _comparison_key(row: dict[str, Any]) -> tuple[str, str, str, str]:
    body = row.get("body")
    body_text = body if isinstance(body, str) else ""
    return (
        str(row.get("repo") or "").casefold(),
        str(row.get("url") or ""),
        get_final_label(row),
        sha256_bytes(body_text.encode("utf-8")),
    )


def inspect_source(
    source_root: str | Path,
    *,
    protocol_path: str | Path = DEFAULT_PROTOCOL,
) -> tuple[dict[str, Any], dict[str, Any]]:
    source = Path(source_root)
    protocol_file = Path(protocol_path)
    if not source.is_dir() or not protocol_file.is_file():
        raise PreflightError("source repository and frozen protocol are required")

    protocol_raw = protocol_file.read_bytes()
    protocol = json.loads(protocol_raw)
    dataset = protocol["dataset"]
    expected_commit = dataset["source_commit"]
    actual_commit = _git(source, "rev-parse", "HEAD")
    if actual_commit != expected_commit:
        raise PreflightError(f"source commit mismatch: expected {expected_commit}, got {actual_commit}")

    file_hashes = {}
    for relative in EXPECTED_FILES:
        path = source / relative
        if not path.is_file():
            raise PreflightError(f"pinned source file is missing: {relative}")
        expected_blob = (
            dataset["license_blob_sha1"] if relative == "LICENSE"
            else dataset["files"][relative]["git_blob_sha1"]
        )
        actual_blob = _git(source, "rev-parse", f"HEAD:{relative}")
        if actual_blob != expected_blob:
            raise PreflightError(f"Git blob mismatch for {relative}: expected {expected_blob}, got {actual_blob}")
        file_hashes[relative] = {
            "bytes": path.stat().st_size,
            "git_blob_sha1": actual_blob,
            "sha256": sha256_file(path),
        }

    license_text = (source / "LICENSE").read_text(encoding="utf-8", errors="replace")
    if "MIT License" not in license_text or "johanneshaertel" not in license_text:
        raise PreflightError("pinned source LICENSE does not match the expected MIT grant")

    final_rows = load_jsonl(source / "data/final.json")
    preqa_rows = load_jsonl(source / "data/preqa.json")
    csv_rows, csv_columns = load_csv(source / "data/final.csv")
    roster, roster_summary = build_source_roster(final_rows)

    preqa_urls = {str(row.get("url") or "") for row in preqa_rows if str(row.get("url") or "").strip()}
    final_urls = {str(row.get("url") or "") for row in final_rows if str(row.get("url") or "").strip()}
    final_urls_subset_of_preqa = final_urls.issubset(preqa_urls)
    preqa_urls_list = [str(row.get("url") or "") for row in preqa_rows if str(row.get("url") or "").strip()]
    preqa_summary = {
        "rows": len(preqa_rows),
        "tag_counts": _count_by(preqa_rows, "tag"),
        "unique_repositories": len({str(row.get("repo") or "").casefold() for row in preqa_rows if row.get("repo")}),
        "unique_review_urls": len(set(preqa_urls_list)),
        "duplicate_review_urls": len(preqa_urls_list) - len(set(preqa_urls_list)),
        "final_urls_subset_of_preqa": final_urls_subset_of_preqa,
    }

    csv_label_field = next((field for field in ("tag", "tag_pre_qa", "label") if field in csv_columns), None)
    csv_comparison = {"available": False, "matches_final_json": None, "matches_pre_qa_subset": None, "reason": "required columns absent"}
    if csv_label_field and {"repo", "url", "body"}.issubset(set(csv_columns)):
        csv_counter = Counter(_comparison_key({
            "repo": row.get("repo"),
            "url": row.get("url"),
            "tag_post_qa": row.get(csv_label_field),
            "body": row.get("body"),
        }) for row in csv_rows)
        postqa_counter = Counter(_comparison_key(row) for row in final_rows)
        preqa_subset_rows = [
            row for row in final_rows
            if str(row.get("tag_pre_qa") or "").strip().lower() not in {"bot", "language", "broken"}
        ]
        preqa_subset_counter = Counter(_comparison_key({
            "repo": row.get("repo"),
            "url": row.get("url"),
            "tag_post_qa": row.get("tag_pre_qa"),
            "body": row.get("body"),
        }) for row in preqa_subset_rows)
        excluded_preqa_labels = _count_by(
            [row for row in final_rows
             if str(row.get("tag_pre_qa") or "").strip().lower() in {"bot", "language", "broken"}],
            "tag_pre_qa",
        )
        transitions = Counter(
            str(row.get("tag_pre_qa") or "missing").strip().lower() + "->" +
            str(row.get("tag_post_qa") or "missing").strip().lower()
            for row in final_rows
            if str(row.get("tag_pre_qa") or "").strip().lower() !=
               str(row.get("tag_post_qa") or "").strip().lower()
        )
        csv_comparison = {
            "available": True,
            "matches_final_json": csv_counter == postqa_counter,
            "matches_pre_qa_subset": csv_counter == preqa_subset_counter,
            "csv_rows": len(csv_rows),
            "json_rows": len(final_rows),
            "pre_qa_subset_rows": len(preqa_subset_rows),
            "excluded_pre_qa_label_counts": excluded_preqa_labels,
            "pre_to_post_qa_changed_rows": sum(transitions.values()),
            "pre_to_post_qa_transition_counts": dict(sorted(transitions.items())),
            "label_field": csv_label_field,
            "reference_label_field": "tag_pre_qa",
        }

    canonical_roster = json.dumps(roster, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    roster_sha = sha256_bytes(canonical_roster)
    paper_counts = protocol["paper_reported_counts"]
    yes_count = roster_summary["label_counts"].get("yes", 0)
    count_reconciled = (
        len(final_rows) == paper_counts["labeled_reviews"]
        and yes_count == paper_counts["security_related_yes"]
    )
    identity_complete = (
        roster_summary["missing_source_identity_rows"] == 0
        and roster_summary["repository_mismatch_rows"] == 0
        and roster_summary["missing_review_body_rows"] == 0
        and roster_summary["duplicate_repository_comment_keys"] == 0
        and roster_summary["duplicate_review_urls"] == 0
        and roster_summary["cross_split_repositories"] == []
    )
    csv_reconciled = csv_comparison["available"] and csv_comparison["matches_pre_qa_subset"]
    status = "SOURCE_ROSTER_READY_FOR_OVERLAP_AUDIT"
    if not count_reconciled or not identity_complete or not csv_reconciled or not final_urls_subset_of_preqa:
        status = "RECONCILIATION_REQUIRED"

    manifest = {
        "schema_version": 3,
        "phase": "5CT",
        "status": status,
        "source_repository": dataset["source_repository"],
        "source_commit": actual_commit,
        "license": "MIT",
        "file_hashes": file_hashes,
        "final_dataset": roster_summary,
        "preqa_dataset": preqa_summary,
        "csv_reconciliation": csv_comparison,
        "final_urls_subset_of_preqa": final_urls_subset_of_preqa,
        "paper_reported_counts": paper_counts,
        "paper_count_reconciled": count_reconciled,
        "source_identity_complete": identity_complete,
        "csv_reconciled": csv_reconciled,
        "source_roster_records": len(roster),
        "source_roster_sha256": roster_sha,
        "protocol_sha256": sha256_bytes(protocol_raw),
        "candidate_inference_performed": False,
        "source_disjointness_verified": False,
        "private_anjoman_overlap": "UNKNOWN",
        "raw_review_text_uploaded": False,
        "raw_diff_hunk_uploaded": False,
        "accuracy_claim": None,
        "warnings": [
            "The paper reports one human annotator (the author) and LLM-assisted quality assurance; this is not independent multi-expert AppSec gold.",
            "The published Härtel model was trained on the full final dataset (split=1.0) and is excluded from baseline comparisons.",
            "The source roster must be compared with prior FALSUM corpora before any candidate inference.",
        ],
    }
    roster_file = {
        "schema_version": 1,
        "phase": "5CT",
        "source_repository": dataset["source_repository"],
        "source_commit": actual_commit,
        "source_roster_sha256": roster_sha,
        "records": roster,
    }
    return manifest, roster_file


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Freeze the Härtel labeled review source roster")
    parser.add_argument("--source-root", required=True, type=Path)
    parser.add_argument("--protocol", type=Path, default=DEFAULT_PROTOCOL)
    parser.add_argument("--manifest-out", required=True, type=Path)
    parser.add_argument("--roster-out", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        manifest, roster = inspect_source(args.source_root, protocol_path=args.protocol)
        args.manifest_out.parent.mkdir(parents=True, exist_ok=True)
        args.roster_out.parent.mkdir(parents=True, exist_ok=True)
        args.manifest_out.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        args.roster_out.write_text(json.dumps(roster, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
        print(json.dumps({
            "status": manifest["status"],
            "source_commit": manifest["source_commit"],
            "final_rows": manifest["final_dataset"]["rows"],
            "label_counts": manifest["final_dataset"]["label_counts"],
            "unique_repositories": manifest["final_dataset"]["unique_repositories"],
            "source_roster_sha256": manifest["source_roster_sha256"],
            "candidate_inference_performed": False,
        }, indent=2))
        return 0
    except (OSError, PreflightError, json.JSONDecodeError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"PHASE 5CT INGESTION ERROR: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
