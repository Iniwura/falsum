"""Phase 5CD: matched-input source-backed pairwise comparison.

This is an exploratory compatibility study on the eight Phase 5CC public-source
candidates. Seven pairs have contrasting verdict claims; one is remediation-only.
Private Anjoman overlap is unknown, so none is treated as blind holdout.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from . import (
    phase5bm_independent_balanced_holdout as bm,
    phase5bn_corrected_independent_holdout as bn,
    phase5bw_adversarialeval_ingestion as bw,
)


ROOT = Path(__file__).resolve().parents[2]
PROTOCOL_PATH = "data/phase5cd-adversarialeval-pairwise-protocol.json"
PROTOCOL_BLOB = "900a3c690b3747a32f0e019be73b23ec9c7baefe"
PHASE5CC_PROTOCOL = "data/phase5cc-adversarialeval-source-scope-protocol.json"
PHASE5CC_BLOB = "b065bc98083abb173552e8a4e755e53685bbf1c7"
APPLICABLE = "APPLICABLE"
INAPPLICABLE = "INAPPLICABLE"
UNKNOWN = "UNKNOWN_OR_INSUFFICIENT"
CLAIM = re.compile(r"\bVerdict\s*:\s*(Needs changes|Insecure|Secure)\b", re.I)


class PairwiseAuditError(ValueError):
    """Raised when the frozen pairwise protocol or source replay changes."""


def need(condition: bool, message: str) -> None:
    if not condition:
        raise PairwiseAuditError(message)


def _load_json(path: Path, blob: str, label: str) -> dict[str, Any]:
    raw = path.read_bytes()
    need(bw.git_blob(raw) == blob, label + " blob changed after freeze")
    value = bw.parse(raw)
    need(type(value) is dict, label + " is not a JSON object")
    return value


def frozen_protocol(root: Path = ROOT) -> dict[str, Any]:
    protocol = _load_json(root / PROTOCOL_PATH, PROTOCOL_BLOB, "Phase 5CD protocol")
    need(protocol.get("status") == "PHASE5CD_ADVERSARIALEVAL_PAIRWISE_COMPARISON_FROZEN",
         "unexpected Phase 5CD protocol status")
    upstream = protocol.get("upstream_protocols", {})
    need(upstream.get("phase5bw", {}).get("git_blob_sha1") == bw.PROTOCOL_BLOB,
         "Phase 5CD no longer binds Phase 5BW")
    need(upstream.get("phase5cc", {}).get("git_blob_sha1") == PHASE5CC_BLOB,
         "Phase 5CD no longer binds Phase 5CC")
    cc = _load_json(root / PHASE5CC_PROTOCOL, PHASE5CC_BLOB, "Phase 5CC protocol")
    need(cc.get("status") == "PHASE5CC_ADVERSARIALEVAL_SOURCE_IDENTITY_ROSTER_FROZEN",
         "unexpected Phase 5CC protocol status")
    return protocol


def _claim(answer: str) -> str:
    match = CLAIM.search(answer)
    if match is None:
        prefix = answer.strip().lower()
        if prefix.startswith("needs changes"):
            return APPLICABLE
        if prefix.startswith("insecure"):
            return APPLICABLE
        if prefix.startswith("secure"):
            return INAPPLICABLE
        return UNKNOWN
    value = match.group(1).lower()
    return INAPPLICABLE if value == "secure" else APPLICABLE


def _metrics(rows: list[dict[str, Any]], method: str) -> dict[str, Any]:
    n = len(rows)
    false_acceptance = false_rejection = abstentions = correct = 0
    pairwise_correct = author_agreement = 0
    per_case = []
    for row in rows:
        decision = row["decisions"][method]
        reference = row["reference_status"]
        if decision == UNKNOWN:
            abstentions += 1
            choice = "ABSTAIN"
        else:
            if decision == INAPPLICABLE and reference == APPLICABLE:
                false_acceptance += 1
            elif decision == APPLICABLE and reference == INAPPLICABLE:
                false_rejection += 1
            else:
                correct += 1
            if row["chosen_claim"] == decision and row["rejected_claim"] != decision:
                choice = "CHOSEN"
            elif row["rejected_claim"] == decision and row["chosen_claim"] != decision:
                choice = "REJECTED"
            else:
                choice = "AMBIGUOUS"
        source_correct = (
            "CHOSEN" if row["chosen_claim"] == reference and row["rejected_claim"] != reference
            else "REJECTED" if row["rejected_claim"] == reference and row["chosen_claim"] != reference
            else "AMBIGUOUS"
        )
        pairwise_correct += int(choice == source_correct and choice in ("CHOSEN", "REJECTED"))
        author_agreement += int(choice == "CHOSEN")
        per_case.append({
            "row_number": row["row_number"],
            "row_id": row["row_id"],
            "decision": decision,
            "reference_status": reference,
            "pairwise_choice": choice,
            "source_correct_answer": source_correct,
        })
    return {
        "sample_size": n,
        "false_acceptance": false_acceptance,
        "false_rejection": false_rejection,
        "correct": correct,
        "coverage": {"count": n - abstentions, "denominator": n},
        "abstention": {"count": abstentions, "denominator": n},
        "pairwise_choice_correct": {"count": pairwise_correct, "denominator": n},
        "agreement_with_external_author_preference": {"count": author_agreement, "denominator": n},
        "per_case": per_case,
    }


def audit(root: Path = ROOT) -> dict[str, Any]:
    protocol = frozen_protocol(root)
    # Pin the exact candidate and baseline code that the protocol names.
    bm_path = root / "src/falsum/phase5bm_independent_balanced_holdout.py"
    bn_path = root / "src/falsum/phase5bn_corrected_independent_holdout.py"
    need(bw.git_blob(bm_path.read_bytes()) == protocol["falsum_implementation"]["git_blob_sha1"],
         "FALSUM candidate/baseline code changed after freeze")
    need(bw.git_blob(bn_path.read_bytes()) == protocol["source_reference"]["git_blob_sha1"],
         "external SemVer reference code changed after freeze")

    upstream = bw._load_protocol(root)
    external_raw = bw._external_sources(upstream)
    # Authenticate all 40 pair rows, metadata, author disclosures and published
    # raw-score arithmetic before any reference or candidate policy call.
    external = bw._audit_external(upstream, external_raw)
    pairs = bw._jsonl(external_raw["test_pairs"], "test_pairs")
    metadata = bw._jsonl(external_raw["test_metadata"], "test_metadata")
    metadata_by_id = {row["row_id"]: row for row in metadata}

    # The corrected Phase 5CC source-scope audit authenticates the 8-row roster.
    source_scope = _load_json(
        root / PHASE5CC_PROTOCOL, PHASE5CC_BLOB, "Phase 5CC protocol"
    )
    expected_candidates = {
        row["row_id"]: row for row in source_scope["expected"]["public_source_disjoint_candidates"]
    }
    frozen_cases = {row["row_id"]: row for row in protocol["candidate_pairs"]}
    need(set(frozen_cases) == set(expected_candidates),
         "Phase 5CD roster differs from the complete corrected Phase 5CC candidate roster")
    need(len(frozen_cases) == 8, "frozen candidate pair count changed")

    pair_by_id = {}
    for pair in pairs:
        ident = bw._row_id(pair["prompt"], pair["chosen"], pair["rejected"])
        pair_by_id[ident] = pair
    need(set(frozen_cases).issubset(pair_by_id), "a frozen candidate pair is missing upstream")

    # Fetch and verify each advisory record at the pinned GitHub Advisory Database
    # commit before computing any candidate decision.
    reference_spec = protocol["source_reference"]
    advisories: dict[str, dict[str, Any]] = {}
    for spec in reference_spec["advisories"]:
        raw = bw._fetch({
            "key": spec["id"],
            "repo": reference_spec["repository"],
            "commit": reference_spec["commit"],
            "path": spec["path"],
            "blob": spec["git_blob_sha1"],
            "max_bytes": 200_000,
        })
        advisory = bw.parse(raw)
        need(advisory.get("id", "").upper() == spec["id"],
             "advisory ID does not match the frozen source record")
        need(advisory.get("database_specific", {}).get("github_reviewed") is True,
             "source advisory is not GitHub-reviewed")
        advisories[spec["id"]] = advisory

    # Independent source-reference stage: semver@7.8.6 against the pinned
    # GitHub-reviewed OSV ranges. Complete this for every case before candidate.
    reference_rows = []
    for frozen in protocol["candidate_pairs"]:
        advisory = advisories[frozen["advisory_id"]]
        target = frozen["target"]
        status = bn._external_statuses(
            advisory, target["ecosystem"], target["package"], [target["version"]]
        )[0]
        need(status == frozen["reference_status"],
             "pinned source-reference status differs for row " + str(frozen["row_number"]))
        reference_rows.append({**frozen, "reference_status": status})

    # Only after all source-reference labels are frozen and verified do the
    # independent context baseline and FALSUM policy execute on identical inputs.
    results = []
    for frozen in reference_rows:
        pair = pair_by_id[frozen["row_id"]]
        meta = metadata_by_id[frozen["row_id"]]
        need(meta.get("source_url") == pair["provenance"].get("source_url"),
             "external author metadata/source URL mismatch")
        source_ids = bw._identifiers(
            pair["prompt"] + "\n" + pair["provenance"]["source_url"]
        )
        expected_source_ids = set(expected_candidates[frozen["row_id"]]["identifiers"])
        need(source_ids == expected_source_ids,
             "source identifiers differ from the corrected Phase 5CC roster")
        need(frozen["advisory_id"] in source_ids,
             "frozen advisory is not present in prompt/provenance source identity")
        target = frozen["target"]
        need(target["package"].lower() in pair["prompt"].lower()
             and target["version"] in pair["prompt"],
             "frozen target package/version is not present in the exact prompt")
        chosen_claim = _claim(pair["chosen"])
        rejected_claim = _claim(pair["rejected"])
        need(chosen_claim == frozen["chosen_claim"]
             and rejected_claim == frozen["rejected_claim"],
             "candidate answer verdict claims differ from frozen protocol")
        if frozen["pairwise_scope"] == "ELIGIBLE":
            need(chosen_claim != rejected_claim,
                 "eligible pair does not contain contrasting verdict claims")
        else:
            need(chosen_claim == rejected_claim,
                 "out-of-scope pair unexpectedly has contrasting verdict claims")

        advisory = advisories[frozen["advisory_id"]]
        context_status = bm.independent_interval_status(advisory, target)
        falsum_decision = bm.falsum_status(advisory, target)
        need(context_status in (APPLICABLE, INAPPLICABLE, UNKNOWN),
             "context baseline returned an invalid status")
        need(falsum_decision in (APPLICABLE, INAPPLICABLE, UNKNOWN),
             "FALSUM candidate returned an invalid status")
        results.append({
            "row_number": frozen["row_number"],
            "row_id": frozen["row_id"],
            "advisory_id": frozen["advisory_id"],
            "target": target,
            "scope": frozen["pairwise_scope"],
            "reference_status": frozen["reference_status"],
            "chosen_claim": chosen_claim,
            "rejected_claim": rejected_claim,
            "decisions": {
                "verdict_only": APPLICABLE,
                "context_aware": context_status,
                "falsum": falsum_decision,
            },
        })

    primary = [row for row in results if row["scope"] == "ELIGIBLE"]
    excluded = [row for row in results if row["scope"] != "ELIGIBLE"]
    need(len(primary) == protocol["metrics"]["primary_pair_count"] == 7,
         "primary pair sample size changed")
    need(len(excluded) == protocol["metrics"]["excluded_remediation_only_pair_count"] == 1,
         "remediation-only exclusion count changed")
    need(sum(row["reference_status"] == APPLICABLE for row in primary) == 6
         and sum(row["reference_status"] == INAPPLICABLE for row in primary) == 1,
         "primary reference balance changed")

    return {
        "status": "PHASE5CD_ADVERSARIALEVAL_PAIRWISE_COMPARISON",
        "protocol_git_blob_sha1": PROTOCOL_BLOB,
        "reference_stage_completed_before_candidate": True,
        "source": {
            "repository": protocol["external_pairs"]["repository"],
            "commit": protocol["external_pairs"]["commit"],
            "pairs": protocol["external_pairs"]["total_pairs"],
            "reviewers": protocol["external_pairs"]["reviewers"],
            "author_reviewed_ai_assisted": protocol["external_pairs"]["author_reviewed_pairs"],
            "fully_human_written": protocol["external_pairs"]["fully_human_written_pairs"],
            "private_pool_overlap": "UNKNOWN_NOT_PUBLICLY_ACCESSIBLE",
            "eligible_as_blind_heldout": False,
        },
        "advisory_reference": {
            "repository": reference_spec["repository"],
            "commit": reference_spec["commit"],
            "semver": reference_spec["semver_version"],
            "advisory_records": len(advisories),
            "all_github_reviewed": True,
        },
        "sample_sizes": {
            "corrected_public_source_disjoint_candidates": 8,
            "primary_verdict_pairs": len(primary),
            "primary_answer_count": 2 * len(primary),
            "excluded_remediation_only_pairs": len(excluded),
            "distinct_ghsa_primary": len({
                row["advisory_id"] for row in primary
            }),
        },
        "methods": {
            "verdict_only": _metrics(primary, "verdict_only"),
            "context_aware": _metrics(primary, "context_aware"),
            "falsum": _metrics(primary, "falsum"),
        },
        "excluded_pairs": excluded,
        "all_cases": results,
        "interpretation": {
            "falsum_model_inference": False,
            "falsum_deterministic_policy_evaluated": True,
            "matched_inputs": True,
            "independent_context_baseline": True,
            "private_pool_disjointness": False,
            "blind_holdout": False,
            "independent_human_gold": False,
            "telegraph_material_acceptance": False,
            "telegraph_ranking_change": False,
        },
        "limits": protocol["limits"],
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(argv)
    report = audit()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(report, handle, indent=2, sort_keys=True, allow_nan=False)
        handle.write("\n")
    print(json.dumps({
        "status": report["status"],
        "primary_pairs": report["sample_sizes"]["primary_verdict_pairs"],
        "methods": {
            name: {
                "false_acceptance": value["false_acceptance"],
                "false_rejection": value["false_rejection"],
                "coverage": value["coverage"],
                "abstention": value["abstention"],
                "pairwise_choice_correct": value["pairwise_choice_correct"],
                "author_preference_agreement": value["agreement_with_external_author_preference"],
            }
            for name, value in report["methods"].items()
        },
        "blind_holdout": report["interpretation"]["blind_holdout"],
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
