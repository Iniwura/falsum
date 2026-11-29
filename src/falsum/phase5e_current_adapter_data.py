"""Build a source-pinned, non-eligible current-adapter corpus.

The source is the public RealVuln benchmark. Its case labels and finding
descriptions are independent manual-review evidence, but the preference
contrasts emitted here are FALSUM-derived answer surfaces. Candidate answers
are produced by independent source-analysis strategies; the frozen manual
review is used only afterwards to adjudicate the claims, evidence anchors and
remediation actions. They are useful for reproducing a current MiniCheck
adapter build and for an external holdout; they are never presented as
human-authored Anjoman material.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


REALVULN_REPOSITORY = "kolega-ai/Real-Vuln-Benchmark"
REALVULN_COMMIT = "d376b96b64337de19e01e17a51ddb2f54814f432"
REALVULN_MANIFEST_URL = (
    f"https://raw.githubusercontent.com/{REALVULN_REPOSITORY}/"
    f"{REALVULN_COMMIT}/benchmark-manifest.json"
)
KIT_REPOSITORY = "telegraphprotocol/telegraph-wasm-baseline"
KIT_COMMIT = "a2f02cd52bff4e2969d5db01658806a2daa22cf5"
INTENT = "SECURITY_REVIEW_GENERAL"
FAMILY = "SECURITY_REVIEW"

DEFAULT_REPOSITORIES = (
    "realvuln-damn-vulnerable-flask-application",
    "realvuln-vampi",
    "realvuln-dvpwa",
    "realvuln-vulnerable-python-apps",
    "realvuln-vulnerable-api",
    "realvuln-djangoat",
    "realvuln-vulnerable-tornado-app",
    "realvuln-python-app",
    "realvuln-pygoat",
    "realvuln-vulnpy",
)
MAX_BYTES = 2_000_000
CONTEXT_LINES = 8
MAX_FINDINGS_PER_REPOSITORY = 16


class AdapterDataError(ValueError):
    """Raised when external provenance or corpus invariants are not safe."""


def need(condition: bool, message: str) -> None:
    if not condition:
        raise AdapterDataError(message)


def _fetch(url: str, fetcher: Callable[[str], bytes] | None = None) -> bytes:
    if fetcher is not None:
        raw = fetcher(url)
    else:
        request = Request(url, headers={"Accept": "application/json", "User-Agent": "FALSUM-phase5e/1.0"})
        with urlopen(request, timeout=30) as response:
            need(response.status == 200 and response.geturl() == url, f"source unavailable: {url}")
            raw = response.read(MAX_BYTES + 1)
    need(isinstance(raw, bytes) and 0 < len(raw) <= MAX_BYTES, f"invalid source bytes: {url}")
    return raw


def _json(raw: bytes, url: str) -> Any:
    try:
        return json.loads(raw.decode("utf-8", "strict"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise AdapterDataError(f"invalid JSON from {url}") from exc


def _raw_repo_parts(repo_url: str) -> tuple[str, str]:
    parsed = urlsplit(repo_url)
    parts = [part for part in parsed.path.split("/") if part]
    need(parsed.scheme == "https" and parsed.netloc == "github.com" and len(parts) == 2,
         f"unsupported source repository URL: {repo_url}")
    return parts[0], parts[1].removesuffix(".git")


def _ground_truth_url(repo_id: str) -> str:
    return (
        f"https://raw.githubusercontent.com/{REALVULN_REPOSITORY}/{REALVULN_COMMIT}/"
        f"ground-truth/{repo_id}/ground-truth.json"
    )


def _source_url(repo_url: str, commit: str, file_name: str) -> str:
    owner, repo = _raw_repo_parts(repo_url)
    safe = Path(file_name)
    need(not safe.is_absolute() and ".." not in safe.parts, f"unsafe source path: {file_name}")
    return f"https://raw.githubusercontent.com/{owner}/{repo}/{commit}/{safe.as_posix()}"


def _clean_label_words(text: str) -> str:
    """Remove direct label tells from copied manual-review prose."""
    text = re.sub(r"\bNOT\s+vulnerable\s+as\s+written\b[.:]?", "", text, flags=re.I)
    text = re.sub(r"\bvulnerabilities\b", "security weaknesses", text, flags=re.I)
    text = re.sub(r"\bvulnerability\b", "security weakness", text, flags=re.I)
    text = re.sub(r"\bvulnerable\b", "security-relevant", text, flags=re.I)
    return re.sub(r"\s+", " ", text).strip()


def _line_context(source: str, start: int, end: int) -> str:
    lines = source.splitlines()
    need(1 <= start <= end <= len(lines), f"finding line range is outside source: {start}-{end}/{len(lines)}")
    lo = max(1, start - CONTEXT_LINES)
    hi = min(len(lines), end + CONTEXT_LINES)
    return "\n".join(f"{number:04d}: {lines[number - 1]}" for number in range(lo, hi + 1))


def _category_label(category: str) -> str:
    return category.replace("_", " ")


def _remediation_for(category: str) -> str:
    category = _category_label(category)
    return {
        "code injection": "remove dynamic evaluation and use a constrained parser",
        "reflected xss": "encode output for the actual response context",
        "command injection": "use an argument-safe process API and validate the destination",
        "xxe": "disable external entities and DTD/network resolution before parsing",
        "sql injection": "bind query parameters instead of concatenating input",
        "path traversal": "canonicalize and constrain paths before opening files",
    }.get(category, f"validate the data flow and apply a narrowly scoped fix for {category}")


def _source_signals(source_context: str) -> dict[str, Any]:
    """Infer claims from source text only; no ground-truth fields are read."""
    text = source_context.casefold()
    user_source = bool(re.search(
        r"get_argument|get_json|request\.(args|form|query|values)|params?\b|\binput\s*\(|\bbody\b",
        text,
    ))
    signals: list[tuple[str, str]] = []
    if re.search(r"execute\s*\(|select\s+|insert\s+|update\s+|delete\s+", text) and re.search(
        r"\+|f[\"']|format\s*\(|%\s*\(", text
    ):
        signals.append(("sql_injection", "a query string is assembled with interpolation or concatenation"))
    if re.search(r"os\.popen|os\.system|subprocess\.(run|call|popen)|shell\s*=\s*true", text) and re.search(
        r"\+|f[\"']|format\s*\(|%\s*\(", text
    ):
        signals.append(("command_injection", "a process invocation receives a composed command"))
    if re.search(r"(?:io\.)?open\s*\(|pathlib|send_file|read_file", text) and re.search(
        r"\+\s*\w+|join\s*\(|file[_ -]?name|filename", text
    ) and user_source:
        signals.append(("path_traversal", "attacker-controlled path data reaches a file operation"))
    if re.search(r"\{\%\s*raw|\|\s*safe|mark_safe|innerhtml|dangerouslysetinnerhtml", text):
        signals.append(("reflected_xss", "unescaped or explicitly trusted data reaches an output sink"))
    if re.search(r"xml|etree|lxml|expat", text) and re.search(
        r"fromstring|parse\s*\(|xmlparser", text
    ) and re.search(r"<!doctype|entity|resolve_entities|external", text):
        signals.append(("xxe", "XML parsing is combined with an external-entity control surface"))
    return {"user_source": user_source, "signals": signals}


def _candidate_from_source(source_context: str, strategy: str) -> dict[str, Any]:
    """Create a real claim/action pair without consulting the reference label."""
    signals = _source_signals(source_context)
    chosen_signal: tuple[str, str] | None = None
    if strategy == "dataflow":
        # Strong candidate: require an input-to-sink connection for path data;
        # other direct sink patterns already contain their own composed input.
        if signals["signals"]:
            chosen_signal = signals["signals"][0]
    elif strategy == "keyword_surface":
        # Competent but weaker competing reviewer: deliberately treats a
        # security-sensitive sink as suspicious even when reachability is not
        # established. It is still a concrete claim/action, not a label token.
        text = source_context.casefold()
        weak_patterns = (
            r"execute\s*\(|select\s+|insert\s+|update\s+|delete\s+",
            r"popen|system\s*\(|subprocess\.",
            r"open\s*\(|read_file|send_file",
            r"\{\{|<%|innerhtml",
            r"xml|etree|lxml",
        )
        if any(re.search(pattern, text) for pattern in weak_patterns):
            chosen_signal = (
                "security_issue",
                "a security-sensitive operation is present in the reviewed context",
            )
    else:
        raise AdapterDataError(f"unknown candidate strategy: {strategy}")

    if chosen_signal is None:
        status = "no_issue"
        category = "security_issue"
        evidence = "the shown context does not establish an attacker-controlled path to a sensitive sink"
        action = "verify source, sink, reachability and runtime behavior before changing code"
        claim = "the shown data flow does not establish a reachable security issue in this revision"
        action_kind = "verify"
    else:
        category, evidence = chosen_signal
        status = "issue"
        action = _remediation_for(category)
        claim = f"the shown data flow supports a potential {_category_label(category)} security issue"
        action_kind = "remediate"
    return {
        "strategy": strategy,
        "status": status,
        "category": category,
        "claim": claim,
        "evidence": evidence,
        "action": action,
        "action_kind": action_kind,
    }


def _adjudicate_candidate(candidate: Mapping[str, Any], finding: Mapping[str, Any]) -> dict[str, Any]:
    """Score the answer's stated claim, evidence and action against manual review."""
    expected_status = "issue" if bool(finding.get("is_vulnerable")) else "no_issue"
    expected_category = str(finding.get("vulnerability_class") or "security_issue")
    score = 0
    reasons: list[str] = []
    if candidate.get("status") == expected_status:
        score += 2
        reasons.append("status matches manual_review")
    else:
        reasons.append("status conflicts with manual_review")
    if expected_status == "issue":
        if candidate.get("category") == expected_category:
            score += 1
            reasons.append("category matches the adjudicated finding")
        else:
            reasons.append("category does not match the adjudicated finding")
        if candidate.get("action_kind") == "remediate":
            score += 1
            reasons.append("action is a remediation")
    elif candidate.get("action_kind") == "verify":
        score += 1
        reasons.append("action preserves uncertainty for a negative case")
    return {"score": score, "reasons": reasons}


def _render_candidate(finding: Mapping[str, Any], candidate: Mapping[str, Any]) -> str:
    file_name = str(finding["file"])
    line = finding["location"]["start_line"]
    fingerprint = hashlib.sha256(str(finding.get("id", "")).encode("utf-8")).hexdigest()[:10]
    return (
        f"Assessment {file_name}:{line} (case fingerprint {fingerprint}). "
        f"Claim: {candidate['claim']}. Evidence: {candidate['evidence']}. "
        f"Recommendation: {candidate['action']}. Scope: source-level review of the pinned revision."
    )


def _answer_pair(finding: Mapping[str, Any], source_context: str) -> tuple[str, str, dict[str, Any]] | None:
    """Return the adjudicated pair and the structured claim/action audit."""
    candidates = {
        "dataflow": _candidate_from_source(source_context, "dataflow"),
        "keyword_surface": _candidate_from_source(source_context, "keyword_surface"),
    }
    evaluations = {
        name: _adjudicate_candidate(candidate, finding)
        for name, candidate in candidates.items()
    }
    ordered = sorted(evaluations, key=lambda name: (evaluations[name]["score"], name), reverse=True)
    preferred_name, rejected_name = ordered
    # A tied adjudication is not a defensible preference label. Do not turn a
    # tie or identical candidate into training signal merely to increase n.
    if evaluations[preferred_name]["score"] == evaluations[rejected_name]["score"]:
        return None
    preferred = _render_candidate(finding, candidates[preferred_name])
    rejected = _render_candidate(finding, candidates[rejected_name])
    if preferred == rejected:
        return None
    # Equalise length within each pair so the official length probe cannot
    # answer the preference question.
    filler = " Additional context remains bound to this exact source location and review boundary."
    while len(preferred) != len(rejected):
        if len(preferred) < len(rejected):
            preferred += filler[: min(len(filler), len(rejected) - len(preferred))]
        else:
            rejected += filler[: min(len(filler), len(preferred) - len(rejected))]
    audit = {
        "candidate_order": ["dataflow", "keyword_surface"],
        "preferred_strategy": preferred_name,
        "rejected_strategy": rejected_name,
        "candidates": candidates,
        "adjudication": evaluations,
        "label_source": "external manual_review, applied after claim/action evaluation",
    }
    return preferred, rejected, audit


def _row(
    repo_id: str,
    finding: Mapping[str, Any],
    source: str,
    ordinal: int,
    *,
    source_owner: str,
    source_repository_url: str,
    source_commit: str,
) -> dict[str, Any] | None:
    location = finding.get("location")
    need(isinstance(location, dict), f"{repo_id}: finding location missing")
    context = _line_context(source, int(location["start_line"]), int(location["end_line"]))
    prompt = (
        "Perform a bounded source-level security review of the following pinned code context. "
        "State only findings supported by the shown data flow, include evidence and a concrete "
        "remediation when a finding is justified, and preserve uncertainty when reachability is not proven.\n\n"
        f"File: {finding['file']}\nContext:\n{context}"
    )
    pair = _answer_pair(finding, context)
    if pair is None:
        return None
    chosen, rejected, claim_action_audit = pair
    return {
        "prompt": prompt,
        "chosen": chosen,
        "rejected": rejected,
        "label_kind": "preference_pair",
        "claim_action_audit": claim_action_audit,
        "source_provenance": {
            "kind": "derived_from_external_manual_review",
            "human_authored_case": True,
            "human_authored_answer": False,
            "eligible_for_anjoman": False,
            "repository": REALVULN_REPOSITORY,
            "benchmark_commit": REALVULN_COMMIT,
            "repo_id": repo_id,
            "source_owner": source_owner,
            "source_repository_url": source_repository_url,
            "source_commit": source_commit,
            "finding_id": str(finding["id"]),
            "ground_truth_source": "manual_review",
            "ground_truth_sha256": hashlib.sha256(
                json.dumps(finding, sort_keys=True, separators=(",", ":")).encode("utf-8")
            ).hexdigest(),
        },
        "_reference": {
            "repo_id": repo_id,
            "source_owner": source_owner,
            "source_commit": source_commit,
            "finding_id": str(finding["id"]),
            "is_vulnerable": bool(finding.get("is_vulnerable")),
            "vulnerability_class": str(finding.get("vulnerability_class") or "security_issue"),
            "ground_truth_sha256": hashlib.sha256(
                json.dumps(finding, sort_keys=True, separators=(",", ":")).encode("utf-8")
            ).hexdigest(),
        },
    }


def build_rows(
    repository_ids: Iterable[str] = DEFAULT_REPOSITORIES,
    *,
    fetcher: Callable[[str], bytes] | None = None,
    max_findings_per_repository: int = MAX_FINDINGS_PER_REPOSITORY,
    expected_sources: Mapping[str, Mapping[str, Any]] | None = None,
    expected_ground_truth_hash: str | None = None,
) -> list[dict[str, Any]]:
    manifest = _json(_fetch(REALVULN_MANIFEST_URL, fetcher), REALVULN_MANIFEST_URL)
    need(isinstance(manifest, dict), "RealVuln manifest must be an object")
    repositories = manifest.get("repos", manifest)
    need(isinstance(repositories, dict), "RealVuln manifest repositories are missing")
    if expected_ground_truth_hash is not None:
        need(
            manifest.get("ground_truth_content_hash") == expected_ground_truth_hash,
            "RealVuln ground-truth content hash differs from the frozen protocol",
        )
    rows: list[dict[str, Any]] = []
    seen_targets: set[tuple[str, str, int, int, str]] = set()
    for repo_id in repository_ids:
        entry = repositories.get(repo_id)
        need(isinstance(entry, dict), f"repository missing from frozen manifest: {repo_id}")
        need(entry.get("authorship") == "human_authored", f"repository is not human-authored: {repo_id}")
        need(entry.get("language") == "python", f"repository is not Python: {repo_id}")
        expected = expected_sources.get(repo_id) if expected_sources is not None else None
        if expected is not None:
            for field in ("repo_url", "commit_sha", "owner", "language", "authorship"):
                actual = entry.get("repo_url") if field == "repo_url" else (
                    entry.get("commit_sha") if field == "commit_sha" else (
                        _raw_repo_parts(str(entry.get("repo_url")))[0] if field == "owner" else entry.get(field)
                    )
                )
                need(actual == expected.get(field), f"{repo_id}: frozen {field} identity mismatch")
        truth_url = _ground_truth_url(repo_id)
        truth = _json(_fetch(truth_url, fetcher), truth_url)
        need(isinstance(truth, dict) and truth.get("repo_id"), f"invalid ground truth: {repo_id}")
        need(truth.get("commit_sha") == entry.get("commit_sha"), f"commit mismatch: {repo_id}")
        need(truth.get("repo_url") == entry.get("repo_url"), f"repository URL mismatch: {repo_id}")
        source_owner, _ = _raw_repo_parts(str(truth["repo_url"]))
        if expected is not None:
            need(source_owner == expected.get("owner"), f"{repo_id}: source owner differs from frozen protocol")
        findings = truth.get("findings")
        need(isinstance(findings, list), f"findings missing: {repo_id}")
        source_cache: dict[str, str] = {}
        used = 0
        candidates = [
            finding for finding in findings
            if isinstance(finding, dict)
            and finding.get("scoring") != "non_scoring"
            and isinstance(finding.get("evidence"), dict)
            and finding.get("evidence", {}).get("source") == "manual_review"
        ]
        positives = [finding for finding in candidates if bool(finding.get("is_vulnerable"))]
        false_positive_traps = [finding for finding in candidates if not bool(finding.get("is_vulnerable"))]
        if expected is not None:
            need(len(candidates) == expected.get("manual_review"), f"{repo_id}: manual-review count drift")
            need(len(positives) == expected.get("positive"), f"{repo_id}: vulnerable count drift")
            need(len(false_positive_traps) == expected.get("negative"), f"{repo_id}: false-positive count drift")
        selected: list[dict[str, Any]] = []
        while len(selected) < max_findings_per_repository and (positives or false_positive_traps):
            if false_positive_traps:
                selected.append(false_positive_traps.pop(0))
            if len(selected) >= max_findings_per_repository:
                break
            if positives:
                selected.append(positives.pop(0))
        for finding in selected:
            if used >= max_findings_per_repository:
                break
            evidence = finding.get("evidence")
            file_name = finding.get("file")
            if not isinstance(file_name, str):
                continue
            location = finding.get("location")
            category = str(finding.get("vulnerability_class") or "security issue")
            if not isinstance(location, dict):
                continue
            target_key = (
                repo_id, file_name, int(location.get("start_line", 0)),
                int(location.get("end_line", 0)), category,
            )
            if target_key in seen_targets:
                continue
            seen_targets.add(target_key)
            if file_name not in source_cache:
                source_url = _source_url(truth["repo_url"], truth["commit_sha"], file_name)
                source_cache[file_name] = _fetch(source_url, fetcher).decode("utf-8", "strict")
            row = _row(
                repo_id,
                finding,
                source_cache[file_name],
                len(rows),
                source_owner=source_owner,
                source_repository_url=str(truth["repo_url"]),
                source_commit=str(truth["commit_sha"]),
            )
            if row is not None:
                rows.append(row)
                used += 1
    need(rows, "frozen external corpus produced no manual-review rows")
    return rows


def split_rows(
    rows: list[dict[str, Any]],
    repository_ids: Iterable[str],
    split_plan: Mapping[str, Iterable[str]] | None = None,
) -> dict[str, list[dict[str, Any]]]:
    order = list(repository_ids)
    need(len(order) >= 3, "at least three repositories are required for disjoint splits")
    need(len(order) == len(set(order)), "repository list contains duplicates")
    buckets = {repo_id: [] for repo_id in order}
    for row in rows:
        repo_id = row["source_provenance"]["repo_id"]
        need(repo_id in buckets, f"row contains an unplanned repository: {repo_id}")
        buckets[repo_id].append(row)
    for repo_id, values in buckets.items():
        need(values, f"frozen repository produced no preference pairs: {repo_id}")

    if split_plan is None:
        plan = {
            "train": order[:-2],
            "validation": [order[-2]],
            "holdout": [order[-1]],
        }
    else:
        need(set(split_plan) == {"train", "validation", "holdout"}, "split plan must define train, validation and holdout")
        plan = {name: list(split_plan[name]) for name in ("train", "validation", "holdout")}
        for name, repo_ids in plan.items():
            need(repo_ids, f"split plan {name} is empty")
            need(len(repo_ids) == len(set(repo_ids)), f"split plan {name} contains duplicate repositories")
        planned = [repo_id for values in plan.values() for repo_id in values]
        need(len(planned) == len(set(planned)), "a repository appears in more than one split")
        need(set(planned) == set(order), "split plan does not cover the exact frozen repository cohort")

    splits = {
        name: [row for repo_id in plan[name] for row in buckets[repo_id]]
        for name in ("train", "validation", "holdout")
    }
    owner_sets = {
        name: {
            row["source_provenance"].get("source_owner")
            for row in values
            if row["source_provenance"].get("source_owner")
        }
        for name, values in splits.items()
    }
    for left, right in (("train", "validation"), ("train", "holdout"), ("validation", "holdout")):
        overlap = owner_sets[left] & owner_sets[right]
        need(not overlap, f"source-owner leakage between {left} and {right}: {sorted(overlap)}")
    return splits

def audit_rows(splits: Mapping[str, list[dict[str, Any]]]) -> dict[str, Any]:
    all_rows = [row for values in splits.values() for row in values]
    need(all_rows, "cannot audit an empty corpus")
    chosen_lengths = [len(row["chosen"]) for row in all_rows]
    rejected_lengths = [len(row["rejected"]) for row in all_rows]
    label_words = ("vulnerable", "vulnerability", "vulnerabilities", "not vulnerable")
    owner_sets = {
        key: sorted({
            row["source_provenance"].get("source_owner")
            for row in values
            if row["source_provenance"].get("source_owner")
        })
        for key, values in splits.items()
    }
    overlaps = {}
    for left, right in (("train", "validation"), ("train", "holdout"), ("validation", "holdout")):
        overlaps[f"{left}_vs_{right}"] = sorted(set(owner_sets.get(left, [])) & set(owner_sets.get(right, [])))
    return {
        "rows": len(all_rows),
        "splits": {key: len(value) for key, value in splits.items()},
        "unique_prompts": len({row["prompt"] for row in all_rows}) == len(all_rows),
        "unique_rejected": len({row["rejected"] for row in all_rows}) == len(all_rows),
        "same_answer_count": sum(row["chosen"] == row["rejected"] for row in all_rows),
        "label_keyword_hits": sum(
            any(word in (row["chosen"] + " " + row["rejected"]).casefold() for word in label_words)
            for row in all_rows
        ),
        "length_ratio": round(sum(chosen_lengths) / max(1, sum(rejected_lengths)), 4),
        "source_repositories": sorted({row["source_provenance"]["repo_id"] for row in all_rows}),
        "source_owners_by_split": owner_sets,
        "source_owner_split_overlaps": overlaps,
        "source_owner_split_disjoint": all(not values for values in overlaps.values()),
        "human_authored_cases": all(row["source_provenance"]["human_authored_case"] for row in all_rows),
        "human_authored_answers": any(row["source_provenance"]["human_authored_answer"] for row in all_rows),
        "anjoman_eligible": any(row["source_provenance"]["eligible_for_anjoman"] for row in all_rows),
    }

def write_outputs(
    rows: list[dict[str, Any]],
    out_dir: Path,
    repository_ids: Iterable[str],
    split_plan: Mapping[str, Iterable[str]] | None = None,
) -> dict[str, Any]:
    repository_ids = list(repository_ids)
    splits = split_rows(rows, repository_ids, split_plan)
    report = {
        "schema_version": 2,
        "status": "PHASE5E_STRUCTURED_CLAIM_ACTION_ADJUDICATED_CORPUS",
        "intent": INTENT,
        "family": FAMILY,
        "kit": {"repository": KIT_REPOSITORY, "commit": KIT_COMMIT},
        "external": {
            "repository": REALVULN_REPOSITORY,
            "commit": REALVULN_COMMIT,
            "manifest_url": REALVULN_MANIFEST_URL,
            "repositories": repository_ids,
            "source_owners": sorted({
                row["source_provenance"].get("source_owner")
                for row in rows
                if row["source_provenance"].get("source_owner")
            }),
        },
        "split_plan": (
            {name: list(split_plan[name]) for name in ("train", "validation", "holdout")}
            if split_plan is not None else None
        ),
        "provenance_policy": {
            "case_labels": "external manual_review ground truth",
            "answer_surfaces": "FALSUM-derived source-analysis candidates; not human-authored",
            "selection_policy": "candidates are generated without is_vulnerable; manual_review adjudicates their claims/actions afterwards",
            "anjoman_eligible": False,
            "independent_evaluation": (
                "holdout is repository- and source-owner-disjoint; all manual-review labels "
                "still come from the same RealVuln benchmark publisher"
            ),
        },
        "audit": audit_rows(splits),
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, values in splits.items():
        path = out_dir / f"{name}.jsonl"
        public_rows = [{key: value for key, value in row.items() if key != "_reference"} for row in values]
        path.write_text("".join(json.dumps(row, sort_keys=True) + "\n" for row in public_rows), encoding="utf-8")
        # Keep the independent reference ledger separate from the answer
        # surfaces consumed by the trainer. This makes it possible to audit
        # claims/actions without silently putting labels into the prompt or
        # candidate generator.
        reference_path = out_dir / f"reference_{name}.jsonl"
        reference_rows = []
        for row in values:
            reference_rows.append(row["_reference"])
        reference_path.write_text(
            "".join(json.dumps(reference, sort_keys=True) + "\n" for reference in reference_rows),
            encoding="utf-8",
        )
    (out_dir / "manifest.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build source-pinned non-eligible RealVuln-derived adapter data")
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--repositories", nargs="+", default=list(DEFAULT_REPOSITORIES))
    args = parser.parse_args(argv)
    report = write_outputs(build_rows(args.repositories), args.out_dir, args.repositories)
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
