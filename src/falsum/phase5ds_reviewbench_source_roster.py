"""Build the frozen Phase5DS ReviewBench source roster; no model inference."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import tempfile
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from .phase5cn_reviewbench_source_disjointness import (
    ReviewBenchDisjointnessError,
    build_queries,
    github_get_json,
    scan_git_history,
)

ROOT = Path(__file__).resolve().parents[2]
PROTOCOL_PATH = ROOT / "data/phase5ds-reviewbench-security-transfer-protocol.json"
PROTOCOL_BLOB = "0d6886ee747b26a76b8b1f4cb423d90a8d856de7"
DATASET_REPOSITORY = "review-bench/ReviewBench"
DATASET_COMMIT = "86b8fd643e7bbcf41d1cdddd54cc450a420075d1"
MANIFEST_BLOB = "c12d9f760bd4d79965e5870eb860cbcf78c07c9a"
LICENSE_BLOB = "53be16002bd0976419b159a7b34bde80d9eaf6ec"
LICENSE_ALLOWLIST = frozenset({"MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC"})
REPO_URL_RE = re.compile(r"https?://github\.com/([^/\s?#]+)/([^/\s?#]+)", re.I)
SSH_URL_RE = re.compile(r"git@github\.com:([^/:\s]+)/([^/:\s]+)", re.I)
OWNER_REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
STATUS = "PHASE5DS_SOURCE_ROSTER_FROZEN_NO_CANDIDATE_INFERENCE"
MAX_JSON_BYTES = 5_000_000
ISSUE_DELAY_SECONDS = 2.5


class RosterError(RuntimeError):
    """A pinned source, license or identity invariant failed closed."""


def need(condition: bool, message: str) -> None:
    if not condition:
        raise RosterError(message)


def git_blob(raw: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()


def canonical_repo(value: str) -> str:
    value = value.strip()
    if value.startswith(("https://github.com/", "http://github.com/")):
        parts = urlparse(value).path.strip("/").split("/")
        value = "/".join(parts[:2])
    elif value.startswith("git@github.com:"):
        value = value.split(":", 1)[1].split("#", 1)[0]
    value = value.removesuffix(".git").strip("/")
    need(OWNER_REPO_RE.fullmatch(value) is not None, f"invalid GitHub repository identity: {value!r}")
    owner, name = value.split("/", 1)
    return owner.lower() + "/" + name.lower()


def _git(root: Path, *args: str) -> bytes:
    try:
        result = subprocess.run(
            ["git", *args], cwd=root, check=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
    except (OSError, subprocess.CalledProcessError) as exc:
        raise RosterError(f"Git command failed: {args[0] if args else 'unknown'}") from exc
    return result.stdout


def load_protocol(root: Path = ROOT) -> dict[str, Any]:
    raw = PROTOCOL_PATH.read_bytes()
    need(git_blob(raw) == PROTOCOL_BLOB, "frozen Phase5DS protocol Git blob changed")
    protocol = json.loads(raw.decode("utf-8", "strict"))
    need(protocol.get("status") ==
         "PHASE5DS_REVIEWBENCH_SECURITY_TRANSFER_FROZEN_BEFORE_ROSTER_OR_CANDIDATE_IMPLEMENTATION",
         "unexpected Phase5DS protocol status")
    need(protocol.get("freeze_base_commit") == "acec64a7832c6c19711a5367e1dbd5843de3019c",
         "Phase5DS pre-roster cutoff changed")
    need(protocol.get("candidate_training_performed") is False
         and protocol.get("candidate_inference_performed") is False
         and protocol.get("official_submission_performed") is False,
         "Phase5DS protocol no longer freezes candidate work")
    dataset = protocol["dataset"]
    need(dataset.get("repository") == DATASET_REPOSITORY
         and dataset.get("commit") == DATASET_COMMIT
         and dataset.get("full_manifest_git_blob_sha1") == MANIFEST_BLOB
         and dataset.get("license_git_blob_sha1") == LICENSE_BLOB,
         "Phase5DS external dataset pin changed")
    need(set(protocol["selection"]["license_allowlist"]) == LICENSE_ALLOWLIST,
         "Phase5DS source license allowlist changed")
    return protocol


def golden_path(row: dict[str, Any]) -> str:
    nwo = row.get("nwo")
    head = row.get("head")
    pr_number = row.get("pr_number")
    need(isinstance(nwo, str) and OWNER_REPO_RE.fullmatch(nwo) is not None,
         "manifest row has an invalid nwo")
    need(isinstance(head, str) and re.fullmatch(r"[0-9a-f]{40}", head) is not None,
         "manifest row has an invalid head SHA")
    need(type(pr_number) is int and pr_number > 0, "manifest row has an invalid PR number")
    return f"golden/{nwo.replace('/', '_')}_{pr_number}-{head[:8]}.json"


def split_for_repo(repo: str, protocol: dict[str, Any]) -> str:
    split = protocol["split"]
    digest = hashlib.sha256(
        (split["split_salt"] + "|" + canonical_repo(repo)).encode("utf-8")
    ).hexdigest()
    bucket = int(digest[:8], 16) % 100
    if bucket < 60:
        return "train"
    if bucket < 80:
        return "development"
    return "test"


def _walk_repo_values(value: Any, key: str | None = None):
    if isinstance(value, dict):
        for child_key, child in value.items():
            yield from _walk_repo_values(child, str(child_key))
        return
    if isinstance(value, list):
        for child in value:
            yield from _walk_repo_values(child, key)
        return
    if not isinstance(value, str):
        return
    for match in REPO_URL_RE.finditer(value):
        owner, name = match.group(1), match.group(2).removesuffix(".git")
        if owner.lower() != "advisories":
            yield owner.lower() + "/" + name.lower()
    for match in SSH_URL_RE.finditer(value):
        owner, name = match.group(1), match.group(2).removesuffix(".git")
        yield owner.lower() + "/" + name.lower()
    if key in {"repo", "repository", "source_repo", "nwo", "repository_full_name",
               "source_repository", "mirror_repository"} and OWNER_REPO_RE.fullmatch(value.strip()):
        yield canonical_repo(value)


def prior_repository_inventory(root: Path, cutoff: str) -> set[str]:
    """Collect exact repository identities from every JSON file under data/ at the frozen cutoff."""
    names = _git(root, "ls-tree", "-r", "--name-only", cutoff, "data").decode("utf-8", "strict").splitlines()
    inventory: set[str] = set()
    for name in names:
        if not name.endswith(".json"):
            continue
        raw = _git(root, "show", f"{cutoff}:{name}")
        if len(raw) > MAX_JSON_BYTES or b"\0" in raw:
            continue
        try:
            document = json.loads(raw.decode("utf-8", "strict"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            continue
        inventory.update(_walk_repo_values(document))
    inventory.discard(DATASET_REPOSITORY.lower())
    return inventory


def security_rows(document: dict[str, Any], repo: str, pr_number: int,
                  golden_path_value: str, golden_blob: str) -> list[dict[str, Any]]:
    findings = document.get("findings")
    need(isinstance(findings, list), "golden file has no findings array")
    output = []
    for index, finding in enumerate(findings):
        if not isinstance(finding, dict):
            continue
        if finding.get("category") != "security" or finding.get("tp_fp") not in ("tp", "fp"):
            continue
        title = finding.get("title") if isinstance(finding.get("title"), str) else ""
        message = finding.get("message") if isinstance(finding.get("message"), str) else (
            finding.get("text") if isinstance(finding.get("text"), str) else ""
        )
        file_path = finding.get("file") if isinstance(finding.get("file"), str) else (
            finding.get("path") if isinstance(finding.get("path"), str) else None
        )
        start = finding.get("start_line")
        end = finding.get("end_line")
        start = start if type(start) is int and start > 0 else None
        end = end if type(end) is int and end > 0 else start
        text_hash = hashlib.sha256((title + "\n" + message).encode("utf-8")).hexdigest()
        finding_id = hashlib.sha256(
            f"{repo}#{pr_number}|{golden_path_value}|{index}|{text_hash}".encode("utf-8")
        ).hexdigest()
        output.append({
            "finding_id": finding_id,
            "finding_index": index,
            "label": finding["tp_fp"],
            "finding_text_sha256": text_hash,
            "title_present": bool(title.strip()),
            "message_present": bool(message.strip()),
            "file": file_path,
            "start_line": start,
            "end_line": end,
            "scope": finding.get("scope") if isinstance(finding.get("scope"), str) else None,
            "severity": finding.get("severity") if isinstance(finding.get("severity"), str) else None,
            "producer": finding.get("producer") if isinstance(finding.get("producer"), str) else None,
            "golden_git_blob_sha1": golden_blob,
        })
    return output


def detect_spdx(raw: bytes) -> str | None:
    """Recognize only a single allowlisted SPDX identifier or standard full license text."""
    text = raw.decode("utf-8", "replace")
    header = re.findall(
        r"SPDX-License-Identifier:\s*([A-Za-z0-9.+-]+(?:\s+(?:AND|OR)\s+[A-Za-z0-9.+-]+)*)",
        text[:20_000],
        flags=re.IGNORECASE,
    )
    if header:
        values = {value.strip() for value in header}
        if len(values) == 1:
            value = next(iter(values))
            return value if value in LICENSE_ALLOWLIST else None
        return None
    if (
        "Permission is hereby granted, free of charge, to any person obtaining a copy" in text
        and "THE SOFTWARE IS PROVIDED" in text
    ):
        return "MIT"
    if "Apache License" in text and "Version 2.0, January 2004" in text:
        return "Apache-2.0"
    if (
        "Permission to use, copy, modify, and/or distribute this software" in text
        and "THE SOFTWARE IS PROVIDED" in text
    ):
        return "ISC"
    if (
        "Redistribution and use in source and binary forms" in text
        and "following conditions are met" in text
    ):
        return "BSD-3-Clause" if "Neither the name" in text else "BSD-2-Clause"
    return None


def _mirror_license(
    mirror_repo: str,
    head: str,
    temp_root: Path,
    mirror_dirs: dict[str, Path],
) -> dict[str, str] | None:
    repo_dir = mirror_dirs.get(mirror_repo)
    if repo_dir is None:
        repo_dir = temp_root / mirror_repo.replace("/", "__")
        repo_dir.mkdir(parents=True, exist_ok=True)
        _git(repo_dir, "init", "-q")
        _git(repo_dir, "remote", "add", "origin", f"https://github.com/{mirror_repo}.git")
        mirror_dirs[mirror_repo] = repo_dir
    try:
        _git(repo_dir, "fetch", "--depth=1", "--filter=blob:none", "origin", head)
        _git(repo_dir, "cat-file", "-e", f"{head}^{{commit}}")
        root_paths = _git(repo_dir, "ls-tree", "--name-only", head).decode(
            "utf-8", "strict"
        ).splitlines()
    except RosterError:
        return None
    allowed_names = {"license", "license.md", "license.txt", "copying"}
    candidates = [name for name in root_paths if name.lower() in allowed_names]
    if not candidates:
        return None
    recognized = []
    for path in candidates:
        try:
            raw = _git(repo_dir, "show", f"{head}:{path}")
            spdx = detect_spdx(raw)
            blob = _git(repo_dir, "rev-parse", f"{head}:{path}").decode(
                "ascii", "strict"
            ).strip()
        except RosterError:
            return None
        if spdx is None or spdx not in LICENSE_ALLOWLIST or git_blob(raw) != blob:
            return None
        recognized.append({
            "spdx_id": spdx,
            "license_path": path,
            "license_blob_sha1": blob,
        })
    if not recognized or len({row["spdx_id"] for row in recognized}) != 1:
        return None
    return sorted(recognized, key=lambda row: (row["license_path"] != "LICENSE", row["license_path"]))[0]


def _identity_rows(tasks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [{
        "repo": task["repo_url"],
        "pr_number": task["pr_number"],
        "base": task["base"],
        "head": task["head"],
    } for task in tasks]


def _source_identity_audit(tasks: list[dict[str, Any]], token: str, root: Path,
                            cutoff: str) -> tuple[dict[str, Any], set[str]]:
    identities = _identity_rows(tasks)
    history = scan_git_history(
        identities, cutoff_sha=cutoff, repo_dir=root, max_blob_bytes=5_000_000
    )
    matched_repos: set[str] = set()
    for match in history.get("blob_matches", []) + history.get("commit_message_matches", []):
        source = match.get("source", "")
        repo = source.split("#", 1)[0]
        if repo:
            matched_repos.add(canonical_repo(repo))

    query_protocol = {"selection": {"source_identities": identities}}
    queries = build_queries(query_protocol)
    issue_results = []
    issue_matched_repos: set[str] = set()
    for index, query in enumerate(queries):
        payload = github_get_json("/search/issues", token, query=query["query"])
        total = payload.get("total_count")
        items = payload.get("items")
        incomplete = payload.get("incomplete_results")
        need(type(total) is int and total >= 0 and isinstance(items, list)
             and type(incomplete) is bool, "GitHub issue search returned an invalid shape")
        need(not incomplete and total <= len(items),
             "GitHub issue search was incomplete or truncated; source roster withheld")
        if total:
            issue_matched_repos.add(canonical_repo(query["repo"]))
        issue_results.append({
            "source": query["source"],
            "total_count": total,
            "incomplete_results": incomplete,
            "truncated": total > len(items),
            "items": [{
                "number": item.get("number"),
                "html_url": item.get("html_url"),
                "is_pull_request": "pull_request" in item,
            } for item in items],
        })
        if index + 1 < len(queries):
            time.sleep(ISSUE_DELAY_SECONDS)

    matched_repos = matched_repos | issue_matched_repos
    audit = {
        "history_cutoff_commit": cutoff,
        "history_scan": {
            "commit_count": history.get("commit_count"),
            "git_object_count": history.get("git_object_count"),
            "eligible_text_blobs_scanned": history.get("eligible_text_blobs_scanned"),
            "skipped_large_blobs": history.get("skipped_large_blobs"),
            "skipped_binary_blobs": history.get("skipped_binary_blobs"),
            "skipped_non_utf8_blobs": history.get("skipped_non_utf8_blobs"),
            "blob_match_count": history.get("blob_match_count"),
            "commit_message_match_count": history.get("commit_message_match_count"),
        },
        "issue_query_count": len(queries),
        "issue_search_hit_count_across_queries_not_deduplicated": sum(row["total_count"] for row in issue_results),
        "issue_results": issue_results,
        "repositories_with_exact_identity_hits": sorted(matched_repos),
        "status": ("EXACT_IDENTITY_MATCHES_EXCLUDED" if matched_repos else "NO_EXACT_MATCHES_IN_SCANNED_PRE_FREEZE_HISTORY_OR_SEARCHABLE_ISSUES"),
        "complete_source_identity_proof": False,
        "private_anjoman_overlap": "UNKNOWN",
        "semantic_alias_or_fork_overlap": "NOT_PROVEN",
    }
    return audit, matched_repos


def build_roster(dataset_dir: Path, token: str, root: Path = ROOT) -> dict[str, Any]:
    protocol = load_protocol(root)
    dataset_dir = Path(dataset_dir)
    head = _git(dataset_dir, "rev-parse", "HEAD").decode("ascii").strip()
    need(head == DATASET_COMMIT, "ReviewBench checkout is not the frozen dataset commit")

    manifest_raw = (dataset_dir / "corpus/manifest.json").read_bytes()
    license_raw = (dataset_dir / "LICENSE").read_bytes()
    need(git_blob(manifest_raw) == MANIFEST_BLOB, "ReviewBench full manifest blob changed")
    need(git_blob(license_raw) == LICENSE_BLOB, "ReviewBench MIT license blob changed")
    manifest = json.loads(manifest_raw.decode("utf-8", "strict"))
    need(isinstance(manifest, list) and len(manifest) == 219
         and len({row.get("nwo") for row in manifest}) == 187,
         "ReviewBench full manifest task/repository counts changed")

    prior = prior_repository_inventory(root, protocol["freeze_base_commit"])
    tasks_by_repo: dict[str, list[dict[str, Any]]] = defaultdict(list)
    exclusions: list[dict[str, Any]] = []
    for row in manifest:
        path = golden_path(row)
        raw = (dataset_dir / path).read_bytes()
        golden_blob = git_blob(raw)
        document = json.loads(raw.decode("utf-8", "strict"))
        repo = canonical_repo(row["nwo"])
        pr = document.get("pr")
        need(isinstance(pr, dict)
             and canonical_repo(pr.get("repo", "")) == repo
             and pr.get("pr_number") == row["pr_number"]
             and pr.get("base") == row["base"]
             and pr.get("head") == row["head"],
             f"golden source identity differs from manifest: {path}")
        findings = security_rows(document, repo, row["pr_number"], path, golden_blob)
        if not findings:
            continue
        if repo in prior:
            exclusions.append({
                "repo": repo, "pr_number": row["pr_number"],
                "reason": "repository_identity_appears_in_pre_freeze_falsum_data_inventory",
                "security_findings": len(findings),
            })
            continue
        owner, name = row["nwo"].split("/", 1)
        mirror_repo = owner + "_" + name
        tasks_by_repo[repo].append({
            "repo": repo,
            "repo_url": "https://github.com/" + row["nwo"],
            "pr_number": row["pr_number"],
            "base": row["base"],
            "head": row["head"],
            "golden_path": path,
            "golden_git_blob_sha1": golden_blob,
            "mirror_repo": mirror_repo,
            "findings": findings,
        })

    license_excluded: set[str] = set()
    licensed_tasks: list[dict[str, Any]] = []
    license_cache: dict[tuple[str, str], dict[str, str] | None] = {}
    with tempfile.TemporaryDirectory(prefix="phase5ds-source-mirrors-") as mirror_tmp:
        mirror_root = Path(mirror_tmp)
        mirror_dirs: dict[str, Path] = {}
        for repo in sorted(tasks_by_repo):
            tasks = tasks_by_repo[repo]
            repo_licenses = []
            for task in tasks:
                key = (task["mirror_repo"], task["head"])
                if key not in license_cache:
                    license_cache[key] = _mirror_license(
                        task["mirror_repo"], task["head"], mirror_root, mirror_dirs
                    )
                info = license_cache[key]
                if info is None or info["spdx_id"] not in LICENSE_ALLOWLIST:
                    repo_licenses = []
                    license_excluded.add(repo)
                    break
                repo_licenses.append(info)
            if repo in license_excluded:
                exclusions.append({
                    "repo": repo,
                    "reason": "source_license_missing_unknown_ambiguous_or_not_in_frozen_allowlist",
                    "security_findings": sum(len(task["findings"]) for task in tasks),
                })
                continue
            for task, info in zip(tasks, repo_licenses):
                licensed_tasks.append({**task, "source_license": info})

    audit, identity_hits = _source_identity_audit(
        licensed_tasks, token, root, protocol["freeze_base_commit"]
    )
    eligible_tasks = [
        task for task in licensed_tasks if task["repo"] not in identity_hits
    ]
    for repo in sorted(identity_hits):
        exclusions.append({
            "repo": repo,
            "reason": "exact_repository_pr_or_commit_identity_found_in_pre_freeze_history_or_issues",
            "security_findings": sum(
                len(task["findings"]) for task in licensed_tasks if task["repo"] == repo
            ),
        })

    eligible_repos = sorted({task["repo"] for task in eligible_tasks})
    splits = {repo: split_for_repo(repo, protocol) for repo in eligible_repos}
    source_identities = []
    findings_out = []
    for task in sorted(eligible_tasks, key=lambda x: (x["repo"], x["pr_number"])):
        split = splits[task["repo"]]
        tp = sum(row["label"] == "tp" for row in task["findings"])
        fp = sum(row["label"] == "fp" for row in task["findings"])
        source_identities.append({
            "repo": task["repo"],
            "pr_number": task["pr_number"],
            "base": task["base"],
            "head": task["head"],
            "golden_path": task["golden_path"],
            "golden_git_blob_sha1": task["golden_git_blob_sha1"],
            "mirror_repository": "review-bench/" + task["mirror_repo"],
            "source_license_spdx": task["source_license"]["spdx_id"],
            "source_license_path": task["source_license"]["license_path"],
            "source_license_blob_sha1": task["source_license"]["license_blob_sha1"],
            "split": split,
            "security_findings": len(task["findings"]),
            "tp": tp,
            "fp": fp,
        })
        for finding in task["findings"]:
            findings_out.append({
                "finding_id": finding["finding_id"],
                "repo": task["repo"],
                "pr_number": task["pr_number"],
                "golden_path": task["golden_path"],
                "golden_git_blob_sha1": task["golden_git_blob_sha1"],
                "finding_index": finding["finding_index"],
                "label": finding["label"],
                "finding_text_sha256": finding["finding_text_sha256"],
                "title_present": finding["title_present"],
                "message_present": finding["message_present"],
                "file": finding["file"],
                "start_line": finding["start_line"],
                "end_line": finding["end_line"],
                "scope": finding["scope"],
                "severity": finding["severity"],
                "producer": finding["producer"],
                "split": split,
            })

    counts = {
        "full_manifest_tasks": len(manifest),
        "full_manifest_repositories": len({row["nwo"] for row in manifest}),
        "security_prs_after_prior_inventory_exclusion": sum(len(tasks) for tasks in tasks_by_repo.values()),
        "security_repositories_after_prior_inventory_exclusion": len(tasks_by_repo),
        "security_findings_after_prior_inventory_exclusion": sum(
            len(task["findings"]) for tasks in tasks_by_repo.values() for task in tasks
        ),
        "eligible_source_repositories": len(eligible_repos),
        "eligible_source_prs": len(source_identities),
        "eligible_security_findings": len(findings_out),
        "eligible_tp": sum(row["label"] == "tp" for row in findings_out),
        "eligible_fp": sum(row["label"] == "fp" for row in findings_out),
        "excluded_repository_count": len({row["repo"] for row in exclusions}),
    }
    split_counts = {}
    for split in ("train", "development", "test"):
        selected = [row for row in findings_out if row["split"] == split]
        split_counts[split] = {
            "repositories": len({row["repo"] for row in selected}),
            "prs": len({(row["repo"], row["pr_number"]) for row in selected}),
            "findings": len(selected),
            "tp": sum(row["label"] == "tp" for row in selected),
            "fp": sum(row["label"] == "fp" for row in selected),
        }
    minimums = protocol["selection"]["minimums"]
    need(counts["eligible_source_repositories"] >= minimums["eligible_source_repositories"],
         "source-disjoint licensed cohort is below the frozen repository minimum")
    need(split_counts["test"]["repositories"] >= minimums["test_source_repositories"]
         and split_counts["test"]["findings"] >= minimums["test_findings"]
         and split_counts["test"]["tp"] >= minimums["test_positive_findings"]
         and split_counts["test"]["fp"] >= minimums["test_negative_findings"],
         "precommitted source-disjoint test partition is below frozen sample minimums")

    result = {
        "schema_version": 1,
        "status": STATUS,
        "protocol_git_blob_sha1": PROTOCOL_BLOB,
        "dataset": {
            "repository": DATASET_REPOSITORY,
            "commit": DATASET_COMMIT,
            "manifest_git_blob_sha1": MANIFEST_BLOB,
            "license_git_blob_sha1": LICENSE_BLOB,
        },
        "selection": {
            "rule": protocol["selection"]["inclusion"],
            "license_allowlist": sorted(LICENSE_ALLOWLIST),
            "prior_inventory_repository_count": len(prior),
            "prior_inventory_sha256": hashlib.sha256(
                "\n".join(sorted(prior)).encode("utf-8")
            ).hexdigest(),
        },
        "source_disjointness": audit,
        "counts": counts,
        "split_counts": split_counts,
        "source_identities": source_identities,
        "findings": findings_out,
        "exclusions": sorted(exclusions, key=lambda x: (x["repo"], x.get("pr_number", 0), x["reason"])),
        "candidate_training_performed": False,
        "candidate_inference_performed": False,
        "raw_source_or_finding_text_stored": False,
        "official_submission_performed": False,
    }
    canonical = json.dumps(result, sort_keys=True, separators=(",", ":")).encode("utf-8")
    result["roster_sha256"] = hashlib.sha256(canonical).hexdigest()
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--token-env", default="GITHUB_TOKEN")
    args = parser.parse_args(argv)
    token = os.environ.get(args.token_env, "")
    need(bool(token.strip()), f"{args.token_env} is required for read-only GitHub license and identity checks")
    result = build_roster(args.dataset, token)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    temporary = args.out.with_suffix(args.out.suffix + ".tmp")
    temporary.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    temporary.replace(args.out)
    print(json.dumps({
        "status": result["status"],
        "roster_sha256": result["roster_sha256"],
        "counts": result["counts"],
        "split_counts": result["split_counts"],
        "candidate_training_performed": False,
        "candidate_inference_performed": False,
        "raw_source_or_finding_text_stored": False,
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
