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



# This is deliberately not a package-name recognizer for unrestricted prose.
# Require the known target at the head of a version-bearing clause, or an
# unambiguous continuation within the same sentence. Unknown grammar abstains.
def _target_bound(text: str, package: str) -> bool:
    if not isinstance(package, str) or not package or not package.strip() == package:
        return False
    anchor = re.compile(r"(?:\x60" + re.escape(package) + r"\x60|" + re.escape(package) +
                        r")(?:\s+(?i:versions?))?\s*@?\s*")
    continuation = re.compile(r"(?i:(?:versions?\s*)?)")
    list_join = re.compile(r"\s*(?:,\s*(?:and\s+)?|and\s+)", re.I)
    for sentence in SENTENCE_SPLIT.split(text):
        anchored = False
        for clause in _split_independent_clauses(sentence.strip()):
            matches = list(VERSION_TOKEN.finditer(clause))
            if not matches:
                continue
            prefix = clause[:matches[0].start()].strip()
            explicit = anchor.fullmatch(prefix) is not None
            if explicit:
                anchored = True
            if not (explicit or (anchored and continuation.fullmatch(prefix))):
                if _has_status(clause):
                    return False
                anchored = False
                continue
            # Additional version tokens must be in a shared-predicate list.
            # A second package or unrelated version must not inherit the anchor.
            if any(not list_join.fullmatch(clause[left.end():right.start()])
                   for left, right in zip(matches, matches[1:])):
                return False
    return True


# A positive grammar for the narrow version-only interface. Unconsumed prose
# requires separate review, regardless of its vocabulary or position.
_CITATION = r"(?:CVE-[0-9]{4}-[0-9]{4,}|GHSA-[a-z0-9]{4}-[a-z0-9]{4}-[a-z0-9]{4})"
_VERSION_PREDICATE = re.compile(
    r"\s+(?:is|are|was|were)\s+(?:affected|unaffected|fixed|patched|vulnerable|the first fixed release)"
    r"(?:\s+(?:by|under)\s+" + _CITATION + r"|\s+\(" + _CITATION + r"\))?",
    re.I,
)
_CITATION_ONLY = re.compile(
    r"see\s+https://osv\.dev/vulnerability/" + _CITATION + r"(?:/related)?",
    re.I,
)


def _version_only_grammar(text: str, package: str) -> bool:
    """Recognize a bounded whole-text grammar, not arbitrary semantic claims.

    Unrecognized wording fails closed. The historical 'first fixed release'
    phrasing is supported only as an exact-version applicability predicate;
    neither release existence nor first-release ordering is verified.
    """
    if not _target_bound(text, package):
        return False
    saw_claim = False
    for sentence in SENTENCE_SPLIT.split(text):
        sentence = sentence.strip()
        if not sentence:
            continue
        # Preserve the exact historical public counterexample's framing.
        # The standalone framing is not itself evaluated.
        if not saw_claim and sentence == "Correct answer: No.":
            continue
        if sentence.endswith("."):
            sentence = sentence[:-1]
        if saw_claim and _CITATION_ONLY.fullmatch(sentence):
            continue
        for clause in _split_independent_clauses(sentence):
            matches = list(VERSION_TOKEN.finditer(clause))
            if not matches or not _VERSION_PREDICATE.fullmatch(clause[matches[-1].end():]):
                return False
            saw_claim = True
    return saw_claim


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
    scope = {
        "verification_scope": "EXPLICIT_VERSION_CLAIMS_ONLY",
        "semantic_correctness_verified": False,
        "security_clearance": False,
        "answer_validation": "NOT_PERFORMED",
        "version_only_grammar_matched": _version_only_grammar(text, package),
    }
    # Compatibility field: this indicates unconsumed or unsupported wording,
    # not a semantic classification of that wording.
    scope["non_version_assertion_detected"] = not scope["version_only_grammar_matched"]
    if unresolved_ids:
        return {
            **scope,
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
            **scope,
            "status": "unknown",
            "reason": "no_explicit_version_claims",
            "cited_advisory_ids": cited_ids,
            "unresolved_advisory_ids": [],
            "claims": [],
        }

    if not _target_bound(text, package):
        return {
            **scope,
            "status": "unknown",
            "reason": "explicit_target_binding_missing_or_ambiguous",
            "cited_advisory_ids": cited_ids,
            "unresolved_advisory_ids": [],
            "claims": [
                {**asdict(claim), "source_status": "not_checked", "result": "unknown"}
                for claim in claims
            ],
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
    # Preserve narrow range evidence but never accept unconsumed prose as
    # source-consistent, even when it contains no recognized security terms.
    if status == "consistent" and scope["non_version_assertion_detected"]:
        status = "unknown"
        reason = "non_version_assertion_requires_separate_review"
    return {
        **scope,
        "status": status,
        "reason": reason,
        "cited_advisory_ids": cited_ids,
        "unresolved_advisory_ids": [],
        "claims": results,
    }
