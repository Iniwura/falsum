"""Replay VulnRank's CVSS field mapping from a sanitized parsed-source projection.

This is not an exact NVD HTTP-response replay. Phase5DG retained the raw-body
hashes and parsed CVSS metadata, but not the raw NVD bodies or original metric
array order. This runner executes pinned public provider functions against the
preserved CVSS v3.1 projection and explicitly measures order invariance.
"""
from __future__ import annotations

import argparse
import ast
from datetime import datetime, timezone
import hashlib
import itertools
import json
from pathlib import Path
import re
import subprocess
from types import SimpleNamespace
from typing import Any

DEFAULT_PROTOCOL = Path("data/phase5dq-vulnrank-projection-protocol.json")
DEFAULT_SNAPSHOT = Path("data/phase5dq-vulnrank-projection-snapshot.json")


class ProjectionError(RuntimeError):
    """Raised when a pinned projection or provider source contract is invalid."""


def _json_object(raw: bytes, label: str) -> dict[str, Any]:
    try:
        value = json.loads(raw.decode("utf-8", "strict"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ProjectionError(f"{label} is not strict UTF-8 JSON") from exc
    if not isinstance(value, dict):
        raise ProjectionError(f"{label} root is not an object")
    return value


def _git_blob_sha1(raw: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()


def load_inputs(
    protocol_path: Path = DEFAULT_PROTOCOL,
    snapshot_path: Path = DEFAULT_SNAPSHOT,
) -> tuple[dict[str, Any], dict[str, Any]]:
    protocol = _json_object(protocol_path.read_bytes(), str(protocol_path))
    snapshot_raw = snapshot_path.read_bytes()
    snapshot = _json_object(snapshot_raw, str(snapshot_path))

    if protocol.get("schema_version") != 1:
        raise ProjectionError("unsupported Phase5DQ protocol schema")
    if protocol.get("status") != "FROZEN_BEFORE_IMPLEMENTATION":
        raise ProjectionError("Phase5DQ protocol is not frozen")
    if protocol.get("snapshot_path") != snapshot_path.as_posix():
        raise ProjectionError("protocol snapshot path mismatch")
    snapshot_sha = hashlib.sha256(snapshot_raw).hexdigest()
    if snapshot_sha != protocol.get("snapshot_sha256"):
        raise ProjectionError(
            f"snapshot SHA-256 mismatch: expected {protocol.get('snapshot_sha256')}, got {snapshot_sha}"
        )
    if snapshot.get("snapshot_kind") != protocol.get("snapshot_kind"):
        raise ProjectionError("snapshot kind differs from the frozen protocol")
    if snapshot.get("source_artifact") != protocol.get("source_artifact"):
        raise ProjectionError("source artifact provenance differs from the frozen protocol")
    if snapshot.get("provider") != protocol.get("provider"):
        raise ProjectionError("provider source pins differ from the frozen protocol")
    if snapshot.get("sources", {}).get("nvd", {}).get("raw_response_bodies_persisted") is not False:
        raise ProjectionError("snapshot must state that raw NVD response bodies were not retained")
    if snapshot.get("sources", {}).get("nvd", {}).get("source_order_preserved") is not False:
        raise ProjectionError("snapshot must preserve the source-order limitation")

    cases = snapshot.get("cases")
    cohort = protocol.get("cohort", {})
    if not isinstance(cases, list) or len(cases) != cohort.get("total_cases"):
        raise ProjectionError("snapshot case count differs from the frozen cohort")
    ids = [case.get("cve_id") for case in cases if isinstance(case, dict)]
    if len(ids) != len(cases) or len(set(ids)) != len(ids):
        raise ProjectionError("snapshot CVE identities are malformed or duplicated")
    if ids != cohort.get("cve_ids"):
        raise ProjectionError("snapshot CVE identities differ from the frozen cohort")

    primary_count = 0
    no_primary_count = 0
    kev_count = 0
    non_kev_count = 0
    for case in cases:
        cve_id = case.get("cve_id", "")
        if not re.fullmatch(r"CVE-\d{4}-\d{4,19}", cve_id):
            raise ProjectionError(f"invalid CVE identity: {cve_id!r}")
        if not re.fullmatch(r"[0-9a-f]{40}", case.get("cve_record_blob_sha1", "")):
            raise ProjectionError(f"invalid CVE List blob identity for {cve_id}")
        if not re.fullmatch(r"[0-9a-f]{64}", case.get("nvd_response_sha256", "")):
            raise ProjectionError(f"invalid historical NVD response digest for {cve_id}")
        count = case.get("nvd_primary_count")
        if type(count) is not int or count not in (0, 1):
            raise ProjectionError(f"unsupported NVD primary count for {cve_id}")
        metrics = case.get("other_cvss_v31")
        if not isinstance(metrics, list):
            raise ProjectionError(f"secondary metric projection is malformed for {cve_id}")
        if count == 1:
            primary_count += 1
            if not isinstance(case.get("nvd_primary_score"), (int, float)) or not isinstance(case.get("nvd_primary_vector"), str):
                raise ProjectionError(f"NVD primary metric is incomplete for {cve_id}")
        else:
            no_primary_count += 1
            if case.get("nvd_primary_score") is not None or case.get("nvd_primary_vector") is not None:
                raise ProjectionError(f"no-primary case contains a primary value for {cve_id}")
        if not count and not metrics:
            raise ProjectionError(f"case has no CVSS v3.1 metric to replay: {cve_id}")
        for metric in metrics:
            if (
                not isinstance(metric, dict)
                or metric.get("type") != "Secondary"
                or not isinstance(metric.get("source"), str)
                or not isinstance(metric.get("vector"), str)
                or not isinstance(metric.get("severity"), str)
                or not isinstance(metric.get("base_score"), (int, float))
                or not 0 <= float(metric["base_score"]) <= 10
            ):
                raise ProjectionError(f"invalid secondary metric projection for {cve_id}")
        if case.get("kev_member") is True:
            kev_count += 1
        elif case.get("kev_member") is False:
            non_kev_count += 1
        else:
            raise ProjectionError(f"invalid KEV membership for {cve_id}")

    expected = (
        primary_count == cohort.get("nvd_primary_cases")
        and no_primary_count == cohort.get("no_nvd_primary_cases")
        and kev_count == cohort.get("cisa_kev_members")
        and non_kev_count == cohort.get("non_kev_controls")
    )
    if not expected:
        raise ProjectionError("snapshot source counts differ from the frozen protocol")
    if protocol.get("claim_limits", {}).get("exact_raw_response_replay") is not False:
        raise ProjectionError("protocol must explicitly disclaim exact raw-response replay")
    if protocol.get("claim_limits", {}).get("blind_holdout") is not False:
        raise ProjectionError("reused source cohort cannot be described as a blind holdout")
    return protocol, snapshot


def _extract_functions(
    source_path: Path,
    names: set[str],
    extra_globals: dict[str, Any] | None = None,
) -> dict[str, Any]:
    tree = ast.parse(source_path.read_text(encoding="utf-8"), filename=str(source_path))
    selected = [
        node for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name in names
    ]
    found = {node.name for node in selected}
    missing = names - found
    if missing:
        raise ProjectionError(f"pinned source is missing functions: {sorted(missing)}")
    module = ast.Module(
        body=[
            ast.ImportFrom(module="__future__", names=[ast.alias(name="annotations")], level=0),
            *selected,
        ],
        type_ignores=[],
    )
    ast.fix_missing_locations(module)
    namespace: dict[str, Any] = {"Any": Any}
    if extra_globals:
        namespace.update(extra_globals)
    exec(compile(module, str(source_path), "exec"), namespace)
    return namespace


def _verify_provider(repository: Path, provider: dict[str, Any]) -> dict[str, Any]:
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=repository,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    if commit != provider["commit"]:
        raise ProjectionError(f"VulnRank commit mismatch: expected {provider['commit']}, got {commit}")

    expected = {
        "README.md": provider["readme_blob_sha1"],
        provider["manifest_path"]: provider["manifest_blob_sha1"],
        **provider["source_files"],
    }
    for relative, wanted in expected.items():
        actual = _git_blob_sha1((repository / relative).read_bytes())
        if actual != wanted:
            raise ProjectionError(f"VulnRank source blob mismatch for {relative}")

    manifest = (repository / provider["manifest_path"]).read_text(encoding="utf-8")
    marker = "intent_mapping:\n  VULNERABILITY_TRIAGE_GENERAL:"
    if marker not in manifest:
        raise ProjectionError("pinned VulnRank manifest mapping is missing")
    tail = manifest.split(marker, 1)[1]
    next_intent = re.search(r"\n  [A-Z][A-Z0-9_]+:\n", tail)
    mapping = tail[: next_intent.start()] if next_intent else tail
    if "cvss_base_score" not in mapping:
        raise ProjectionError("manifest does not declare cvss_base_score")
    if "cvss_is_nvd_primary" in mapping or "cvss_source" in mapping:
        raise ProjectionError("manifest unexpectedly declares a provenance field")

    return {
        "repository": provider["repository"],
        "commit": commit,
        "verified_blob_count": len(expected),
        "scored_field": "cvss_base_score",
        "manifest_declares_cvss_is_nvd_primary": False,
    }


def _metric_entry(
    source: str,
    metric_type: str,
    score: float,
    vector: str,
    severity: str,
) -> dict[str, Any]:
    return {
        "source": source,
        "type": metric_type,
        "cvssData": {
            "version": "3.1",
            "baseScore": float(score),
            "baseSeverity": severity.upper(),
            "vectorString": vector,
        },
    }


def _metric_projection(case: dict[str, Any], nvd_functions: dict[str, Any]) -> list[dict[str, Any]]:
    metrics: list[dict[str, Any]] = []
    if case["nvd_primary_count"] == 1:
        score = float(case["nvd_primary_score"])
        severity = nvd_functions["severity_from_score"](score) or "unknown"
        metrics.append(
            _metric_entry("nvd@nist.gov", "Primary", score, case["nvd_primary_vector"], severity)
        )
    for item in case["other_cvss_v31"]:
        metrics.append(
            _metric_entry(
                item["source"],
                item["type"],
                float(item["base_score"]),
                item["vector"],
                item["severity"],
            )
        )
    if not metrics:
        raise ProjectionError(f"no CVSS v3.1 metrics for {case['cve_id']}")
    return metrics


def _payload(case: dict[str, Any], metrics: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "vulnerabilities": [
            {
                "cve": {
                    "id": case["cve_id"],
                    "published": case["published"],
                    "lastModified": case["last_modified"],
                    "vulnStatus": case["vuln_status"],
                    "metrics": {"cvssMetricV31": metrics},
                }
            }
        ]
    }


def _adapter_answer(
    adapter_functions: dict[str, Any],
    case: dict[str, Any],
    selected: dict[str, Any],
) -> dict[str, Any]:
    source_label = "NVD (primary)" if selected["authoritative"] else "NVD (secondary/CNA)"
    signals = {
        "cvss": {
            "score": selected["score"],
            "version": selected["version"],
            "severity": selected["severity"],
            "vector": selected["vector"],
            "source": source_label,
            "authoritative": selected["authoritative"],
        },
        "kev": {
            "listed": case["kev_member"],
            "date_added": None,
            "due_date": None,
            "known_ransomware_use": False,
        },
        "epss": {"probability": None, "percentile": None},
        "asset_context": {
            "supplied": False,
            "criticality": None,
            "exposure": None,
            "environment": None,
        },
    }
    priority = SimpleNamespace(
        rank=1,
        cve_id=case["cve_id"],
        asset_id=None,
        priority="high",
        risk_score=50.0,
        signals=signals,
        confidence_label="medium",
        evidence_coverage=0.5,
        why_ranked_here="Pinned source-projection replay.",
        recommended_action="Review CVSS source provenance.",
        uncertainty=[],
        evidence=[],
    )
    response = SimpleNamespace(
        priorities=[priority],
        limitations=[],
        generated_at="2026-11-29T00:00:00Z",
        engine_version="pinned-source-projection",
        score_version="pinned-source-projection",
        source_status={},
        errors=[],
    )
    return adapter_functions["to_telegraph_answer"](response)


def _evaluate_case(
    case: dict[str, Any],
    nvd_functions: dict[str, Any],
    adapter_functions: dict[str, Any],
) -> dict[str, Any]:
    metrics = _metric_projection(case, nvd_functions)
    observed: list[dict[str, Any]] = []
    for permutation in itertools.permutations(metrics):
        parsed = nvd_functions["parse_nvd"](_payload(case, list(permutation)), case["cve_id"])
        if parsed is None:
            raise ProjectionError(f"pinned parse_nvd rejected {case['cve_id']}")
        selected = nvd_functions["select_cvss"](parsed)
        if selected is None:
            raise ProjectionError(f"pinned select_cvss returned no metric for {case['cve_id']}")
        answer = _adapter_answer(adapter_functions, case, selected)
        score = answer.get("cvss_base_score")
        primary_flag = answer.get("cvss_is_nvd_primary")
        if not isinstance(score, (int, float)) or not isinstance(primary_flag, bool):
            raise ProjectionError(f"adapter output is missing a typed score/provenance flag for {case['cve_id']}")
        observed.append(
            {
                "score": float(score),
                "primary_flag": primary_flag,
                "selected_source": selected.get("source"),
                "selected_type": selected.get("type"),
                "selected_authoritative": bool(selected.get("authoritative")),
            }
        )

    scores = {round(item["score"], 4) for item in observed}
    flags = {item["primary_flag"] for item in observed}
    authorities = {item["selected_authoritative"] for item in observed}
    sources = {item["selected_source"] for item in observed}
    types = {item["selected_type"] for item in observed}
    if len(scores) != 1 or len(flags) != 1 or len(authorities) != 1:
        raise ProjectionError(f"CVSS numeric selection is order-sensitive for {case['cve_id']}")

    expected_primary = case["nvd_primary_count"] == 1
    if next(iter(authorities)) is not expected_primary or next(iter(flags)) is not expected_primary:
        raise ProjectionError(f"provider primary/provisional flag disagrees with the frozen projection for {case['cve_id']}")
    selected_score = next(iter(scores))
    strict_primary = float(case["nvd_primary_score"]) if expected_primary else None
    if expected_primary and selected_score != strict_primary:
        raise ProjectionError(f"provider did not emit the frozen NVD primary score for {case['cve_id']}")
    if not expected_primary:
        allowed = {round(float(item["base_score"]), 4) for item in case["other_cvss_v31"]}
        if selected_score not in allowed:
            raise ProjectionError(f"provider emitted a score absent from the frozen secondary set for {case['cve_id']}")

    source_ambiguous = len(sources) > 1 or len(types) > 1
    return {
        "cve_id": case["cve_id"],
        "kev_member": case["kev_member"],
        "cve_record_blob_sha1": case["cve_record_blob_sha1"],
        "previously_authenticated_nvd_response_sha256": case["nvd_response_sha256"],
        "nvd_primary_count": case["nvd_primary_count"],
        "strict_nvd_primary_score": strict_primary,
        "cvss_base_score": selected_score,
        "cvss_is_nvd_primary": next(iter(flags)),
        "selected_source": None if source_ambiguous else next(iter(sources)),
        "selected_type": None if source_ambiguous else next(iter(types)),
        "field_conformant": bool(expected_primary and selected_score == strict_primary and next(iter(flags))),
        "provisional_secondary_in_primary_declared_field": bool(not expected_primary and selected_score is not None and not next(iter(flags))),
        "score_invariant_under_metric_permutation": True,
        "source_identity_ambiguous": source_ambiguous,
        "permutation_count": len(observed),
    }


def replay(
    protocol_path: Path,
    snapshot_path: Path,
    provider_repository: Path,
) -> dict[str, Any]:
    protocol, snapshot = load_inputs(protocol_path, snapshot_path)
    provider = protocol["provider"]
    provider_verification = _verify_provider(provider_repository, provider)

    nvd_functions = _extract_functions(
        provider_repository / "app" / "sources" / "nvd.py",
        {"severity_from_score", "parse_nvd", "select_cvss"},
    )
    adapter_functions = _extract_functions(
        provider_repository / "app" / "protocol" / "adapter.py",
        {"_asset_phrase", "_compact", "to_telegraph_answer"},
        extra_globals={
            "_CONF": {"high": 0.9, "medium": 0.65, "low": 0.35},
            "explain": SimpleNamespace(
                summary_text=lambda *args, **kwargs: "Pinned source-projection replay."
            ),
        },
    )

    results = [_evaluate_case(case, nvd_functions, adapter_functions) for case in snapshot["cases"]]
    primary_cases = sum(case["nvd_primary_count"] == 1 for case in snapshot["cases"])
    no_primary_cases = len(snapshot["cases"]) - primary_cases
    field_conformant = sum(item["field_conformant"] for item in results)
    provisional = sum(item["provisional_secondary_in_primary_declared_field"] for item in results)
    source_ambiguous = sum(item["source_identity_ambiguous"] for item in results)
    score_invariant = sum(item["score_invariant_under_metric_permutation"] for item in results)
    if (
        len(results) != 15
        or primary_cases != 5
        or no_primary_cases != 10
        or field_conformant != 5
        or provisional != 10
        or source_ambiguous != 1
        or score_invariant != 15
    ):
        raise ProjectionError("observed aggregate differs from the frozen Phase5DQ decision rule")

    return {
        "schema_version": 1,
        "protocol": protocol["protocol"],
        "status": "PROJECTION_REPLAY_COMPLETE",
        "decision": "PROVISIONAL_SECONDARY_VALUES_IN_PRIMARY_DECLARED_FIELD_ON_10_OF_15_CASES",
        "observed_utc": datetime.now(timezone.utc).isoformat(),
        "snapshot": {
            "path": protocol["snapshot_path"],
            "sha256": protocol["snapshot_sha256"],
            "kind": protocol["snapshot_kind"],
            "source_report_sha256": snapshot["source_artifact"]["report_sha256"],
            "source_artifact_zip_sha256": snapshot["source_artifact"]["artifact_zip_sha256"],
            "source_report_reauthenticated": False,
            "raw_nvd_response_bodies_retained": False,
            "raw_nvd_response_hashes_reauthenticated": False,
            "original_metric_order_preserved": False,
        },
        "provider": provider_verification,
        "summary": {
            "cohort_size": len(results),
            "nvd_primary_cases": primary_cases,
            "no_nvd_primary_cases": no_primary_cases,
            "adapter_non_null_cvss_base_score": len(results),
            "adapter_primary_flag_true": field_conformant,
            "adapter_primary_flag_false": provisional,
            "strict_nvd_primary_field_conformant": field_conformant,
            "provisional_secondary_values_in_primary_declared_field": provisional,
            "score_invariant_under_metric_permutation": score_invariant,
            "source_identity_ambiguous_cases": source_ambiguous,
        },
        "cases": results,
        "interpretation": (
            "This executes the pinned VulnRank parser, selector and Telegraph adapter against the "
            "sanitized CVSS v3.1 metric projection preserved by Phase5DG. It is not an exact raw NVD "
            "response replay: the raw bodies and original metric order were not retained. The numeric "
            "cvss_base_score is invariant under every permutation of the retained metrics for all "
            "15 cases; selected source identity remains ambiguous for one no-primary case with two "
            "equal-score secondary metrics. In 10 cases the adapter emits a secondary/CNA score in "
            "the manifest-declared NVD-primary cvss_base_score field and separately sets "
            "cvss_is_nvd_primary=false. That provenance flag is not declared in the manifest intent "
            "mapping. This is an offline field-contract mismatch, not proof of node-side scoring "
            "behavior, numeric score incorrectness, provider accuracy, or ranking improvement."
        ),
        "claims": {
            "exact_raw_response_replay": False,
            "provider_accuracy": False,
            "false_acceptance_rate": None,
            "false_rejection_rate": None,
            "blind_holdout": False,
            "telegraph_ranking_improvement": False,
            "external_adoption": False,
            "official_acceptance": False,
            "paid_inference": False,
            "provider_http_endpoint_called": False,
            "telegraph_ask_called": False,
            "current_nvd_fetched": False,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, default=DEFAULT_PROTOCOL)
    parser.add_argument("--snapshot", type=Path, default=DEFAULT_SNAPSHOT)
    parser.add_argument("--provider-repo", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = replay(args.protocol, args.snapshot, args.provider_repo)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ProjectionError, OSError, subprocess.CalledProcessError) as exc:
        print(f"phase5dq projection replay: {exc}")
        raise SystemExit(2)
