#!/usr/bin/env python3
"""Verify and summarize the pinned ReviewBench security reference corpus.

This is an ingestion/provenance audit only. It does not run a reviewer, infer
provider answers, invoke the ReviewBench LLM matcher, or calculate accuracy.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PROTOCOL = ROOT / "data" / "phase5dt-reviewbench-security-corpus-protocol.json"
DEFAULT_ADDENDUM = ROOT / "data" / "phase5dt-reviewbench-source-owner-disjointness-addendum.json"
EXPECTED_PROTOCOL_BLOB_SHA1 = "a4bdfbc0899090ff91157787ae3e7e2360d501ff"
EXPECTED_ADDENDUM_BLOB_SHA1 = "eedf164020b37b307000160a6cce38b4ff7dfb3c"


class IngestError(RuntimeError):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise IngestError(message)


def git_blob_sha1(data: bytes) -> str:
    header = b"blob " + str(len(data)).encode("ascii") + b"\0"
    return hashlib.sha1(header + data).hexdigest()


def read_pinned(repo: Path, spec: dict[str, Any]) -> bytes:
    path = spec["path"]
    relative = Path(path)
    require(not relative.is_absolute() and ".." not in relative.parts, f"unsafe source path: {path}")
    repo_root = repo.resolve()
    candidate = repo_root / relative
    require(candidate.is_file() and not candidate.is_symlink(), f"missing or unsafe source file: {path}")
    resolved = candidate.resolve(strict=True)
    require(resolved.is_relative_to(repo_root), f"source path escapes checkout: {path}")
    data = resolved.read_bytes()
    actual = git_blob_sha1(data)
    require(actual == spec["git_blob_sha1"], f"Git blob mismatch for {path}: {actual}")
    return data


def owner_from_repo_url(url: str) -> str:
    parsed = urlparse(url)
    require(parsed.scheme == "https" and parsed.netloc == "github.com", f"unexpected repository URL: {url}")
    parts = [part for part in parsed.path.split("/") if part]
    require(len(parts) == 2, f"unexpected repository URL path: {url}")
    return parts[0]


def audit(repo: Path, protocol_path: Path = DEFAULT_PROTOCOL, addendum_path: Path = DEFAULT_ADDENDUM) -> dict[str, Any]:
    protocol_bytes = protocol_path.read_bytes()
    addendum_bytes = addendum_path.read_bytes()
    require(git_blob_sha1(protocol_bytes) == EXPECTED_PROTOCOL_BLOB_SHA1,
            "frozen protocol Git blob changed")
    require(git_blob_sha1(addendum_bytes) == EXPECTED_ADDENDUM_BLOB_SHA1,
            "source-owner addendum Git blob changed")
    protocol = json.loads(protocol_bytes)
    addendum = json.loads(addendum_bytes)
    external = protocol["external_source"]
    expected_commit = external["commit"]
    actual_commit = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "HEAD"],
        check=True, capture_output=True, text=True,
    ).stdout.strip()
    require(actual_commit == expected_commit, f"ReviewBench commit mismatch: {actual_commit}")

    manifest_spec = addendum["external_source"]["manifest"]
    require(addendum["external_source"]["commit"] == expected_commit, "full-manifest addendum commit mismatch")
    source_specs = list(external["files"]) + list(protocol["selection"]["golden_files"]) + [manifest_spec]
    source_hashes = []
    contents: dict[str, bytes] = {}
    for spec in source_specs:
        data = read_pinned(repo, spec)
        contents[spec["path"]] = data
        source_hashes.append({"path": spec["path"], "git_blob_sha1": spec["git_blob_sha1"]})

    picks_text = contents["corpus/test/picks.md"].decode("utf-8")
    require("PRs with ≥1 security TP finding**: 8" in picks_text,
            "pinned selection notes no longer declare eight security-TP PRs")
    manifest = json.loads(contents["corpus/test/test.json"])
    require(type(manifest) is list, "test manifest is not a JSON array")
    require(len(manifest) == protocol["selection"]["test_set_total_prs"], "test manifest size changed")
    by_key = {
        (str(row["repo"]).rstrip("/"), int(row["pr_number"])): row
        for row in manifest
    }
    require(len(by_key) == len(manifest), "duplicate repository/PR key in test manifest")

    full_manifest = json.loads(contents[manifest_spec["path"]])
    require(type(full_manifest) is list, "full corpus manifest is not a JSON array")
    expected_full = addendum["external_source"]["manifest"]
    require(len(full_manifest) == expected_full["pull_requests"], "full manifest PR count changed")
    full_owner_counts: dict[str, int] = {}
    full_pr_keys = set()
    for row in full_manifest:
        nwo = str(row["nwo"])
        owner = nwo.split("/", 1)[0]
        full_owner_counts[owner] = full_owner_counts.get(owner, 0) + 1
        full_pr_keys.add((nwo.lower(), int(row["pr_number"])))
    require(len(full_owner_counts) == expected_full["unique_repository_owners"],
            "full manifest unique-owner count changed")
    selected_owners = set(addendum["frozen_security_cohort_owners"])
    require(selected_owners == {spec["owner"] for spec in protocol["selection"]["golden_files"]},
            "full-manifest addendum owner roster differs from frozen cohort")
    require(addendum["observed"]["selected_owner_occurrences_in_full_manifest"] == 1,
            "addendum selected-owner occurrence expectation changed")
    require(addendum["observed"]["selected_owners_with_additional_prs_in_full_manifest"] == 0,
            "addendum reports additional PRs for selected owners")
    require(addendum["observed"]["source_owner_disjoint_within_full_reviewbench_manifest"] is True,
            "addendum no longer asserts full-manifest source-owner disjointness")
    for owner in selected_owners:
        require(full_owner_counts.get(owner) == addendum["observed"]["selected_owner_occurrences_in_full_manifest"],
                f"selected owner is not source-disjoint in full manifest: {owner}")
    for spec in protocol["selection"]["golden_files"]:
        nwo = f"{spec['owner']}/{spec['repository']}".lower()
        require((nwo, int(spec["pr_number"])) in full_pr_keys,
                f"selected PR missing from full corpus manifest: {nwo}#{spec['pr_number']}")

    expected = protocol["selection"]["reference_filter"]
    aggregate = {
        "all_security_findings": 0,
        "all_security_tp": 0,
        "all_security_fp": 0,
        "excluded_semgrep_findings": 0,
        "excluded_semgrep_tp": 0,
        "excluded_semgrep_fp": 0,
        "primary_reference_findings": 0,
        "primary_reference_tp": 0,
        "primary_reference_fp": 0,
    }
    rows = []
    owners: set[str] = set()
    repos: set[str] = set()

    for spec in protocol["selection"]["golden_files"]:
        golden = json.loads(contents[spec["path"]])
        pr = golden["pr"]
        repo_url = str(pr["repo"]).rstrip("/")
        key = (repo_url, int(pr["pr_number"]))
        manifest_row = by_key.get(key)
        require(manifest_row is not None, f"golden PR missing from test manifest: {key}")
        require(manifest_row["base"] == pr["base"], f"base commit mismatch for {key}")
        require(manifest_row["head"] == pr["head"], f"head commit mismatch for {key}")
        owner = owner_from_repo_url(repo_url)
        require(owner == spec["owner"], f"owner mismatch for {key}: {owner}")
        pull_url = f"https://github.com/{owner}/{spec['repository']}/pull/{int(pr['pr_number'])}"
        require(pull_url in picks_text, f"selected security PR missing from pinned picks.md: {pull_url}")
        require(str(manifest_row["nwo"]).lower() == f"{owner}/{spec['repository']}".lower(),
                f"nwo mismatch for {key}")
        require(owner not in owners, f"source owner repeated in frozen cohort: {owner}")
        owners.add(owner)
        repos.add(repo_url)

        security = [
            finding for finding in golden["findings"]
            if finding.get("category") == "security"
        ]
        tp = [finding for finding in security if finding.get("tp_fp") == "tp"]
        fp = [finding for finding in security if finding.get("tp_fp") == "fp"]
        require(len(tp) + len(fp) == len(security), f"unknown security label in {spec['path']}")
        semgrep = [
            finding for finding in security
            if finding.get("producer") == "deterministic_tool:semgrep"
        ]
        semgrep_tp = [finding for finding in semgrep if finding.get("tp_fp") == "tp"]
        semgrep_fp = [finding for finding in semgrep if finding.get("tp_fp") == "fp"]
        primary = [finding for finding in security if finding.get("producer") != "deterministic_tool:semgrep"]
        primary_tp = [finding for finding in primary if finding.get("tp_fp") == "tp"]
        primary_fp = [finding for finding in primary if finding.get("tp_fp") == "fp"]

        counts = {
            "all_security_findings": len(security),
            "all_security_tp": len(tp),
            "all_security_fp": len(fp),
            "excluded_semgrep_findings": len(semgrep),
            "excluded_semgrep_tp": len(semgrep_tp),
            "excluded_semgrep_fp": len(semgrep_fp),
            "primary_reference_findings": len(primary),
            "primary_reference_tp": len(primary_tp),
            "primary_reference_fp": len(primary_fp),
        }
        for field, value in counts.items():
            aggregate[field] += value

        rows.append({
            "owner": owner,
            "repository": spec["repository"],
            "pr_number": int(pr["pr_number"]),
            "base": pr["base"],
            "head": pr["head"],
            "golden_path": spec["path"],
            "golden_git_blob_sha1": spec["git_blob_sha1"],
            **counts,
        })

    require(len(rows) == protocol["selection"]["security_prs"], "security PR count changed")
    require(len(owners) == protocol["selection"]["unique_source_owners"], "source-owner count changed")
    require(len(repos) == protocol["selection"]["unique_source_repositories"], "source-repository count changed")
    for field in aggregate:
        value = expected[field]
        require(aggregate[field] == value, f"frozen aggregate changed for {field}: {aggregate[field]} != {value}")
    require(all(row["all_security_tp"] > 0 for row in rows),
            "a selected security PR no longer has a security TP")

    return {
        "schema_version": 1,
        "status": "PHASE5DT_REVIEWBENCH_SECURITY_CORPUS_INGEST_OK",
        "frozen_artifacts": {
            "protocol_git_blob_sha1": EXPECTED_PROTOCOL_BLOB_SHA1,
            "source_owner_addendum_git_blob_sha1": EXPECTED_ADDENDUM_BLOB_SHA1,
        },
        "external_source": {
            "repository": external["repository"],
            "commit": actual_commit,
            "license": external["license"],
            "source_file_count": len(source_hashes),
            "source_files": source_hashes,
            "full_manifest": {
                "git_blob_sha1": manifest_spec["git_blob_sha1"],
                "pull_requests": len(full_manifest),
                "unique_repository_owners": len(full_owner_counts),
                "selected_owner_occurrences": addendum["observed"]["selected_owner_occurrences_in_full_manifest"],
                "selected_owners_with_additional_prs": 0,
                "source_owner_disjoint_within_full_reviewbench_manifest": True,
            },
        },
        "cohort": {
            "test_set_total_prs": len(manifest),
            "security_prs": len(rows),
            "unique_source_repositories": len(repos),
            "unique_source_owners": len(owners),
            "source_owner_disjoint_within_cohort": True,
            "source_owner_disjoint_within_full_reviewbench_manifest": True,
            "blind_holdout": False,
            "private_anjoman_overlap": "UNKNOWN",
            "rows": rows,
        },
        "reference": aggregate,
        "provenance": {
            "human_reviewed": True,
            "human_authored_all_findings": False,
            "independent_appsec_expert_gold": False,
            "primary_reference_excludes_semgrep_producer": True,
            "official_reviewbench_matcher_reproduced": False,
            "official_matcher_requires_model_calls": True,
        },
        "interpretation": {
            "complete_provider_response_pairs_available": False,
            "this_artifact_is_ingestion_and_provenance_only": True,
            "no_accuracy_or_error_rate_calculated": True,
            "no_provider_inference_or_training": True,
            "no_paid_calls": True,
            "no_telegraph_material_admission_or_ranking_claim": True,
            "no_independent_developer_reproduction_or_adoption_claim": True,
        },
        "internal_score": {
            "before": 78,
            "after": 78,
            "rubric": protocol["score_policy"]["rubric"],
            "official_score_assigned": False,
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, type=Path, help="checkout of the pinned ReviewBench commit")
    parser.add_argument("--protocol", type=Path, default=DEFAULT_PROTOCOL)
    parser.add_argument("--out", required=True, type=Path, help="fresh aggregate-only JSON output path")
    args = parser.parse_args(argv)
    try:
        require(args.repo.is_dir(), "ReviewBench checkout directory does not exist")
        require(args.out.suffix == ".json" and not args.out.exists() and not args.out.is_symlink(),
                "output must be a fresh write-once JSON path")
        report = audit(args.repo, args.protocol)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("x", encoding="utf-8", newline="\n") as handle:
            json.dump(report, handle, indent=2, sort_keys=True, allow_nan=False)
            handle.write("\n")
        print(json.dumps({
            "status": report["status"],
            "security_prs": report["cohort"]["security_prs"],
            "source_owners": report["cohort"]["unique_source_owners"],
            "primary_reference_findings": report["reference"]["primary_reference_findings"],
            "primary_reference_tp": report["reference"]["primary_reference_tp"],
            "primary_reference_fp": report["reference"]["primary_reference_fp"],
            "semgrep_producer_excluded": report["reference"]["excluded_semgrep_findings"],
            "accuracy_calculated": False,
        }, sort_keys=True))
        return 0
    except (OSError, ValueError, TypeError, KeyError, subprocess.CalledProcessError, IngestError) as exc:
        parser.exit(1, "PHASE5DT FAIL-CLOSED REVIEWBENCH INGEST: " + str(exc)[:300] + "\n")


if __name__ == "__main__":
    raise SystemExit(main())
