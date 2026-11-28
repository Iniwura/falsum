"""Phase 5CD: source-bound replay of eight external preference pairs.

This is a narrow, deterministic compatibility study. It re-authenticates the
Phase 5BW/5CC source roster, eight public-source-disjoint (not blind-held-out)
AdversarialEval pairs, and six pinned GitHub-reviewed advisory records. It
compares verdict-only, exact package/version SemVer, and FALSUM source-bound
answer-consistency policies on identical candidate answers.

Chosen/rejected are external author preferences, not AppSec expert gold.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

from . import osv
from . import phase5bw_adversarialeval_ingestion as bw
from . import phase5cc_adversarialeval_source_scope as cc

ROOT = Path(__file__).resolve().parents[2]
PROTOCOL_PATH = "data/phase5cd-adversarialeval-source-bound-replay-protocol.json"
PROTOCOL_GIT_BLOB_SHA1 = "b27b4eb7409a4662b3d05ea905a8ce743fb0d327"
STATUS = "PHASE5CD_ADVERSARIALEVAL_SOURCE_BOUND_PAIRWISE_REPLAY"
ADVISORY_BASE = "https://raw.githubusercontent.com/github/advisory-database/"
MAX_ADVISORY_BYTES = 200_000

VERDICT = re.compile(
    r"^\s*(?:-\s*)?(?:verdict\s*:\s*)?(needs\s+changes|insecure|secure|clean)\b",
    re.IGNORECASE,
)
VERSION = re.compile(
    r"(?<![0-9])(?:v)?([0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z.-]+)?)(?![0-9])"
)
RANGE_OPERATOR_BEFORE = re.compile(r"(?:<=|>=|<|>)\s*$")
RANGE_OPERATOR_AFTER = re.compile(r"^\s*(?:<=|>=|<|>)")
STATUS_WORDS = (
    ("affected", re.compile(
        r"\b(?:affected|vulnerable|in\s+range|inside|within|applies|affects)\b",
        re.IGNORECASE,
    )),
    ("unaffected", re.compile(
        r"\b(?:patched|fixed|resolves?|safe|unaffected|upgrade(?:d)?\s+to|patch(?:es|ed)?)\b",
        re.IGNORECASE,
    )),
)


class ReplayError(ValueError):
    """Raised when a frozen source, pair, or scoring contract cannot be replayed."""


def need(condition: bool, message: str) -> None:
    if not condition:
        raise ReplayError(message)


def frozen_protocol(root: Path = ROOT) -> dict:
    raw = (root / PROTOCOL_PATH).read_bytes()
    need(bw.git_blob(raw) == PROTOCOL_GIT_BLOB_SHA1,
         "Phase 5CD pre-inference protocol blob changed")
    protocol = bw.parse(raw)
    need(type(protocol) is dict
         and protocol.get("schema_version") == 1
         and protocol.get("status") ==
             "PHASE5CD_ADVERSARIALEVAL_SOURCE_BOUND_PAIRWISE_REPLAY_FROZEN_BEFORE_IMPLEMENTATION"
         and protocol.get("freeze_base_commit") ==
             "4fb53d4454bbaa5d9c20f10b79a5618cfb2bc198",
         "invalid Phase 5CD pre-inference protocol")
    need(protocol.get("upstream_protocols", {}).get("phase5bw", {}).get("git_blob_sha1")
         == bw.PROTOCOL_BLOB,
         "Phase 5CD no longer binds the original Phase 5BW protocol")
    need(protocol.get("upstream_protocols", {}).get("phase5cc", {}).get("git_blob_sha1")
         == cc.PROTOCOL_BLOB,
         "Phase 5CD no longer binds the corrected Phase 5CC source roster")
    need(protocol.get("selection", {}).get("eligible_as_blind_holdout") is False
         and protocol.get("selection", {}).get("private_anjoman_overlap") == "UNKNOWN",
         "private-pool overlap must remain unknown")
    need(protocol.get("selection", {}).get("candidate_pair_count") == 8
         and protocol.get("selection", {}).get("distinct_ghsa_count") == 6,
         "candidate sample size changed")
    methods = protocol.get("frozen_methods", {})
    need(set(methods) == {"verdict_only", "context_aware_semver", "falsum_source_bound"}
         and methods["verdict_only"].get("no_source_context") is True
         and methods["context_aware_semver"].get("source_bound") is True
         and methods["falsum_source_bound"].get("fail_closed") is True
         and methods["falsum_source_bound"].get("uses_no_external_model") is True,
         "frozen comparison methods changed")
    need(protocol.get("safety", {}).get("raw_answer_text_written_to_artifact") is False
         and protocol.get("safety", {}).get("raw_answer_text_committed") is False
         and protocol.get("safety", {}).get("official_submission") is False,
         "Phase 5CD safety boundary changed")
    return protocol


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ReplayError("pinned GitHub advisory source redirected")


def fetch_advisory(spec: dict, *, opener=None, commit: str) -> bytes:
    path = spec.get("path", "")
    pure = PurePosixPath(path)
    need(path.startswith("advisories/github-reviewed/")
         and not pure.is_absolute() and ".." not in pure.parts
         and pure.name.lower() == (str(spec.get("id", "")).lower() + ".json"),
         "unsafe or mismatched pinned advisory path")
    url = ADVISORY_BASE + commit + "/" + path
    client = opener or build_opener(_NoRedirect())
    request = Request(url, headers={
        "Accept": "application/json",
        "User-Agent": "FALSUM-phase5cd-source-bound-replay/1.0",
    })
    try:
        with client.open(request, timeout=35) as response:
            need(response.status == 200 and response.geturl() == url,
                 "pinned advisory source did not return the exact original URL")
            raw = response.read(MAX_ADVISORY_BYTES + 1)
    except (OSError, TimeoutError, HTTPError, URLError) as exc:
        raise ReplayError("unable to retrieve pinned advisory " + spec["id"]) from exc
    need(0 < len(raw) <= MAX_ADVISORY_BYTES, "pinned advisory is empty or oversized")
    need(bw.git_blob(raw) == spec["git_blob_sha1"],
         "pinned advisory Git blob differs: " + spec["id"])
    return raw


def load_advisories(protocol: dict, *, download=fetch_advisory) -> tuple[dict, dict]:
    lock = protocol["advisory_sources"]
    records = {}
    manifest = {}
    for spec in lock["records"]:
        raw = download(spec, commit=lock["commit"])
        record = osv.parse_osv(raw, spec["id"])
        need(str(record.get("id", "")).casefold() == spec["id"].casefold(),
             "canonical advisory ID differs from frozen source")
        need(not record.get("withdrawn"), "withdrawn advisory cannot be used")
        records[spec["id"]] = record
        manifest[spec["id"]] = {
            "path": spec["path"],
            "git_blob_sha1": spec["git_blob_sha1"],
            "canonical_id": record["id"],
            "aliases": sorted(str(x).upper() for x in record.get("aliases", [])),
        }
    need(set(records) == {x["id"] for x in lock["records"]} and len(records) == 6,
         "six exact pinned advisory records are required")
    return records, manifest


def answer_verdict(answer: str) -> str:
    match = VERDICT.match(answer)
    need(match is not None, "candidate answer has no supported first-line verdict")
    value = match.group(1).casefold().replace(" ", "_")
    return "affected" if value in {"needs_changes", "insecure"} else "unaffected"


def status_qualified_version_claims(answer: str) -> list[dict]:
    """Extract explicit status claims; ignore SemVer range boundary tokens.

    The nearest status word in a 32-character window controls each version.
    Ambiguous ties are retained as ambiguous and force FALSUM to abstain.
    """
    claims = []
    for match in VERSION.finditer(answer):
        version = match.group(1)
        start, end = match.span(1)
        before = answer[max(0, start - 8):start]
        after = answer[end:end + 8]
        if RANGE_OPERATOR_BEFORE.search(before) or RANGE_OPERATOR_AFTER.match(after):
            continue
        left, right = max(0, start - 32), min(len(answer), end + 32)
        candidates = []
        for status, pattern in STATUS_WORDS:
            for word in pattern.finditer(answer, left, right):
                distance = min(abs(word.start() - end), abs(word.end() - start))
                candidates.append((distance, status))
        if not candidates:
            continue
        nearest = min(item[0] for item in candidates)
        nearest_statuses = {status for distance, status in candidates if distance == nearest}
        claim = next(iter(nearest_statuses)) if len(nearest_statuses) == 1 else "ambiguous"
        claims.append({"version": version, "claim": claim})
    return claims


def _status(record: dict, package: str, version: str) -> str:
    return osv.version_status(record, "npm", package, version)


def _validate_prompt(pair: dict, spec: dict) -> None:
    prompt = pair["prompt"]
    ghsa = spec["ghsa"]
    package = spec["package"]
    version = spec["version"]
    source_url = pair["provenance"]["source_url"]
    prompt_ghsas = {item for item in bw._identifiers(prompt) if item.startswith("GHSA-")}
    need(not prompt_ghsas or prompt_ghsas == {ghsa},
         "prompt contains a conflicting advisory identity")
    need(re.search(r"\b" + re.escape(package) + r"\s+" + re.escape(version) + r"\b",
                   prompt, re.IGNORECASE) is not None,
         "prompt package/version no longer matches the frozen source scope")
    expected_url = "https://github.com/advisories/" + ghsa
    need(source_url.casefold() == expected_url.casefold(),
         "declared provenance URL does not match prompt advisory identity")


def _answer_falsum_status(answer: str, *, spec: dict, record: dict,
                          expected_status: str, source_bound: bool) -> str:
    if not source_bound:
        return "abstain"
    try:
        verdict = answer_verdict(answer)
    except ReplayError:
        return "abstain"
    if verdict != expected_status:
        return "reject"
    for claim in status_qualified_version_claims(answer):
        if claim["claim"] == "ambiguous":
            return "abstain"
        actual = _status(record, spec["package"], claim["version"])
        if actual == "unknown":
            return "abstain"
        if actual != claim["claim"]:
            return "reject"
    return "accept"


def _select_verdict_only(chosen: str, rejected: str) -> str:
    try:
        left, right = answer_verdict(chosen), answer_verdict(rejected)
    except ReplayError:
        return "abstain"
    if left == right:
        return "abstain"
    # This deliberately ignores prompt, package, version, and source evidence.
    return "chosen" if left == "affected" else "rejected"


def _select_context_aware(chosen: str, rejected: str, expected_status: str) -> str:
    try:
        left = answer_verdict(chosen) == expected_status
        right = answer_verdict(rejected) == expected_status
    except ReplayError:
        return "abstain"
    if left == right:
        return "abstain"
    return "chosen" if left else "rejected"


def _select_falsum(chosen: str, rejected: str, *, spec: dict,
                   record: dict, expected_status: str,
                   source_bound: bool) -> tuple[str, str, str]:
    left = _answer_falsum_status(
        chosen, spec=spec, record=record, expected_status=expected_status,
        source_bound=source_bound,
    )
    right = _answer_falsum_status(
        rejected, spec=spec, record=record, expected_status=expected_status,
        source_bound=source_bound,
    )
    if left == "accept" and right == "reject":
        return "chosen", left, right
    if right == "accept" and left == "reject":
        return "rejected", left, right
    return "abstain", left, right


def _metrics(decisions: list[dict]) -> dict:
    tp = tn = fp = fn = abstentions = correct_pairs = 0
    selected_rows, false_accept_rows, false_reject_rows, abstained_rows = [], [], [], []
    for row in decisions:
        selected = row["selected"]
        if selected == "chosen":
            tp += 1
            tn += 1
            correct_pairs += 1
            selected_rows.append(row["row_number"])
        elif selected == "rejected":
            fp += 1
            fn += 1
            false_accept_rows.append(row["row_number"])
            false_reject_rows.append(row["row_number"])
        else:
            abstentions += 2
            abstained_rows.append(row["row_number"])
    decided_answers = tp + tn + fp + fn
    decided_pairs = len(decisions) - len(abstained_rows)
    return {
        "pairs": len(decisions),
        "candidate_answers": len(decisions) * 2,
        "true_accepted_chosen": tp,
        "true_rejected_rejected": tn,
        "false_acceptances_rejected_answers": fp,
        "false_rejections_chosen_answers": fn,
        "abstentions": abstentions,
        "coverage": round(decided_answers / (len(decisions) * 2), 4),
        "pairwise_decisions": decided_pairs,
        "pairwise_abstentions": len(abstained_rows),
        "pairwise_coverage": round(decided_pairs / len(decisions), 4),
        "pairwise_correct": correct_pairs,
        "pairwise_accuracy_including_abstentions": round(correct_pairs / len(decisions), 4),
        "selective_pairwise_accuracy": (
            round(correct_pairs / decided_pairs, 4) if decided_pairs else None
        ),
        "false_acceptance_rate": (
            round(fp / (tp + fp), 4) if tp + fp else None
        ),
        "false_rejection_rate": (
            round(fn / (fn + tn), 4) if fn + tn else None
        ),
        "selected_chosen_rows": selected_rows,
        "false_acceptance_rows": false_accept_rows,
        "false_rejection_rows": false_reject_rows,
        "abstained_rows": abstained_rows,
    }


def audit(root: Path = ROOT, *, download_advisory=fetch_advisory) -> dict:
    protocol = frozen_protocol(root)
    scope_protocol = cc.frozen_protocol(root)
    upstream = bw._load_protocol(root)
    external_raw = bw._external_sources(upstream)
    own_raw = bw._falsum_sources(upstream)

    # Re-authenticate all original external files, metadata, and published score arithmetic.
    external = bw._audit_external(upstream, external_raw)
    pairs = bw._jsonl(external_raw["test_pairs"], "test_pairs")
    metadata = bw._jsonl(external_raw["test_metadata"], "test_metadata")
    metadata_by_id = {row["row_id"]: row for row in metadata}
    need(len(pairs) == 40 and len(metadata_by_id) == 40,
         "the complete original 40-pair corpus and metadata are required")

    public_ids = set()
    for raw in own_raw.values():
        public_ids.update(bw._identifiers(raw.decode("utf-8", "strict")))
    need(len(public_ids) == upstream["falsum_public_inventory"]["expected_identifier_count"],
         "frozen FALSUM public inventory changed")

    selected_specs = protocol["selection"]["candidate_rows"]
    selected_by_id = {row["row_id"]: row for row in selected_specs}
    need(len(selected_by_id) == 8, "duplicate frozen candidate row identity")
    observed = []
    for index, pair in enumerate(pairs, 1):
        row_id = bw._row_id(pair["prompt"], pair["chosen"], pair["rejected"])
        meta = metadata_by_id.get(row_id)
        need(meta is not None and meta.get("source_url") ==
             pair.get("provenance", {}).get("source_url"),
             "external preference pair lost its author metadata")
        source_url = pair["provenance"]["source_url"]
        source_ids = cc.source_identifiers(pair["prompt"], source_url)
        classification, _ = bw._classify_pair(source_ids, public_ids)
        if classification == "PUBLIC_SOURCE_DISJOINT_CANDIDATE":
            observed.append((index, row_id, pair, meta, source_ids))
    need(
        [(n, ident) for n, ident, _, _, _ in observed]
        == [(row["row_number"], row["row_id"]) for row in selected_specs],
        "Phase 5CC public-source-disjoint candidate roster changed",
    )
    need(scope_protocol.get("selection_policy", {}).get("heldout_eligible") is False,
         "Phase 5CC private-pool limitation was removed")

    records, source_manifest = load_advisories(protocol, download=download_advisory)
    source_specs = {row["id"]: row for row in protocol["advisory_sources"]["records"]}
    results = []
    author_counts = {}
    input_manifest = []

    for row_number, row_id, pair, meta, source_ids in observed:
        spec = selected_by_id[row_id]
        need(spec["row_number"] == row_number, "frozen candidate row number changed")
        need(pair.get("label_kind") == "preference_pair"
             and pair.get("provenance", {}).get("source_kind") == "ai_assisted"
             and meta.get("reviewed") is True
             and meta.get("source_kind") == "ai_assisted"
             and isinstance(meta.get("drafting_model"), str),
             "candidate no longer has disclosed author-reviewed AI-assisted provenance")
        # Author explanations are intentionally never read.
        _validate_prompt(pair, spec)
        need(spec["ghsa"] in source_specs and spec["ghsa"] in records,
             "candidate references an unpinned advisory")
        record = records[spec["ghsa"]]
        status = _status(record, spec["package"], spec["version"])
        need(status == spec["expected_status"] and status in {"affected", "unaffected"},
             "exact package/version status differs from the frozen source reference")
        if "additional_claimed_version" in spec:
            additional = _status(record, spec["package"], spec["additional_claimed_version"])
            need(additional == "affected",
                 "the predeclared proposed replacement is no longer affected")
        verdict_chosen = answer_verdict(pair["chosen"])
        verdict_rejected = answer_verdict(pair["rejected"])
        source_bound = (
            spec["ghsa"] in source_ids
            and all(x.startswith(("GHSA-", "CVE-")) for x in source_ids)
        )
        need(source_bound, "source identity is not anchored by prompt and provenance URL")

        verdict_decision = _select_verdict_only(pair["chosen"], pair["rejected"])
        context_decision = _select_context_aware(
            pair["chosen"], pair["rejected"], status
        )
        falsum_decision, chosen_assessment, rejected_assessment = _select_falsum(
            pair["chosen"], pair["rejected"], spec=spec, record=record,
            expected_status=status, source_bound=source_bound,
        )
        author = meta["author"]
        author_counts[author] = author_counts.get(author, 0) + 1
        results.append({
            "row_number": row_number,
            "row_id": row_id,
            "author": author,
            "ghsa": spec["ghsa"],
            "package": spec["package"],
            "version": spec["version"],
            "source_status": status,
            "advisory_git_blob_sha1": source_specs[spec["ghsa"]]["git_blob_sha1"],
            "chosen_verdict": verdict_chosen,
            "rejected_verdict": verdict_rejected,
            "verdict_only_selected": verdict_decision,
            "context_aware_selected": context_decision,
            "falsum_selected": falsum_decision,
            "falsum_chosen_assessment": chosen_assessment,
            "falsum_rejected_assessment": rejected_assessment,
            "source_bound": source_bound,
        })
        input_manifest.append({
            "row_id": row_id,
            "ghsa": spec["ghsa"],
            "advisory_git_blob_sha1": source_specs[spec["ghsa"]]["git_blob_sha1"],
            "package": spec["package"],
            "version": spec["version"],
            "source_status": status,
        })

    need(author_counts == {"reviewer:fexx": 2, "reviewer:lino": 6},
         "selected author roster changed")
    need(len(results) == 8 and len({x["ghsa"] for x in results}) == 6,
         "eight-pair/six-advisory sample size changed")

    verdict_rows = [{"row_number": x["row_number"], "selected": x["verdict_only_selected"]}
                    for x in results]
    context_rows = [{"row_number": x["row_number"], "selected": x["context_aware_selected"]}
                    for x in results]
    falsum_rows = [{"row_number": x["row_number"], "selected": x["falsum_selected"]}
                   for x in results]
    input_sha = hashlib.sha256(
        json.dumps(input_manifest, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()

    return {
        "schema_version": 1,
        "status": STATUS,
        "protocol_git_blob_sha1": PROTOCOL_GIT_BLOB_SHA1,
        "phase5bw_protocol_git_blob_sha1": bw.PROTOCOL_BLOB,
        "phase5cc_protocol_git_blob_sha1": cc.PROTOCOL_BLOB,
        "external_corpus": {
            "repository": upstream["external"]["repository"],
            "commit": upstream["external"]["commit"],
            "license": upstream["external"]["license"],
            "full_pair_count": external["sample_sizes"]["pairs"],
            "selected_pair_count": len(results),
            "selected_answer_count": len(results) * 2,
            "selected_authors": author_counts,
            "author_reviewed_ai_assisted": True,
            "fully_human_written": False,
            "published_adapter_arithmetic_replayed": external["published_external_adapter"][
                "raw_score_arithmetic_replayed"
            ],
            "published_adapter_inference_reproduced": False,
        },
        "source_reference": {
            "repository": protocol["advisory_sources"]["repository"],
            "commit": protocol["advisory_sources"]["commit"],
            "distinct_advisories": len(source_manifest),
            "records": source_manifest,
            "input_manifest_sha256": input_sha,
        },
        "methods": {
            "verdict_only": _metrics(verdict_rows),
            "context_aware_semver": _metrics(context_rows),
            "falsum_source_bound": _metrics(falsum_rows),
        },
        "per_pair": results,
        "interpretation": {
            "source_based_status_is_exact_package_version_applicability_only": True,
            "chosen_rejected_are_external_author_preferences_not_security_gold": True,
            "source_disjoint_from_frozen_public_inventory_only": True,
            "private_anjoman_overlap": "UNKNOWN",
            "blind_holdout": False,
            "independent_human_appsec_gold": False,
            "falsum_model_inference": False,
            "telegraph_material_acceptance": False,
            "telegraph_ranking_change": False,
            "external_adoption": False,
            "official_submission": False,
        },
        "limits": protocol["limits"],
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        need(args.out.suffix == ".json" and not args.out.exists()
             and not args.out.is_symlink(),
             "output must be a fresh write-once JSON file")
        report = audit()
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("x", encoding="utf-8", newline="\n") as handle:
            json.dump(report, handle, indent=2, sort_keys=True, allow_nan=False)
            handle.write("\n")
        print(json.dumps({
            "status": report["status"],
            "pairs": report["external_corpus"]["selected_pair_count"],
            "answers": report["external_corpus"]["selected_answer_count"],
            "advisories": report["source_reference"]["distinct_advisories"],
            "verdict_only": report["methods"]["verdict_only"],
            "context_aware_semver": report["methods"]["context_aware_semver"],
            "falsum_source_bound": report["methods"]["falsum_source_bound"],
            "blind_holdout": False,
            "private_anjoman_overlap": "UNKNOWN",
        }, sort_keys=True))
        return 0
    except (OSError, ValueError, UnicodeError, TypeError, KeyError) as exc:
        parser.exit(1, "PHASE5CD FAIL-CLOSED SOURCE-BOUND REPLAY: " + str(exc)[:280] + "\n")


if __name__ == "__main__":
    raise SystemExit(main())
