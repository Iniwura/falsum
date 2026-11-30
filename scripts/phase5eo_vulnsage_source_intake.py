#!/usr/bin/env python3
"""Verify the frozen VulnSage-to-Linux source intake without downloading its LFS database.

This is an ingestion/compatibility check only. It deliberately does not score a
model, infer missing answer labels, or copy Linux source code into this repo.
"""
from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import io
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PROTOCOL = ROOT / "data/phase5eo/vulnsage-source-intake-v1.json"
USER_AGENT = "FALSUM-Phase5EO-source-intake/1.0"
MAX_RESPONSE_BYTES = 2_000_000


class IntakeError(RuntimeError):
    pass


def git_blob_sha(raw: bytes) -> str:
    header = b"blob " + str(len(raw)).encode("ascii") + b"\0"
    return hashlib.sha1(header + raw).hexdigest()


def _get(url: str, *, accept: str = "application/vnd.github+json") -> bytes:
    request = Request(url, headers={"Accept": accept, "User-Agent": USER_AGENT})
    try:
        with urlopen(request, timeout=30) as response:
            if response.status != 200:
                raise IntakeError(f"HTTP {response.status} for {url}")
            raw = response.read(MAX_RESPONSE_BYTES + 1)
    except (HTTPError, URLError, TimeoutError) as exc:
        raise IntakeError(f"source fetch failed for {url}: {type(exc).__name__}: {exc}") from exc
    if len(raw) > MAX_RESPONSE_BYTES:
        raise IntakeError(f"source response exceeds {MAX_RESPONSE_BYTES} bytes: {url}")
    return raw


def _contents_api_url(dataset: dict, path: str) -> str:
    return (
        f"https://api.github.com/repos/{dataset['repository']}/contents/{path}"
        f"?ref={dataset['commit']}"
    )


def _api_url(repository: str, commit: str) -> str:
    return f"https://api.github.com/repos/{repository}/commits/{commit}"


def _fetch_repo_file(dataset: dict, path: str, expected_blob_sha: str) -> bytes:
    raw = _get(_contents_api_url(dataset, path))
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise IntakeError(f"invalid GitHub Contents API response for {path}") from exc
    if payload.get("sha") != expected_blob_sha or payload.get("encoding") != "base64":
        raise IntakeError(f"pinned Git blob/encoding mismatch for {path}")
    try:
        content = base64.b64decode(payload.get("content", ""), validate=False)
    except (ValueError, TypeError) as exc:
        raise IntakeError(f"invalid base64 content for {path}") from exc
    if git_blob_sha(content) != expected_blob_sha:
        raise IntakeError(f"decoded Git blob SHA mismatch for {path}")
    return content


def _parse_csv(raw: bytes) -> list[dict[str, str]]:
    try:
        text = raw.decode("utf-8-sig", errors="strict")
    except UnicodeDecodeError as exc:
        raise IntakeError("dataset CSV is not valid UTF-8") from exc
    reader = csv.DictReader(io.StringIO(text, newline=""))
    expected = ["COMMIT_HASH", "VULNERABILITY_CVE", "VULNERABILITY_CWE", "PROJECT"]
    if reader.fieldnames != expected:
        raise IntakeError(f"unexpected CSV header: {reader.fieldnames!r}")
    rows: list[dict[str, str]] = []
    for line_number, row in enumerate(reader, start=2):
        if None in row or any(row.get(key) is None for key in expected):
            raise IntakeError(f"malformed CSV row at line {line_number}")
        rows.append({
            "commit": row["COMMIT_HASH"].strip().lower(),
            "cve": row["VULNERABILITY_CVE"].strip().upper(),
            "cwe": row["VULNERABILITY_CWE"].strip().upper(),
            "project": row["PROJECT"].strip().lower(),
        })
    return rows


def _validate_csv_rows(rows: list[dict[str, str]], protocol: dict) -> None:
    records = protocol["records"]
    expected = [
        {"commit": r["commit"], "cve": r["cve"], "cwe": r["cwe"], "project": r["project"]}
        for r in records
    ]
    if rows != expected:
        raise IntakeError("pinned source CSV rows/order differ from the frozen protocol")
    if not rows:
        raise IntakeError("source CSV contains no rows")
    if len({r["cve"] for r in rows}) != len(rows):
        raise IntakeError("duplicate CVE in source CSV")
    if len({r["commit"] for r in rows}) != len(rows):
        raise IntakeError("duplicate commit SHA in source CSV")
    for row in rows:
        if not re.fullmatch(r"CVE-\d{4}-\d{4,}", row["cve"]):
            raise IntakeError(f"invalid CVE identifier: {row['cve']}")
        if not re.fullmatch(r"CWE-\d+", row["cwe"]):
            raise IntakeError(f"invalid CWE identifier: {row['cwe']}")
        if not re.fullmatch(r"[0-9a-f]{40}", row["commit"]):
            raise IntakeError(f"invalid Git commit SHA: {row['commit']}")
        if row["project"] != "linux":
            raise IntakeError(f"unexpected project in frozen cohort: {row['project']}")


def _verify_license_and_lfs_pointer(dataset: dict) -> dict:
    readme = _fetch_repo_file(dataset, dataset["readme_path"], dataset["readme_git_blob_sha"])
    readme_text = readme.decode("utf-8", errors="strict")
    if "Creative Commons Attribution 4.0 International License (CC BY 4.0)" not in readme_text:
        raise IntakeError("pinned README no longer declares the dataset CC BY 4.0 grant")

    gitattributes = _fetch_repo_file(
        dataset, dataset["gitattributes_path"], dataset["gitattributes_git_blob_sha"]
    )
    if "vulnerability_dataset/database/database.sqlite filter=lfs" not in gitattributes.decode("utf-8"):
        raise IntakeError("pinned .gitattributes no longer marks the SQLite file as LFS")

    pointer_info = dataset["lfs_database"]
    pointer = _fetch_repo_file(dataset, pointer_info["path"], pointer_info["pointer_git_blob_sha"])
    pointer_text = pointer.decode("ascii", errors="strict")
    expected_pointer = (
        "version https://git-lfs.github.com/spec/v1\n"
        f"oid sha256:{pointer_info['lfs_oid']}\n"
        f"size {pointer_info['size_bytes']}\n"
    )
    if pointer_text != expected_pointer:
        raise IntakeError("VulnSage SQLite LFS pointer differs from the frozen manifest")

    return {
        "readme_git_blob_sha": git_blob_sha(readme),
        "declared_dataset_license": dataset["declared_dataset_license"],
        "lfs_pointer_git_blob_sha": git_blob_sha(pointer),
        "lfs_oid": pointer_info["lfs_oid"],
        "lfs_size_bytes": pointer_info["size_bytes"],
        "full_lfs_database_downloaded": False,
    }


def _verify_linux_commit(record: dict) -> dict:
    repository = "torvalds/linux"
    raw = _get(_api_url(repository, record["commit"]))
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise IntakeError(f"invalid GitHub commit JSON for {record['cve']}") from exc
    if payload.get("sha") != record["commit"]:
        raise IntakeError(f"commit SHA mismatch for {record['cve']}")
    if payload.get("html_url") != f"https://github.com/{repository}/commit/{record['commit']}":
        raise IntakeError(f"unexpected upstream commit URL for {record['cve']}")
    commit = payload.get("commit")
    if not isinstance(commit, dict) or not isinstance(commit.get("message"), str) or not commit["message"]:
        raise IntakeError(f"missing commit message for {record['cve']}")
    parents = payload.get("parents")
    if not isinstance(parents, list) or not parents:
        raise IntakeError(f"commit has no parent history for {record['cve']}")
    files = payload.get("files")
    if not isinstance(files, list) or not files:
        raise IntakeError(f"commit has no changed files for {record['cve']}")
    by_path = {item.get("filename"): item for item in files if isinstance(item, dict)}
    if set(by_path) != set(record["files"]):
        raise IntakeError(
            f"changed-file set differs for {record['cve']}: "
            f"expected {sorted(record['files'])}, got {sorted(by_path)}"
        )
    file_results = []
    for path in record["files"]:
        item = by_path[path]
        patch = item.get("patch")
        if not isinstance(patch, str) or not patch:
            raise IntakeError(f"GitHub did not return a patch for {record['cve']}:{path}")
        file_results.append({
            "path": path,
            "status": item.get("status"),
            "additions": item.get("additions"),
            "deletions": item.get("deletions"),
            "changes": item.get("changes"),
            "api_patch_fragment_sha256": hashlib.sha256(patch.encode("utf-8")).hexdigest(),
            "api_patch_fragment_chars": len(patch),
        })
    subject = commit["message"].splitlines()[0]
    if subject != record["subject"]:
        raise IntakeError(f"upstream commit subject differs for {record['cve']}")
    author = commit.get("author") or {}
    return {
        "cve": record["cve"],
        "cwe": record["cwe"],
        "commit": record["commit"],
        "commit_url": payload["html_url"],
        "commit_subject": subject,
        "commit_author_date": author.get("date"),
        "parent_count": len(parents),
        "changed_file_count": len(file_results),
        "files": file_results,
    }


def run(protocol_path: Path, output_path: Path) -> dict:
    try:
        protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise IntakeError(f"cannot read protocol: {exc}") from exc
    dataset = protocol["dataset"]
    csv_raw = _fetch_repo_file(dataset, dataset["csv_path"], dataset["csv_git_blob_sha"])
    csv_blob = git_blob_sha(csv_raw)
    rows = _parse_csv(csv_raw)
    _validate_csv_rows(rows, protocol)
    provenance = _verify_license_and_lfs_pointer(dataset)
    verified = [_verify_linux_commit(record) for record in protocol["records"]]
    changed_files = sum(item["changed_file_count"] for item in verified)
    report = {
        "protocol_id": protocol["protocol_id"],
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "source_intake_verified_no_accuracy_claim",
        "dataset": {
            "repository": dataset["repository"],
            "commit": dataset["commit"],
            "csv_path": dataset["csv_path"],
            "csv_git_blob_sha": csv_blob,
            "csv_rows": len(rows),
            **provenance,
        },
        "summary": {
            "records_verified": len(verified),
            "unique_cves": len({item["cve"] for item in verified}),
            "unique_commits": len({item["commit"] for item in verified}),
            "source_projects": 1,
            "source_project": "linux",
            "changed_files_verified": changed_files,
            "api_patch_fragments_verified": sum(len(item["files"]) for item in verified),
            "paired_provider_responses_available": False,
            "accuracy_evaluated": False,
        },
        "records": verified,
        "limitations": protocol["non_claims"],
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, default=DEFAULT_PROTOCOL)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        report = run(args.protocol, args.output)
    except (IntakeError, KeyError, TypeError) as exc:
        print(f"PHASE5EO INTAKE FAILED: {exc}", file=sys.stderr)
        return 1
    summary = report["summary"]
    print(
        "PHASE5EO INTAKE VERIFIED: "
        f"{summary['records_verified']} CVEs, "
        f"{summary['unique_commits']} commits, "
        f"{summary['changed_files_verified']} changed files; "
        "no provider-response accuracy claim."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
