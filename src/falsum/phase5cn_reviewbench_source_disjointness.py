"""Audit frozen ReviewBench source identities against pre-freeze FALSUM Git history and searchable issues."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[2]
PROTOCOL_PATH = ROOT / "data/phase5cm-reviewbench-security-ingestion-protocol.json"
HISTORY_PROTOCOL_PATH = ROOT / "data/phase5cn-reviewbench-history-scan-protocol.json"
PROTOCOL_BLOB = "178499dbe6955a575ae771ba1ac5298ede4ec945"
HISTORY_CUTOFF_SHA = "469482da855783aa3a79c40288f55aec4677cdfa"
HISTORY_PROTOCOL_BLOB = "5e05d71764f96e9b69684352c7f87ff3db2ff6a8"
API_ROOT = "https://api.github.com"
REPOSITORY = "Iniwura/falsum"
SEARCH_SURFACES = ("issues",)
MAX_RESPONSE_BYTES = 2_000_000
MAX_HISTORY_BLOB_BYTES = 5_000_000
REQUEST_DELAY_SECONDS = 2.5
MAX_RATE_LIMIT_RETRIES = 4


class ReviewBenchDisjointnessError(RuntimeError):
    """A source-identity audit failed closed."""


def need(condition: bool, message: str) -> None:
    if not condition:
        raise ReviewBenchDisjointnessError(message)


def git_blob(data: bytes) -> str:
    header = b"blob " + str(len(data)).encode("ascii") + b"\0"
    return hashlib.sha1(header + data).hexdigest()


def load_protocol() -> dict[str, Any]:
    raw = PROTOCOL_PATH.read_bytes()
    need(git_blob(raw) == PROTOCOL_BLOB, "frozen Phase5CM protocol Git blob changed")
    protocol = json.loads(raw.decode("utf-8", "strict"))
    need(protocol.get("status") == "PHASE5CM_REVIEWBENCH_SECURITY_SOURCE_ROSTER_FROZEN",
         "unexpected Phase5CM protocol status")
    identities = protocol["selection"]["source_identities"]
    need(len(identities) == 8 and len({x["repo"] for x in identities}) == 8,
         "frozen ReviewBench source roster changed")
    need(all(len(x["base"]) == 40 and len(x["head"]) == 40 for x in identities),
         "frozen source commit identities are incomplete")
    return protocol


def load_history_protocol() -> dict[str, Any]:
    raw = HISTORY_PROTOCOL_PATH.read_bytes()
    need(git_blob(raw) == HISTORY_PROTOCOL_BLOB,
         "frozen Phase5CN history-scan protocol Git blob changed")
    protocol = json.loads(raw.decode("utf-8", "strict"))
    need(protocol.get("status") == "PHASE5CN_PRE_FREEZE_HISTORY_SCAN_FROZEN",
         "unexpected Phase5CN history-scan protocol status")
    need(protocol.get("source_roster_protocol_blob") == PROTOCOL_BLOB,
         "history scan is not bound to the frozen source roster")
    need(protocol.get("history_cutoff_commit") == HISTORY_CUTOFF_SHA,
         "history cutoff differs from the pre-roster PR base")
    need(protocol.get("max_blob_bytes") == MAX_HISTORY_BLOB_BYTES,
         "history blob bound differs from the frozen protocol")
    need(protocol.get("searchable_issue_queries") == 8,
         "expected exactly one issue query per frozen source identity")
    return protocol


def build_queries(protocol: dict[str, Any]) -> list[dict[str, Any]]:
    queries = []
    for identity in protocol["selection"]["source_identities"]:
        repo_path = urlparse(identity["repo"]).path.strip("/")
        need(repo_path.count("/") == 1 and repo_path,
             "invalid frozen source repository URL")
        terms = [
            f'"{repo_path}"',
            f'"{repo_path}#{identity["pr_number"]}"',
            f'"{identity["base"]}"',
            f'"{identity["head"]}"',
        ]
        queries.append({
            "source": f'{repo_path}#{identity["pr_number"]}',
            "repo": repo_path,
            "pr_number": identity["pr_number"],
            "base": identity["base"],
            "head": identity["head"],
            "terms": terms,
            "query": f"repo:{REPOSITORY} " + " OR ".join(terms),
        })
    return queries


def rate_limit_delay(headers: Any, attempt: int) -> float:
    retry_after = headers.get("Retry-After") if headers else None
    remaining = headers.get("X-RateLimit-Remaining") if headers else None
    reset = headers.get("X-RateLimit-Reset") if headers else None

    # Honor secondary-limit Retry-After. Consult the primary reset only when
    # the primary quota is explicitly exhausted.
    if retry_after is not None:
        try:
            delay = max(0.0, float(retry_after))
            if delay > 0.0:
                if remaining == "0" and reset is not None:
                    reset_delay = max(1.0, float(reset) - time.time() + 1.0)
                    delay = max(delay, reset_delay)
                return min(300.0, delay + 1.0)
        except (TypeError, ValueError):
            pass

    if remaining == "0" and reset is not None:
        try:
            reset_delay = float(reset) - time.time() + 1.0
            if reset_delay > 1.0:
                return min(300.0, reset_delay)
        except (TypeError, ValueError):
            pass

    return min(300.0, 60.0 * (attempt + 1))


def github_get_json(
    path: str,
    token: str,
    query: str | None = None,
    opener: Callable[..., Any] | None = None,
    sleep_fn: Callable[[float], None] = time.sleep,
    max_retries: int = MAX_RATE_LIMIT_RETRIES,
) -> dict[str, Any]:
    need(path.startswith("/") and not path.startswith("//"), "invalid GitHub API path")
    need(bool(token.strip()), "GITHUB_TOKEN is required for authenticated search")
    url = API_ROOT + path
    if query is not None:
        url += "?" + urlencode({"q": query, "per_page": 100})
    request = Request(url, headers={
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "FALSUM-ReviewBench-Source-Disjointness-Audit",
    })
    open_url = opener or urlopen
    for attempt in range(max_retries + 1):
        try:
            with open_url(request, timeout=30) as response:
                raw = response.read(MAX_RESPONSE_BYTES + 1)
            break
        except HTTPError as exc:
            headers = exc.headers
            remaining = headers.get("X-RateLimit-Remaining") if headers else None
            rate_limited = exc.code == 429 or (
                exc.code == 403 and (remaining == "0" or
                                     (headers and headers.get("Retry-After")))
            )
            if rate_limited and attempt < max_retries:
                sleep_fn(rate_limit_delay(headers, attempt))
                continue
            retry_after = headers.get("Retry-After") if headers else None
            reset = headers.get("X-RateLimit-Reset") if headers else None
            remaining = headers.get("X-RateLimit-Remaining") if headers else None
            raise ReviewBenchDisjointnessError(
                f"GitHub API HTTP {exc.code} for {path}; "
                f"Retry-After={retry_after!r}, X-RateLimit-Reset={reset!r}, "
                f"X-RateLimit-Remaining={remaining!r}; audit is incomplete"
            ) from exc
        except URLError as exc:
            raise ReviewBenchDisjointnessError(
                f"GitHub API transport failure for {path}; audit is incomplete"
            ) from exc
    need(len(raw) <= MAX_RESPONSE_BYTES,
         f"GitHub API response exceeds bounded {MAX_RESPONSE_BYTES}-byte limit")
    payload = json.loads(raw.decode("utf-8", "strict"))
    need(isinstance(payload, dict), "GitHub API response is not an object")
    return payload


def sanitize_issue(item: dict[str, Any]) -> dict[str, Any]:
    return {
        "number": item.get("number"),
        "title": item.get("title"),
        "html_url": item.get("html_url"),
        "is_pull_request": "pull_request" in item,
    }


def _git_bytes(repo_dir: Path, *args: str) -> bytes:
    try:
        completed = subprocess.run(
            ["git", *args], cwd=repo_dir, check=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
    except (OSError, subprocess.CalledProcessError) as exc:
        raise ReviewBenchDisjointnessError(
            f"Git history scan failed for {args[0] if args else 'command'}"
        ) from exc
    return completed.stdout


def _read_exact(stream: Any, size: int) -> bytes:
    chunks = []
    remaining = size
    while remaining:
        chunk = stream.read(min(65_536, remaining))
        need(bool(chunk), "truncated Git object stream")
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def _discard_exact(stream: Any, size: int) -> None:
    remaining = size
    while remaining:
        chunk = stream.read(min(65_536, remaining))
        need(bool(chunk), "truncated Git object stream")
        remaining -= len(chunk)


def _identity_terms(identity: dict[str, Any]) -> dict[str, bytes]:
    repo_path = urlparse(identity["repo"]).path.strip("/")
    if repo_path.endswith(".git"):
        repo_path = repo_path[:-4]
    terms = {"repository": repo_path.encode("utf-8").lower()}
    if identity.get("pr_number") is not None:
        terms["repository_pr"] = f'{repo_path}#{identity["pr_number"]}'.encode("utf-8").lower()
    if isinstance(identity.get("cve_id"), str) and identity["cve_id"]:
        terms["cve_id"] = identity["cve_id"].encode("utf-8").lower()
        terms["repository_cve"] = f'{repo_path}#{identity["cve_id"]}'.encode("utf-8").lower()
    if isinstance(identity.get("base"), str) and identity["base"]:
        terms["base_sha"] = identity["base"].encode("ascii").lower()
    if isinstance(identity.get("head"), str) and identity["head"]:
        terms["head_sha"] = identity["head"].encode("ascii").lower()
    return terms


def _find_identity_matches(data: bytes, identities: list[dict[str, Any]]) -> list[dict[str, Any]]:
    haystack = data.lower()
    matches = []
    for identity in identities:
        found = [
            label for label, needle in _identity_terms(identity).items()
            if needle in haystack
        ]
        if found:
            repo_path = urlparse(identity["repo"]).path.strip("/")
            if repo_path.endswith(".git"):
                repo_path = repo_path[:-4]
            reference = identity.get("pr_number", identity.get("cve_id", "source"))
            matches.append({
                "source": f'{repo_path}#{reference}',
                "matched_terms": found,
            })
    return matches


def scan_git_history(
    identities: list[dict[str, Any]],
    cutoff_sha: str = HISTORY_CUTOFF_SHA,
    repo_dir: Path = ROOT,
    max_blob_bytes: int = MAX_HISTORY_BLOB_BYTES,
) -> dict[str, Any]:
    """Scan unique text blobs and commit messages reachable from a frozen cutoff."""
    repo_dir = Path(repo_dir)
    _git_bytes(repo_dir, "cat-file", "-e", f"{cutoff_sha}^{{commit}}")
    raw_objects = _git_bytes(repo_dir, "rev-list", "--objects", cutoff_sha)
    objects: dict[str, str | None] = {}
    for line in raw_objects.splitlines():
        oid_raw, separator, path_raw = line.partition(b" ")
        oid = oid_raw.decode("ascii", "strict")
        objects.setdefault(
            oid,
            path_raw.decode("utf-8", "replace") if separator else None,
        )
    need(bool(objects), "frozen Git history contains no reachable objects")

    blob_count = 0
    scanned_text_blobs = 0
    skipped_large_blobs = 0
    skipped_binary_blobs = 0
    skipped_non_utf8_blobs = 0
    blob_matches: list[dict[str, Any]] = []

    process = subprocess.Popen(
        ["git", "cat-file", "--batch"], cwd=repo_dir,
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    try:
        assert process.stdin is not None and process.stdout is not None
        for oid, path in objects.items():
            process.stdin.write(oid.encode("ascii") + b"\n")
            process.stdin.flush()
            header = process.stdout.readline()
            need(header.endswith(b"\n"), "Git cat-file returned a truncated header")
            parts = header.rstrip(b"\n").split()
            need(len(parts) == 3, "Git cat-file returned an invalid object header")
            object_type = parts[1]
            size = int(parts[2])
            if object_type == b"blob" and size <= max_blob_bytes:
                raw = _read_exact(process.stdout, size)
                terminator = process.stdout.read(1)
                need(terminator == b"\n", "Git cat-file object terminator is missing")
                blob_count += 1
                if b"\0" in raw:
                    skipped_binary_blobs += 1
                    continue
                try:
                    raw.decode("utf-8", "strict")
                except UnicodeDecodeError:
                    skipped_non_utf8_blobs += 1
                    continue
                scanned_text_blobs += 1
                matches = _find_identity_matches(raw, identities)
                for match in matches:
                    blob_matches.append({
                        **match,
                        "blob_sha": oid,
                        "path": path,
                    })
            else:
                _discard_exact(process.stdout, size)
                terminator = process.stdout.read(1)
                need(terminator == b"\n", "Git cat-file object terminator is missing")
                if object_type == b"blob":
                    blob_count += 1
                    skipped_large_blobs += 1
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

    raw_log = _git_bytes(repo_dir, "log", "--format=%H%x00%B%x00", cutoff_sha)
    chunks = raw_log.split(b"\0")
    commit_count = 0
    commit_matches: list[dict[str, Any]] = []
    for index in range(0, len(chunks) - 1, 2):
        commit_sha = chunks[index].strip().decode("ascii", "strict")
        message = chunks[index + 1]
        if not commit_sha:
            continue
        commit_count += 1
        for match in _find_identity_matches(message, identities):
            commit_matches.append({
                **match,
                "commit_sha": commit_sha,
            })

    return {
        "cutoff_commit": cutoff_sha,
        "commit_count": commit_count,
        "git_object_count": len(objects),
        "blob_count": blob_count,
        "eligible_text_blobs_scanned": scanned_text_blobs,
        "skipped_large_blobs": skipped_large_blobs,
        "skipped_binary_blobs": skipped_binary_blobs,
        "skipped_non_utf8_blobs": skipped_non_utf8_blobs,
        "blob_match_count": len(blob_matches),
        "commit_message_match_count": len(commit_matches),
        "match_count": len(blob_matches) + len(commit_matches),
        "blob_matches": blob_matches,
        "commit_message_matches": commit_matches,
        "scope": "All unique Git objects reachable from the exact pre-roster cutoff commit; UTF-8 text blobs up to the frozen byte bound and commit messages.",
    }


def run_audit(
    protocol: dict[str, Any],
    token: str,
    request_json: Callable[..., dict[str, Any]] = github_get_json,
    sleep_fn: Callable[[float], None] = time.sleep,
    delay_seconds: float = REQUEST_DELAY_SECONDS,
    history_scanner: Callable[..., dict[str, Any]] = scan_git_history,
    repo_dir: Path = ROOT,
) -> dict[str, Any]:
    history = history_scanner(
        protocol["selection"]["source_identities"],
        cutoff_sha=HISTORY_CUTOFF_SHA,
        repo_dir=repo_dir,
        max_blob_bytes=MAX_HISTORY_BLOB_BYTES,
    )
    queries = build_queries(protocol)
    results: list[dict[str, Any]] = []
    incomplete = False
    issue_hits = 0

    for index, query in enumerate(queries):
        payload = request_json("/search/issues", token, query=query["query"])
        count = payload.get("total_count")
        items = payload.get("items")
        partial = payload.get("incomplete_results")
        need(isinstance(count, int) and count >= 0,
             "GitHub issue search omitted total_count")
        need(isinstance(items, list), "GitHub issue search omitted items")
        need(isinstance(partial, bool), "GitHub issue search omitted incomplete_results")
        truncated = count > len(items)
        incomplete = incomplete or partial or truncated
        issue_hits += count
        results.append({
            "source": query["source"],
            "query": query["query"],
            "total_count": count,
            "incomplete_results": partial,
            "truncated": truncated,
            "items": [sanitize_issue(item) for item in items],
        })
        if index + 1 < len(queries):
            sleep_fn(delay_seconds)

    if incomplete:
        status = "INCOMPLETE_SEARCH"
    elif history["match_count"] or issue_hits:
        status = "MATCHES_REQUIRE_MANUAL_CLASSIFICATION"
    else:
        status = "NO_EXACT_MATCHES_IN_SCANNED_PRE_FREEZE_HISTORY_OR_SEARCHABLE_ISSUES"

    return {
        "status": status,
        "audited_at_utc": datetime.now(timezone.utc).isoformat(),
        "falsum_repository": REPOSITORY,
        "reviewbench_repository": protocol["dataset"]["repository"],
        "reviewbench_pinned_commit": protocol["dataset"]["commit"],
        "source_roster_count": len(queries),
        "search_surfaces": ["git_history_blobs", "git_history_commit_messages", "issues"],
        "history_cutoff_commit": HISTORY_CUTOFF_SHA,
        "history_scan": history,
        "issue_query_count": len(queries),
        "issue_search_hit_count": issue_hits,
        "search_hit_count_across_surfaces_not_deduplicated": history["match_count"] + issue_hits,
        "source_results": results,
        "complete_source_identity_proof": False,
        "candidate_trace_availability": protocol["scoring_gate"]["candidate_traces"],
        "limits": [
            "Git history is limited to objects reachable from the frozen PR #151 base commit; non-ancestor historical branches and unmerged PR refs are not included.",
            "Only UTF-8 text blobs up to 5,000,000 bytes are searched; binary, non-UTF-8 and larger blobs are counted but skipped.",
            "GitHub issue search covers searchable issue and pull-request titles/bodies, not every review comment, review diff, attachment or archived artifact.",
            "Private Anjoman material, external aliases, forks and semantic similarity are not searched.",
            "A positive identity hit requires manual classification; zero exact hits do not prove semantic independence.",
            "GitHub code search returned incomplete_results=true for every query in the prior 8-source run, so those zero-hit responses were discarded rather than used as evidence.",
            "The pinned ReviewBench test export is a TP-only gold projection, not producer-specific candidate output.",
            "No candidate inference, model call, paid call, accuracy claim, adoption claim or Telegraph ranking-use claim is made.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    token = os.environ.get("GITHUB_TOKEN", "")
    protocol = load_protocol()
    load_history_protocol()
    report = run_audit(protocol, token)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "history_cutoff_commit": report["history_cutoff_commit"],
        "git_object_count": report["history_scan"]["git_object_count"],
        "eligible_text_blobs_scanned": report["history_scan"]["eligible_text_blobs_scanned"],
        "history_match_count": report["history_scan"]["match_count"],
        "issue_query_count": report["issue_query_count"],
        "issue_search_hit_count": report["issue_search_hit_count"],
        "complete_source_identity_proof": report["complete_source_identity_proof"],
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
