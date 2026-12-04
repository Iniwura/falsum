"""Authority-aware CVSS verification and bounded Mission 14 triage decisions."""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

DEFAULT_REFERENCE = Path("data/mission14-cve-2023-25915-reference.json")
AUTHORITIES = frozenset({"NVD_PRIMARY", "DIVD_CNA"})


def load_reference(path: str | Path = DEFAULT_REFERENCE) -> dict[str, Any]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("schema") != "falsum.mission14.independent-reference-freeze.v1":
        raise ValueError("unsupported reference freeze")
    if data.get("cve_id") != "CVE-2023-25915":
        raise ValueError("unexpected CVE reference")
    sources = data.get("independent_sources")
    if not isinstance(sources, dict) or set(sources) != {"nvd_primary", "divd_cna"}:
        raise ValueError("reference authorities are incomplete")
    for key, authority in (("nvd_primary", "NVD_PRIMARY"), ("divd_cna", "DIVD_CNA")):
        row = sources[key]
        if row.get("authority") != authority or row.get("version") != "3.1":
            raise ValueError("reference authority identity mismatch")
        score = row.get("base_score")
        if type(score) not in (int, float) or not math.isfinite(float(score)) or not 0 <= score <= 10:
            raise ValueError("reference score is invalid")
        if not isinstance(row.get("vector"), str) or not row["vector"].startswith("CVSS:3.1/"):
            raise ValueError("reference vector is invalid")
    return data


def resolve_authority(description: object) -> str | None:
    """Return an authority only when the live field description names one."""
    if not isinstance(description, str):
        return None
    text = " ".join(description.casefold().split())
    if "nvd primary score" in text:
        return "NVD_PRIMARY"
    if "divd" in text and "cna" in text:
        return "DIVD_CNA"
    return None


def _severity(score: float) -> str:
    if score == 0:
        return "NONE"
    if score < 4:
        return "LOW"
    if score < 7:
        return "MEDIUM"
    if score < 9:
        return "HIGH"
    return "CRITICAL"


def _action(score: float | None, cisa_kev_listed: bool) -> str:
    if cisa_kev_listed:
        return "IMMEDIATE_REVIEW_DUE_TO_KEV"
    if score is None:
        return "HOLD_MANUAL_SCORE_REVIEW"
    return {
        "CRITICAL": "CRITICAL_REMEDIATION_REVIEW",
        "HIGH": "HIGH_URGENCY_REVIEW",
        "MEDIUM": "MEDIUM_PRIORITY_REVIEW",
        "LOW": "LOW_PRIORITY_REVIEW",
        "NONE": "NO_SEVERITY_REVIEW",
    }[_severity(score)]


def evaluate_response(
    response: object,
    *,
    authority: str | None,
    reference: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Evaluate one provider response without treating a score as a clearance."""
    reference = reference or load_reference()
    if authority is not None and authority not in AUTHORITIES:
        raise ValueError("unsupported scoring authority")
    sources = reference["independent_sources"]
    scores = {key: float(sources[key]["base_score"]) for key in ("nvd_primary", "divd_cna")}
    base = {
        "schema": "falsum.mission14.severity-triage.v1",
        "cve_id": reference["cve_id"],
        "authority": authority,
        "provider_response_present": isinstance(response, dict),
        "score": None,
        "severity": None,
        "matched_authorities": [],
        "score_verified": False,
        "triage_action": _action(None, bool(reference.get("cisa_kev_listed"))),
        "security_clearance": False,
        "automatic_remediation_authorized": False,
    }
    if not isinstance(response, dict) or "cvss_base_score" not in response:
        return {**base, "status": "MISSING_SCORE_RESPONSE", "decision": "HOLD_MISSING_SCORE"}
    score = response["cvss_base_score"]
    if type(score) not in (int, float) or not math.isfinite(float(score)) or not 0 <= float(score) <= 10:
        return {**base, "status": "INVALID_SCORE_RESPONSE", "decision": "HOLD_INVALID_SCORE"}
    score = float(score)
    matched = [authority_name for authority_name, expected in scores.items() if score == expected]
    result = {
        **base,
        "score": score,
        "severity": _severity(score),
        "matched_authorities": matched,
        "triage_action": _action(score, bool(reference.get("cisa_kev_listed"))),
    }
    if authority is None:
        return {
            **result,
            "status": "AUTHORITY_UNSPECIFIED_AMBIGUOUS",
            "decision": "HOLD_AUTHORITY_AMBIGUITY",
            "score_verified": None,
        }
    expected = scores["nvd_primary" if authority == "NVD_PRIMARY" else "divd_cna"]
    if score == expected:
        return {
            **result,
            "status": "VERIFIED_AUTHORITY_SCORE",
            "decision": "PRIORITIZE_IMMEDIATE_REVIEW" if reference.get("cisa_kev_listed") else "PRIORITIZE_SEVERITY_REVIEW",
            "score_verified": True,
        }
    return {
        **result,
        "status": "AUTHORITY_SCORE_MISMATCH",
        "decision": "HOLD_SCORE_MISMATCH_MANUAL_REVIEW",
        "score_verified": False,
    }


if __name__ == "__main__":
    raise SystemExit("Use evaluate_response() from the bounded Mission 14 consumer.")
