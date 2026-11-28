"""Phase 5CP: exact reconstruction of pinned external candidate prompts.

This is an input-provenance audit only. It does not run a model, write source
code/prompts, or claim FALSUM accuracy or Telegraph ranking improvement.
"""
from __future__ import annotations

import argparse
import ast
import csv
import hashlib
import io
import json
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlparse
from urllib.request import Request, urlopen
from typing import Any

from .phase5co_ironbee_security_ingestion import (
    ROOT,
    fetch_pinned,
    git_blob_sha,
    load_protocol as load_phase5co_protocol,
)

PROTOCOL_PATH = ROOT / "data/phase5cp-ironbee-prompt-reconstruction-protocol.json"
PROTOCOL_BLOB = "d907e62256ab5ba4b45ad0bfff9a3353c6afbf0b"
API_ROOT = "https://api.github.com"
MAX_API_BYTES = 8_000_000
MAX_SOURCE_CONTENT_BYTES = 240_000
MAX_RETRIES = 3


class PromptReconstructionError(RuntimeError):
    """A pinned prompt input or source-mirror reconstruction failed."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise PromptReconstructionError(message)


def load_protocol() -> dict[str, Any]:
    raw = PROTOCOL_PATH.read_bytes()
    require(git_blob_sha(raw) == PROTOCOL_BLOB, "frozen Phase5CP protocol blob changed")
    data = json.loads(raw.decode("utf-8", "strict"))
    require(
        data.get("schema_version") == 1
        and data.get("status") == "PHASE5CP_IRONBEE_PROMPT_RECONSTRUCTION_PROTOCOL_FROZEN",
        "unexpected Phase5CP protocol identity",
    )
    require(data.get("dataset", {}).get("commit") ==
            "d7300e86b568dad527f501f50510ab5bdbff3bb5",
            "Phase5CP dataset commit changed")
    return data


def github_json(path: str, token: str) -> Any:
    require(path.startswith("/") and not path.startswith("//"), "invalid GitHub API path")
    require(bool(token.strip()), "GITHUB_TOKEN is required for source-mirror reads")
    request = Request(API_ROOT + path, headers={
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "FALSUM-Phase5CP-Prompt-Reconstruction/1.0",
    })
    for attempt in range(MAX_RETRIES + 1):
        try:
            with urlopen(request, timeout=30) as response:
                require(response.status == 200, f"GitHub API returned HTTP {response.status}: {path}")
                raw = response.read(MAX_API_BYTES + 1)
            break
        except HTTPError as exc:
            headers = exc.headers
            remaining = headers.get("X-RateLimit-Remaining") if headers else None
            rate_limited = exc.code == 429 or (
                exc.code == 403 and (remaining == "0" or
                                     (headers and headers.get("Retry-After")))
            )
            if rate_limited and attempt < MAX_RETRIES:
                retry_after = headers.get("Retry-After") if headers else None
                reset = headers.get("X-RateLimit-Reset") if headers else None
                delay = float(retry_after) if retry_after else (
                    max(1.0, min(30.0, float(reset) - time.time())) if reset else 5.0
                )
                time.sleep(delay)
                continue
            raise PromptReconstructionError(
                f"GitHub API HTTP {exc.code} for {path}; source reconstruction is incomplete"
            ) from exc
        except URLError as exc:
            raise PromptReconstructionError(
                f"GitHub API transport failure for {path}; source reconstruction is incomplete"
            ) from exc
    require(len(raw) <= MAX_API_BYTES, "GitHub API response exceeded the bounded byte cap")
    try:
        return json.loads(raw.decode("utf-8", "strict"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise PromptReconstructionError(f"invalid GitHub API JSON for {path}") from exc


def fetch_source_text(repository: str, revision: str, path: str) -> str | None:
    require(repository.startswith("code-review-benchmark/"),
            "source mirror is outside the frozen owner")
    require(revision and re.fullmatch(r"[0-9a-f]{40}", revision),
            "source mirror revision is not a full commit SHA")
    require(path and not path.startswith("/") and ".." not in Path(path).parts,
            "unsafe source file path")
    url = f"https://raw.githubusercontent.com/{repository}/{revision}/{quote(path, safe='/')}"
    request = Request(url, headers={
        "Accept": "application/octet-stream",
        "User-Agent": "FALSUM-Phase5CP-Prompt-Reconstruction/1.0",
    })
    try:
        with urlopen(request, timeout=30) as response:
            require(urlparse(response.geturl()).hostname == "raw.githubusercontent.com",
                    "source file redirected outside raw.githubusercontent.com")
            raw = response.read(MAX_SOURCE_CONTENT_BYTES + 1)
    except HTTPError as exc:
        if exc.code == 404:
            raise PromptReconstructionError(
                f"source file is missing at the pinned head: {repository}/{path}"
            ) from exc
        raise PromptReconstructionError(
            f"source file HTTP {exc.code}: {repository}/{path}"
        ) from exc
    except URLError as exc:
        raise PromptReconstructionError(
            f"source file transport failure: {repository}/{path}"
        ) from exc
    # A UTF-8 code point uses at most four bytes. More than 240,000 bytes
    # therefore cannot fit the source benchmark's 60,000-codepoint full-file cap.
    if len(raw) > MAX_SOURCE_CONTENT_BYTES:
        return None
    try:
        return raw.decode("utf-8", "strict")
    except UnicodeDecodeError:
        return None



def parse_dataset_rules(dataset_source: str, protocol: dict[str, Any]) -> set[str]:
    """Read the literal content-availability rules from the pinned upstream dataset builder."""
    tree = ast.parse(dataset_source)
    binary_extensions = None
    content_max_bytes = None
    for node in tree.body:
        if isinstance(node, ast.Assign):
            targets = [target.id for target in node.targets if isinstance(target, ast.Name)]
            value = node.value
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            targets = [node.target.id]
            value = node.value
        else:
            continue
        if "BINARY_EXT" in targets:
            binary_extensions = set(ast.literal_eval(value))
        elif "CONTENT_MAX_BYTES" in targets:
            content_max_bytes = int(ast.literal_eval(value))
    expected = set(protocol["reconstruction"]["binary_extensions"])
    require(binary_extensions == expected,
            "pinned upstream BINARY_EXT differs from Phase5CP protocol")
    require(content_max_bytes == protocol["dataset"]["dataset_content_max_bytes"],
            "pinned upstream CONTENT_MAX_BYTES differs from Phase5CP protocol")
    return binary_extensions


def is_text_path(path: str, binary_extensions: set[str]) -> bool:
    return Path(path).suffix.lower() not in binary_extensions


def should_fetch_content(source_file: dict[str, Any], binary_extensions: set[str]) -> bool:
    """Mirror crbench.dataset.fetch_pr's path/status/patch checks before fetching file content."""
    if source_file.get("status") == "removed":
        return False
    if not is_text_path(str(source_file.get("filename") or ""), binary_extensions):
        return False
    if (source_file.get("patch") is None
            and source_file.get("changes", 0) > 0
            and source_file.get("additions", 0) == 0):
        return False
    return True


def parse_settings(runs_yaml: str, expected: dict[str, int]) -> dict[str, int]:
    actual = {}
    for key in ("file_chars_max", "files_chars_budget", "patch_chars_max"):
        match = re.search(rf"(?m)^\s*{re.escape(key)}:\s*(\d+)\s*(?:#.*)?$", runs_yaml)
        require(match is not None, f"pinned runs.yaml is missing {key}")
        actual[key] = int(match.group(1))
    require(actual == expected, "pinned prompt size settings differ from frozen Phase5CP protocol")
    return actual


def numbered(content: str) -> str:
    lines = content.split("\n")
    width = len(str(len(lines)))
    return "\n".join(f"{i:>{width}} | {line}" for i, line in enumerate(lines, 1))


def reconstruct_prompt(
    pr: dict[str, Any],
    files: list[dict[str, Any]],
    source_repo: str,
    language: str,
    system_text: str,
    user_template: str,
    settings: dict[str, int],
) -> dict[str, Any]:
    full_ok = [
        row for row in files
        if row.get("content") is not None
        and len(row["content"]) <= settings["file_chars_max"]
    ]
    full_ok.sort(key=lambda row: len(row["content"]))
    budget = settings["files_chars_budget"]
    with_content: set[str] = set()
    for row in full_ok:
        size = len(row["content"])
        if budget - size >= 0:
            budget -= size
            with_content.add(row["path"])

    tick = chr(96)
    fence = tick * 3
    patch_only = [row["path"] for row in files if row["path"] not in with_content]
    cut_patches: list[str] = []
    table = ["| file | status | +/- | shown as |", "|---|---|---|---|"]
    sections = []
    for row in files:
        shown = "full content + diff" if row["path"] in with_content else "diff only"
        table.append(
            f"| {tick}{row['path']}{tick} | {row['status']} | "
            f"+{row.get('additions', 0)}/-{row.get('deletions', 0)} | {shown} |"
        )
        parts = [
            f"### {tick}{row['path']}{tick} ({row['status']}, "
            f"+{row.get('additions', 0)}/-{row.get('deletions', 0)})"
        ]
        if row.get("previous_path"):
            parts.append(f"Renamed from {tick}{row['previous_path']}{tick}.")
        if row["path"] in with_content:
            parts.append("Full content at the head (line numbers on the left):")
            parts.append(fence + "\n" + numbered(row["content"]) + "\n" + fence)
        patch = row.get("patch")
        if patch:
            if len(patch) > settings["patch_chars_max"]:
                patch = patch[:settings["patch_chars_max"]] + (
                    "\n[... patch cut here: it exceeds the prompt's patch budget ...]"
                )
                cut_patches.append(row["path"])
            parts.append("Unified diff:")
            parts.append(fence + "diff\n" + patch + "\n" + fence)
        else:
            parts.append("(no textual diff: binary or too large)")
        sections.append("\n\n".join(parts))

    user = user_template.format(
        title=pr.get("title") or "",
        repo=source_repo,
        language=language,
        base_sha=pr["base"]["sha"],
        head_sha=pr["head"]["sha"],
        description=(pr.get("body") or "").strip() or "(no description)",
        file_count=len(files),
        file_table="\n".join(table),
        files="\n\n".join(sections),
    )
    prompt = system_text + "\n\x00\n" + user
    return {
        "sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
        "chars": len(system_text) + len(user),
        "file_count": len(files),
        "full_content_file_count": len(with_content),
        "patch_only": patch_only,
        "cut_patches": cut_patches,
    }


def run_audit(
    protocol: dict[str, Any],
    token: str,
) -> dict[str, Any]:
    phase5co = load_phase5co_protocol()
    dataset = protocol["dataset"]
    require(phase5co["dataset"]["commit"] == dataset["commit"],
            "Phase5CO and Phase5CP dataset commits differ")
    require(phase5co["dataset"]["repository"] == dataset["repository"],
            "Phase5CO and Phase5CP dataset repositories differ")
    require(protocol["reconstruction"]["source_mirror_owner"] == "code-review-benchmark",
            "source mirror owner differs from the frozen protocol")
    require(protocol["reconstruction"]["source_file_content_max_bytes_for_full_reconstruction"]
            == MAX_SOURCE_CONTENT_BYTES,
            "source content cap differs from the frozen protocol")

    pinned_files = dataset["files"]
    fetched = {
        key: fetch_pinned(value["path"], value["git_blob_sha1"])
        for key, value in pinned_files.items()
    }
    system_text = fetched["system_prompt"].decode("utf-8", "strict")
    user_template = fetched["user_prompt"].decode("utf-8", "strict")
    runs_yaml = fetched["runs_config"].decode("utf-8", "strict")
    dataset_source = fetched["dataset_ingestion"].decode("utf-8", "strict")
    binary_extensions = parse_dataset_rules(dataset_source, protocol)
    settings = parse_settings(runs_yaml, dataset["run_settings"])

    # Pin the exact upstream implementation and configuration loader that
    # define the algorithm mirrored here.
    require(git_blob_sha(fetched["prompt_builder"]) ==
            pinned_files["prompt_builder"]["git_blob_sha1"],
            "pinned prompt builder blob mismatch")
    require(git_blob_sha(fetched["config_loader"]) ==
            pinned_files["config_loader"]["git_blob_sha1"],
            "pinned config loader blob mismatch")

    metadata_spec = phase5co["dataset"]["pr_metadata"]
    metadata_raw = fetch_pinned(metadata_spec["path"], metadata_spec["blob"])
    metadata_rows = list(csv.DictReader(io.StringIO(metadata_raw.decode("utf-8", "strict"))))
    metadata_by_pr = {row["pr"]: row for row in metadata_rows}
    require(len(metadata_by_pr) == len(metadata_rows),
            "pinned PR metadata contains duplicate PR IDs")

    runs_by_pr = {
        row["pr_id"]: row for row in phase5co["selection"]["candidate_runs"]
    }
    identities = phase5co["selection"]["source_identities"]
    require(len(identities) == protocol["source_roster"]["source_pr_count"] == 7,
            "Phase5CP must use exactly the frozen seven-PR Phase5CO roster")
    require(len(runs_by_pr) == 7 and set(runs_by_pr) == {row["pr_id"] for row in identities},
            "Phase5CO source identities and candidate runs do not align")

    per_pr = []
    source_file_total = 0
    for identity in identities:
        pr_id = identity["pr_id"]
        metadata = metadata_by_pr.get(pr_id)
        candidate_spec = runs_by_pr[pr_id]
        require(metadata is not None, f"pinned PR metadata missing: {pr_id}")

        mirror_match = re.fullmatch(
            r"https://github\.com/(code-review-benchmark/[A-Za-z0-9_.-]+)/pull/(\d+)",
            identity["mirror_pr_url"],
        )
        require(mirror_match is not None, f"invalid frozen mirror PR URL: {pr_id}")
        mirror_repo, pr_number = mirror_match.group(1), int(mirror_match.group(2))

        pr = github_json(f"/repos/{mirror_repo}/pulls/{pr_number}", token)
        require(isinstance(pr, dict), f"mirror PR metadata is not an object: {pr_id}")
        require(pr.get("base", {}).get("sha") == identity["base"]
                and pr.get("head", {}).get("sha") == identity["head"],
                f"mirror PR base/head changed: {pr_id}")
        require(pr.get("head", {}).get("repo", {}).get("full_name") == mirror_repo,
                f"mirror PR repository identity changed: {pr_id}")
        require(pr.get("title") == metadata["title"],
                f"mirror PR title differs from pinned dataset metadata: {pr_id}")

        file_payload = github_json(
            f"/repos/{mirror_repo}/pulls/{pr_number}/files?per_page=100",
            token,
        )
        require(isinstance(file_payload, list), f"mirror PR files response is not a list: {pr_id}")
        expected_file_count = int(metadata["changed_files"])
        require(pr.get("changed_files") == expected_file_count,
                f"mirror PR changed-file count differs from pinned metadata: {pr_id}")
        require(len(file_payload) == expected_file_count and len(file_payload) < 100,
                f"mirror PR changed-file count mismatch or pagination required: {pr_id}")

        files: list[dict[str, Any]] = []
        for source_file in file_payload:
            path = source_file.get("filename")
            require(isinstance(path, str) and path,
                    f"mirror PR contains an invalid filename: {pr_id}")
            status = source_file.get("status")
            content = None
            if should_fetch_content(source_file, binary_extensions):
                size = source_file.get("size")
                if not isinstance(size, int) or size <= MAX_SOURCE_CONTENT_BYTES:
                    content = fetch_source_text(mirror_repo, identity["head"], path)
            files.append({
                "path": path,
                "status": status,
                "additions": source_file.get("additions", 0),
                "deletions": source_file.get("deletions", 0),
                "previous_path": source_file.get("previous_filename"),
                "patch": source_file.get("patch"),
                "content": content,
            })
        source_file_total += len(files)

        run_raw = fetch_pinned(candidate_spec["path"], candidate_spec["blob"])
        run_data = json.loads(run_raw.decode("utf-8", "strict"))
        run_prompt = run_data.get("prompt")
        require(isinstance(run_prompt, dict), f"candidate prompt metadata missing: {pr_id}")
        require(run_prompt.get("sha") == candidate_spec["prompt_sha"],
                f"candidate prompt SHA differs from Phase5CO roster: {pr_id}")

        rebuilt = reconstruct_prompt(
            pr, files, metadata["source_repo"], metadata["language"],
            system_text, user_template, settings,
        )
        checks = {
            "prompt_sha_match": rebuilt["sha256"][:16] == run_prompt["sha"],
            "prompt_chars_match": rebuilt["chars"] == run_prompt.get("chars"),
            "patch_only_match": rebuilt["patch_only"] == run_prompt.get("patch_only"),
            "cut_patches_match": rebuilt["cut_patches"] == run_prompt.get("cut_patches"),
            "changed_file_count_match": rebuilt["file_count"] == expected_file_count,
        }
        per_pr.append({
            "pr_id": pr_id,
            "mirror_repository": mirror_repo,
            "mirror_pr_number": pr_number,
            "base_head_verified": True,
            "candidate_prompt_sha_prefix": run_prompt["sha"],
            "reconstructed_prompt_sha256": rebuilt["sha256"],
            "reconstructed_prompt_sha_prefix": rebuilt["sha256"][:16],
            "candidate_prompt_chars": run_prompt.get("chars"),
            "reconstructed_prompt_chars": rebuilt["chars"],
            "candidate_patch_only": run_prompt.get("patch_only"),
            "reconstructed_patch_only": rebuilt["patch_only"],
            "candidate_cut_patches": run_prompt.get("cut_patches"),
            "reconstructed_cut_patches": rebuilt["cut_patches"],
            "changed_file_count": expected_file_count,
            "full_content_file_count": rebuilt["full_content_file_count"],
            "checks": checks,
            "exact_prompt_match": all(checks.values()),
        })
        time.sleep(0.15)

    exact = sum(row["exact_prompt_match"] for row in per_pr)
    return {
        "status": "ALL_SEVEN_PROMPTS_RECONSTRUCTED_EXACTLY" if exact == 7
                  else "PROMPT_RECONSTRUCTION_MISMATCH",
        "audited_at_utc": datetime.now(timezone.utc).isoformat(),
        "dataset_repository": dataset["repository"],
        "dataset_commit": dataset["commit"],
        "source_pr_count": len(per_pr),
        "candidate_response_run_count": len(runs_by_pr),
        "exact_prompt_reconstruction_count": exact,
        "source_file_count": source_file_total,
        "prompt_builder_git_blob_sha1": pinned_files["prompt_builder"]["git_blob_sha1"],
        "system_prompt_git_blob_sha1": pinned_files["system_prompt"]["git_blob_sha1"],
        "user_prompt_git_blob_sha1": pinned_files["user_prompt"]["git_blob_sha1"],
        "runs_config_git_blob_sha1": pinned_files["runs_config"]["git_blob_sha1"],
        "dataset_ingestion_git_blob_sha1": pinned_files["dataset_ingestion"]["git_blob_sha1"],
        "per_pr": per_pr,
        "raw_prompts_written": False,
        "raw_source_code_written": False,
        "raw_candidate_responses_written": False,
        "model_inference_performed": False,
        "paid_calls_permitted": False,
        "telegraph_eligible": False,
        "limits": protocol["interpretation_limits"],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    protocol = load_protocol()
    report = run_audit(protocol, os.environ.get("GITHUB_TOKEN", ""))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n",
                        encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "source_pr_count": report["source_pr_count"],
        "exact_prompt_reconstruction_count": report["exact_prompt_reconstruction_count"],
        "source_file_count": report["source_file_count"],
        "model_inference_performed": report["model_inference_performed"],
        "telegraph_eligible": report["telegraph_eligible"],
    }, sort_keys=True))
    return 0 if report["status"] == "ALL_SEVEN_PROMPTS_RECONSTRUCTED_EXACTLY" else 1


if __name__ == "__main__":
    raise SystemExit(main())
