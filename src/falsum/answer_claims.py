"""Conservative extraction and source-checking of explicit package-version claims.

This module verifies only version claims that are explicitly stated in prose.
It does not determine exploitability, reachability, or overall answer quality.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import re
from typing import Any

from .osv import version_status


VERSION_TOKEN = re.compile(
    r"(?<![A-Za-z0-9])v?(\d+(?:\.\d+){1,3}(?:[-+][0-9A-Za-z.-]+)?)(?![A-Za-z0-9]|\.[A-Za-z0-9])"
)
ADVISORY_ID_TOKEN = re.compile(
    r"\b(?:CVE-[a-z0-9-]+|GHSA-[a-z0-9-]+)(?![a-z0-9-])",
    re.I,
)
AFFECTED_WORD = re.compile(
    r"\b(?:affected|vulnerable|in\s+range|within|inside|applies|affects|affecting)\b",
    re.I,
)
UNAFFECTED_WORD = re.compile(
    r"\b(?:unaffected|fixed|patched|safe|resolved|resolves|upgrade(?:d)?\s+to)\b",
    re.I,
)
NEGATION_WORD = re.compile(
    r"\b(?:not|never|no\s+longer|isn['’]t|aren['’]t|wasn['’]t|weren['’]t|"
    r"doesn['’]t|don['’]t|didn['’]t|can['’]t|cannot|won['’]t|shouldn['’]t|"
    r"wouldn['’]t|couldn['’]t)\b",
    re.I,
)
RANGE_WORD = re.compile(
    r"(?:<=|>=|<|>)|\b(?:before|after|below|above|earlier|later|prior|through|between|since|until|outside|range)\b",
    re.I,
)
RECOMMENDED_VERSION_CONTEXT = re.compile(
    r"\b(?:recommended|suggested)\s+(?:upgrade|version|release)\b",
    re.I,
)
SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+|[;\n]+")
CLAUSE_SPLIT = re.compile(
    r"\s*,\s*(?:(?:and|but|while|whereas|however)\s+)?"
    r"|\s+(?:and|but|while|whereas|however)\s+",
    re.I,
)


@dataclass(frozen=True)
class VersionClaim:
    version: str
    status: str


def _has_version(text: str) -> bool:
    return VERSION_TOKEN.search(text) is not None


def _has_status(text: str) -> bool:
    return bool(AFFECTED_WORD.search(text) or UNAFFECTED_WORD.search(text))


def _split_independent_clauses(text: str) -> list[str]:
    """Split coordination only when both sides independently name and classify a version.

    This keeps shared predicates such as "1.7.2 and 1.7.3 are affected"
    together, while separating independent status clauses and explicit
    recommended-version phrases from adjacent affected-version claims.
    """
    for match in CLAUSE_SPLIT.finditer(text):
        left, right = text[:match.start()].strip(), text[match.end():].strip()
        left_status, right_status = _has_status(left), _has_status(right)
        separate_recommendation = (
            (left_status and RECOMMENDED_VERSION_CONTEXT.search(right))
            or (right_status and RECOMMENDED_VERSION_CONTEXT.search(left))
        )
        if (
            left and right
            and _has_version(left) and _has_version(right)
            and ((left_status and right_status) or separate_recommendation)
        ):
            return (
                _split_independent_clauses(left)
                + _split_independent_clauses(right)
            )
    return [text]


def extract_version_claims(text: str) -> list[VersionClaim]:
    """Extract explicit affected/unaffected version mentions conservatively.

    A claim is marked ambiguous when its clause mixes statuses, contains
    negation or describes a range rather than one exact version. Unclassified
    version mentions are ignored. Conflicting duplicate claims become
    ambiguous instead of allowing one clause to overwrite another.
    """
    if not isinstance(text, str):
        raise TypeError("answer text must be a string")

    claims: dict[str, str] = {}
    for sentence in SENTENCE_SPLIT.split(text):
        for clause in _split_independent_clauses(sentence.strip()):
            versions = [match.group(1).lstrip("v") for match in VERSION_TOKEN.finditer(clause)]
            if not versions:
                continue
            affected = bool(AFFECTED_WORD.search(clause))
            unaffected = bool(UNAFFECTED_WORD.search(clause))
            if not affected and not unaffected:
                continue
            ambiguous = (
                (affected and unaffected)
                or bool(NEGATION_WORD.search(clause))
                or bool(RANGE_WORD.search(clause))
            )
            status = (
                "ambiguous" if ambiguous
                else "affected" if affected
                else "unaffected"
            )
            for version in versions:
                previous = claims.get(version)
                if previous is not None and previous != status:
                    claims[version] = "ambiguous"
                else:
                    claims[version] = status

    return [
        VersionClaim(version=version, status=status)
        for version, status in sorted(claims.items())
    ]


def verify_version_claims(
    text: str,
    record: dict[str, Any],
    ecosystem: str,
    package: str,
) -> dict[str, Any]:
    """Check every extracted exact-version claim against one pinned OSV record.

    "consistent" means only that the explicit claims match this advisory's
    package/version ranges. It is not a security clearance or an answer-level
    correctness judgment.
    """
    if not isinstance(text, str):
        raise TypeError("answer text must be a string")
    cited_ids = sorted({
        match.group(0).upper()
        for match in ADVISORY_ID_TOKEN.finditer(text)
    })
    aliases = record.get("aliases", []) if isinstance(record, dict) else []
    if not isinstance(aliases, list):
        aliases = []
    allowed_ids = {
        str(value).upper()
        for value in [record.get("id", "") if isinstance(record, dict) else "", *aliases]
        if isinstance(value, str) and value
    }
    unresolved_ids = [
        identifier for identifier in cited_ids
        if identifier not in allowed_ids
    ]
    claims = extract_version_claims(text)
    if unresolved_ids:
        return {
            "status": "unknown",
            "reason": "unresolved_or_unmatched_advisory_id",
            "cited_advisory_ids": cited_ids,
            "unresolved_advisory_ids": unresolved_ids,
            "claims": [
                {
                    **asdict(claim),
                    "source_status": "not_checked",
                    "result": "unknown",
                }
                for claim in claims
            ],
        }
    if not claims:
        return {
            "status": "unknown",
            "reason": "no_explicit_version_claims",
            "cited_advisory_ids": cited_ids,
            "unresolved_advisory_ids": [],
            "claims": [],
        }

    results = []
    has_unknown = False
    has_conflict = False
    for claim in claims:
        if claim.status == "ambiguous":
            has_unknown = True
            results.append({
                **asdict(claim),
                "source_status": "not_checked",
                "result": "unknown",
            })
            continue
        source_status = version_status(
            record, ecosystem, package, claim.version
        )
        if source_status == "unknown":
            has_unknown = True
            result = "unknown"
        elif source_status != claim.status:
            has_conflict = True
            result = "contradicted"
        else:
            result = "consistent"
        results.append({
            **asdict(claim),
            "source_status": source_status,
            "result": result,
        })

    status = (
        "contradicted" if has_conflict
        else "unknown" if has_unknown
        else "consistent"
    )
    reason = {
        "consistent": "all_explicit_version_claims_match_pinned_source",
        "contradicted": "at_least_one_explicit_version_claim_conflicts_with_pinned_source",
        "unknown": "one_or_more_claims_are_ambiguous_or_unsupported",
    }[status]
    return {
        "status": status,
        "reason": reason,
        "cited_advisory_ids": cited_ids,
        "unresolved_advisory_ids": [],
        "claims": results,
    }
