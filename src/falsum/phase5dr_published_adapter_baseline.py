"""Phase5DR: add the published external adapter as a fourth matched-input baseline.

The FALSUM decisions are reused unchanged from Phase5CD. This phase only
re-authenticates and joins the external authors' published raw scores for the
same eight frozen pairs. It does not rerun either model.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

from . import phase5bw_adversarialeval_ingestion as bw
from . import phase5cc_adversarialeval_source_scope as cc
from . import phase5cd_adversarialeval_source_bound_replay as cd

ROOT = Path(__file__).resolve().parents[2]
PROTOCOL_PATH = "data/phase5dr-adversarialeval-published-adapter-protocol.json"
PROTOCOL_BLOB_SHA1 = "247232a6d3dba739f2fa8ef001e31c7acee97d11"
STATUS = "PHASE5DR_PUBLISHED_ADAPTER_BASELINE_COMPARISON"


class BaselineReplayError(ValueError):
    """Raised when the frozen baseline join cannot be reproduced."""


def need(condition: bool, message: str) -> None:
    if not condition:
        raise BaselineReplayError(message)


def frozen_protocol(root: Path = ROOT) -> dict[str, Any]:
    raw = (root / PROTOCOL_PATH).read_bytes()
    need(bw.git_blob(raw) == PROTOCOL_BLOB_SHA1,
         "Phase5DR protocol blob changed after freeze")
    protocol = bw.parse(raw)
    need(type(protocol) is dict
         and protocol.get("schema_version") == 1
         and protocol.get("status") ==
             "PHASE5DR_PUBLISHED_ADAPTER_BASELINE_COMPARISON_FROZEN_BEFORE_IMPLEMENTATION",
         "invalid Phase5DR protocol")
    upstream = protocol.get("upstream_protocols", {})
    need(upstream.get("phase5bw", {}).get("git_blob_sha1") == bw.PROTOCOL_BLOB,
         "Phase5DR no longer binds Phase5BW")
    need(upstream.get("phase5cc", {}).get("git_blob_sha1") == cc.PROTOCOL_BLOB,
         "Phase5DR no longer binds Phase5CC")
    need(upstream.get("phase5cd", {}).get("git_blob_sha1") == cd.PROTOCOL_GIT_BLOB_SHA1,
         "Phase5DR no longer binds Phase5CD")
    need(protocol.get("implementation_constraints", {}).get("no_new_candidate_inference") is True,
         "Phase5DR must not rerun candidate inference")
    need(protocol.get("selection", {}).get("blind_holdout") is False
         and protocol.get("selection", {}).get("private_anjoman_overlap") == "UNKNOWN",
         "Phase5DR must preserve the private-pool limitation")
    need(len(protocol.get("selection", {}).get("candidate_rows", [])) == 8,
         "Phase5DR requires the exact eight-row frozen candidate roster")
    return protocol


def select_from_scores(chosen_score: float, rejected_score: float) -> str:
    """Apply the external publisher's strict higher-score preference rule."""
    need(type(chosen_score) in (int, float)
         and type(rejected_score) in (int, float)
         and math.isfinite(chosen_score)
         and math.isfinite(rejected_score),
         "published adapter scores must be finite numbers")
    if chosen_score > rejected_score:
        return "chosen"
    if chosen_score < rejected_score:
        return "rejected"
    return "abstain"


def build_comparison(
    protocol: dict[str, Any],
    phase5cd_report: dict[str, Any],
    raw_scores: list[dict[str, Any]],
) -> dict[str, Any]:
    """Join published score directions to the unchanged Phase5CD decisions."""
    specs = protocol["selection"]["candidate_rows"]
    expected_ids = [row["row_id"] for row in specs]
    cd_rows = phase5cd_report.get("per_pair")
    need(type(cd_rows) is list and len(cd_rows) == 8,
         "Phase5CD did not return exactly eight frozen candidate rows")
    need([row.get("row_id") for row in cd_rows] == expected_ids,
         "Phase5CD candidate order or row identities changed")

    score_by_id: dict[str, dict[str, Any]] = {}
    for record in raw_scores:
        need(type(record) is dict, "published raw score row is not an object")
        ident = record.get("row_id")
        need(isinstance(ident, str) and ident and ident not in score_by_id,
             "published raw score row identity is missing or duplicated")
        need(record.get("file") == "data/test/security_review.test.jsonl",
             "published raw score references an unexpected input file")
        chosen = record.get("chosen")
        rejected = record.get("rejected")
        need(type(chosen) in (int, float) and type(rejected) in (int, float)
             and math.isfinite(chosen) and math.isfinite(rejected),
             "published raw score contains a nonfinite or invalid value")
        measured = 1.0 if chosen > rejected else 0.5 if chosen == rejected else 0.0
        need(record.get("correct") == measured,
             "published correctness flag disagrees with raw score ordering")
        score_by_id[ident] = record

    need(len(raw_scores) == 40 and len(score_by_id) == 40,
         "the authenticated external raw-score file must contain 40 unique rows")
    need(set(expected_ids).issubset(score_by_id),
         "published raw scores do not cover every frozen candidate row")

    per_pair = []
    external_decisions = []
    for cd_row, spec in zip(cd_rows, specs):
        record = score_by_id[spec["row_id"]]
        selected = select_from_scores(record["chosen"], record["rejected"])
        external_decisions.append({
            "row_number": spec["row_number"],
            "selected": selected,
        })
        direction = (
            "chosen_score_higher" if selected == "chosen"
            else "rejected_score_higher" if selected == "rejected"
            else "exact_tie"
        )
        per_pair.append({
            "row_number": spec["row_number"],
            "row_id": spec["row_id"],
            "ghsa": spec["ghsa"],
            "published_external_adapter_selected": selected,
            "published_external_adapter_score_direction": direction,
            "verdict_only_selected": cd_row["verdict_only_selected"],
            "context_aware_selected": cd_row["context_aware_selected"],
            "falsum_source_bound_selected": cd_row["falsum_selected"],
        })

    external_metrics = cd._metrics(external_decisions)
    phase5cd_method_fields = {
        "verdict_only": "verdict_only_selected",
        "context_aware_semver": "context_aware_selected",
        "falsum_source_bound": "falsum_selected",
    }
    for method, field in phase5cd_method_fields.items():
        replayed = cd._metrics([
            {"row_number": row["row_number"], "selected": row[field]}
            for row in cd_rows
        ])
        need(replayed == phase5cd_report["methods"][method],
             f"Phase5CD {method} per-pair decisions disagree with its aggregate metrics")
    methods = {
        "verdict_only": phase5cd_report["methods"]["verdict_only"],
        "context_aware_semver": phase5cd_report["methods"]["context_aware_semver"],
        "falsum_source_bound": phase5cd_report["methods"]["falsum_source_bound"],
        "published_external_adapter": external_metrics,
    }
    falsum_accuracy = methods["falsum_source_bound"]["pairwise_accuracy_including_abstentions"]
    external_accuracy = external_metrics["pairwise_accuracy_including_abstentions"]
    return {
        "schema_version": 1,
        "status": STATUS,
        "protocol_git_blob_sha1": PROTOCOL_BLOB_SHA1,
        "phase5bw_protocol_git_blob_sha1": bw.PROTOCOL_BLOB,
        "phase5cc_protocol_git_blob_sha1": cc.PROTOCOL_BLOB,
        "phase5cd_protocol_git_blob_sha1": cd.PROTOCOL_GIT_BLOB_SHA1,
        "external_baseline": {
            "repository": protocol["external_baseline"]["repository"],
            "commit": protocol["external_baseline"]["commit"],
            "license": protocol["external_baseline"]["license"],
            "raw_score_path": protocol["external_baseline"]["raw_score_path"],
            "raw_score_git_blob_sha1": protocol["external_baseline"]["raw_score_git_blob_sha1"],
            "published_overall_result": protocol["external_baseline"]["original_published_result"],
            "raw_score_arithmetic_reauthenticated": True,
            "model_inference_reproduced": False,
        },
        "candidate_sample": {
            "pairs": 8,
            "answers": 16,
            "distinct_ghsa_identifiers": 6,
            "public_source_disjointness": "FROZEN_FOUR_FILE_PUBLIC_INVENTORY_ONLY",
            "private_anjoman_overlap": "UNKNOWN",
            "blind_holdout": False,
            "independent_human_appsec_gold": False,
            "authors": phase5cd_report["external_corpus"]["selected_authors"],
            "author_reviewed_ai_assisted": True,
            "fully_human_written": False,
        },
        "methods": methods,
        "comparison": {
            "falsum_source_bound_correct_pairs": methods["falsum_source_bound"]["pairwise_correct"],
            "published_external_adapter_correct_pairs": external_metrics["pairwise_correct"],
            "falsum_minus_published_adapter_pairwise_accuracy": round(
                falsum_accuracy - external_accuracy, 4
            ),
            "interpretation": "Bounded preference-agreement delta on the same eight pairs; not a generalized accuracy estimate.",
        },
        "per_pair": per_pair,
        "interpretation": {
            "matched_inputs_across_all_four_methods": True,
            "falsum_candidate_decisions_reused_unchanged_from_phase5cd": True,
            "published_external_adapter_inference_reproduced": False,
            "raw_score_arithmetic_reauthenticated": True,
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
        "limits": protocol["interpretation_limits"],
    }


def audit(root: Path = ROOT) -> dict[str, Any]:
    protocol = frozen_protocol(root)
    bw_lock = bw._load_protocol(root)
    ext = bw_lock["external"]
    score_spec = next(row for row in ext["files"] if row["key"] == "raw_scores")
    need(score_spec["path"] == protocol["external_baseline"]["raw_score_path"]
         and score_spec["blob"] == protocol["external_baseline"]["raw_score_git_blob_sha1"],
         "raw-score source no longer matches the precommitted external baseline")
    score_raw = bw._fetch({
        **score_spec,
        "repo": ext["repository"],
        "commit": ext["commit"],
    })
    need(bw.git_blob(score_raw) == score_spec["blob"],
         "published raw-score Git blob changed")

    # Phase5CD re-authenticates all 40 pairs, author metadata, the published
    # raw-score arithmetic, the eight-row source roster and six advisory blobs.
    phase5cd_report = cd.audit(root)
    raw_scores = bw.parse(score_raw)
    need(type(raw_scores) is list, "published raw-score file is not a JSON array")
    return build_comparison(protocol, phase5cd_report, raw_scores)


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
            "pairs": report["candidate_sample"]["pairs"],
            "answers": report["candidate_sample"]["answers"],
            "verdict_only": report["methods"]["verdict_only"],
            "context_aware_semver": report["methods"]["context_aware_semver"],
            "falsum_source_bound": report["methods"]["falsum_source_bound"],
            "published_external_adapter": report["methods"]["published_external_adapter"],
            "falsum_minus_external_delta": report["comparison"]["falsum_minus_published_adapter_pairwise_accuracy"],
            "blind_holdout": False,
            "private_anjoman_overlap": "UNKNOWN",
        }, sort_keys=True))
        return 0
    except (OSError, ValueError, UnicodeError, TypeError, KeyError, AttributeError) as exc:
        parser.exit(1, "PHASE5DR FAIL-CLOSED BASELINE COMPARISON: " + str(exc)[:280] + "\n")


if __name__ == "__main__":
    raise SystemExit(main())
