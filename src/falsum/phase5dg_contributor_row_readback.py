"""Read-only per-contributor Anjoman row-state/provenance summary.

The submitter is the already operator-reported public Privy address from
Phase 4N. The endpoint is GET-only. Raw addresses, row hashes, case IDs,
prompts and answers are processed in memory and never emitted or persisted.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .phase4n_privy_account_readback import PRIVY_ADDRESS

INTENT_ID = "SECURITY_REVIEW_GENERAL"
NODE_BASE = "https://devnode.telegraphprotocol.com"
MINE_PATH = "/api/evalpool/submissions/mine"
MINE_ENDPOINT = NODE_BASE + MINE_PATH
SOURCE_DOC = "https://anjoman.ai/docs/scoring/contribute-evaluation-data"
PAGE_SIZE = 500
MAX_ROWS = 5000
MAX_RESPONSE_BYTES = 2_000_000
TIMEOUT_SECONDS = 20
EXPECTED_HISTORICAL_ELIGIBLE_ROWS = 20
ALLOWED_STATES = {
    "eligible", "admitted", "quarantine", "rejected", "superseded", "revoked"
}
ROW_HASH_RE = re.compile(r"^(?:0x)?[0-9a-fA-F]{64}$")
ADDRESS_RE = re.compile(r"^0x[0-9a-fA-F]{40}$")


class ContributorRowsError(ValueError):
    """Raised when the public contributor readback cannot be trusted."""


class _NoRedirect(HTTPRedirectHandler):
    """Do not forward a contributor identifier to a redirect target."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _unique_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ContributorRowsError("duplicate JSON object key")
        result[key] = value
    return result


def fetch_json(url: str, timeout: float = TIMEOUT_SECONDS) -> dict:
    """GET the fixed public Anjoman endpoint without credentials or redirects."""
    parsed = urlsplit(url)
    if (
        parsed.scheme != "https"
        or parsed.netloc != "devnode.telegraphprotocol.com"
        or parsed.path != MINE_PATH
        or parsed.username is not None
        or parsed.password is not None
        or parsed.fragment
    ):
        raise ContributorRowsError("refusing URL outside the fixed public mine endpoint")
    query = parse_qs(parsed.query, strict_parsing=True)
    if set(query) != {"submitter", "intent_id", "limit", "offset"}:
        raise ContributorRowsError("mine endpoint query fields are incomplete or unexpected")
    if (
        len(query["submitter"]) != 1
        or not ADDRESS_RE.fullmatch(query["submitter"][0])
        or query["intent_id"] != [INTENT_ID]
        or query["limit"] != [str(PAGE_SIZE)]
        or len(query["offset"]) != 1
        or not query["offset"][0].isdigit()
    ):
        raise ContributorRowsError("mine endpoint query values are invalid")
    offset = int(query["offset"][0])
    if offset > MAX_ROWS or offset % PAGE_SIZE:
        raise ContributorRowsError("mine endpoint offset is outside the frozen page plan")
    request = Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "FALSUM-phase5dg-contributor-row-readback/1.0",
        },
        method="GET",
    )
    try:
        opener = build_opener(_NoRedirect)
        with opener.open(request, timeout=timeout) as response:
            if response.status != 200 or response.geturl() != url:
                raise ContributorRowsError("non-200 response or unexpected redirect")
            raw = response.read(MAX_RESPONSE_BYTES + 1)
    except HTTPError as exc:
        raise ContributorRowsError(f"public node returned HTTP {exc.code}") from None
    except (URLError, TimeoutError, OSError) as exc:
        raise ContributorRowsError(f"public node GET failed: {type(exc).__name__}") from None
    if not raw or len(raw) > MAX_RESPONSE_BYTES:
        raise ContributorRowsError("empty or oversized public node response")
    try:
        payload = json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=_unique_pairs)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ContributorRowsError("public node response is not strict UTF-8 JSON") from exc
    if not isinstance(payload, dict):
        raise ContributorRowsError("public node response is not a JSON object")
    return payload


def _normalize_provenance(value: object) -> str:
    if not isinstance(value, str) or not value.strip():
        return "missing"
    normalized = value.strip().casefold()
    if normalized in {"attested", "unverified"}:
        return normalized
    return "other"


def _validate_page(
    payload: object,
    submitter_address: str,
    previous_total: int | None,
) -> tuple[int, list[dict]]:
    if not isinstance(payload, dict):
        raise ContributorRowsError("page is not a JSON object")
    submitter = payload.get("submitter")
    if not isinstance(submitter, str) or submitter.casefold() != submitter_address.casefold():
        raise ContributorRowsError("page submitter does not match requested contributor")
    total = payload.get("count")
    if type(total) is not int or total < 0 or total > MAX_ROWS:
        raise ContributorRowsError("declared row count is outside the supported range")
    if previous_total is not None and total != previous_total:
        raise ContributorRowsError("row count changed during paginated readback")
    rows = payload.get("rows")
    if not isinstance(rows, list) or len(rows) > PAGE_SIZE:
        raise ContributorRowsError("rows page is malformed or exceeds the page limit")
    for row in rows:
        if not isinstance(row, dict) or row.get("intent_id") != INTENT_ID:
            raise ContributorRowsError("row is malformed or belongs to another Intent")
        if row.get("status") not in ALLOWED_STATES:
            raise ContributorRowsError("row contains an unknown state")
        row_hash = row.get("row_hash")
        if not isinstance(row_hash, str) or not ROW_HASH_RE.fullmatch(row_hash):
            raise ContributorRowsError("row has a missing or invalid identity hash")
        case_id = row.get("case_id")
        if not isinstance(case_id, str) or not case_id.strip() or len(case_id) > 256:
            raise ContributorRowsError("row has a missing or invalid case identity")
    return total, rows


def _page_url(submitter_address: str, offset: int) -> str:
    query = urlencode({
        "submitter": submitter_address,
        "intent_id": INTENT_ID,
        "limit": PAGE_SIZE,
        "offset": offset,
    })
    return MINE_ENDPOINT + "?" + query


def readback(
    fetcher=None,
    *,
    submitter_address: str = PRIVY_ADDRESS,
    observed_utc: str | None = None,
) -> dict:
    """Read all contributor row metadata, retaining only aggregate counts/digests."""
    if not isinstance(submitter_address, str) or not ADDRESS_RE.fullmatch(submitter_address):
        raise ContributorRowsError("submitter address is not a valid public Ethereum address")
    fetch = fetcher or fetch_json

    state_counts: Counter[str] = Counter()
    provenance_counts: Counter[str] = Counter()
    eligible_provenance_counts: Counter[str] = Counter()
    seen_row_hashes: set[str] = set()
    row_hashes: list[str] = []
    case_ids: list[str] = []
    declared_total: int | None = None
    pages = 0

    for offset in range(0, MAX_ROWS + 1, PAGE_SIZE):
        payload = fetch(_page_url(submitter_address, offset), TIMEOUT_SECONDS)
        total, rows = _validate_page(payload, submitter_address, declared_total)
        declared_total = total
        expected_page_size = min(PAGE_SIZE, max(0, total - offset))
        if len(rows) != expected_page_size:
            raise ContributorRowsError("page length does not match declared total and offset")
        pages += 1

        for row in rows:
            normalized_hash = row["row_hash"].lower().removeprefix("0x")
            if normalized_hash in seen_row_hashes:
                raise ContributorRowsError("duplicate row hash across the contributor roster")
            seen_row_hashes.add(normalized_hash)
            row_hashes.append(normalized_hash)
            case_ids.append(row["case_id"])
            state = row["status"]
            provenance = _normalize_provenance(row.get("provenance_class"))
            state_counts[state] += 1
            provenance_counts[provenance] += 1
            if state == "eligible":
                eligible_provenance_counts[provenance] += 1

        if len(seen_row_hashes) == total:
            break

    if declared_total is None or len(seen_row_hashes) != declared_total:
        raise ContributorRowsError("incomplete paginated contributor readback")

    eligible = state_counts["eligible"]
    if eligible == EXPECTED_HISTORICAL_ELIGIBLE_ROWS:
        status = "PRIOR_20_ELIGIBLE_COUNT_RECONFIRMED"
    elif eligible > EXPECTED_HISTORICAL_ELIGIBLE_ROWS:
        status = "ELIGIBLE_COUNT_ABOVE_PRIOR_20"
    else:
        status = "ELIGIBLE_COUNT_BELOW_PRIOR_20"

    sorted_hashes = "\n".join(sorted(row_hashes)).encode("ascii")
    sorted_case_ids = "\n".join(sorted(case_ids)).encode("utf-8")
    return {
        "schema_version": 1,
        "status": status,
        "intent_id": INTENT_ID,
        "observed_utc": observed_utc or datetime.now(timezone.utc).isoformat(),
        "source": {
            "endpoint": MINE_ENDPOINT,
            "method": "GET",
            "documentation": SOURCE_DOC,
            "scope": "per-contributor row identities, states and provenance classes only",
            "raw_address_persisted": False,
            "raw_row_hashes_persisted": False,
            "raw_case_ids_persisted": False,
            "row_content_requested": False,
            "network_write_performed": False,
        },
        "contributor": {
            "current_total_rows": declared_total,
            "current_eligible_rows": eligible,
            "historical_eligible_count_reference": EXPECTED_HISTORICAL_ELIGIBLE_ROWS,
            "state_counts": {state: state_counts[state] for state in sorted(ALLOWED_STATES)},
            "provenance_class_counts": {
                key: provenance_counts[key]
                for key in ("attested", "unverified", "missing", "other")
            },
            "eligible_provenance_class_counts": {
                key: eligible_provenance_counts[key]
                for key in ("attested", "unverified", "missing", "other")
            },
            "unique_row_hash_count": len(seen_row_hashes),
            "unique_case_id_count": len(set(case_ids)),
            "duplicate_case_id_count": len(case_ids) - len(set(case_ids)),
            "row_identity_set_sha256": hashlib.sha256(sorted_hashes).hexdigest(),
            "case_identity_set_sha256": hashlib.sha256(sorted_case_ids).hexdigest(),
            "pages_read": pages,
        },
        "interpretation": {
            "eligible_means_in_a_frozen_snapshot": True,
            "active_snapshot_membership_verified": False,
            "ranking_use_verified": False,
            "maintainer_acceptance_verified": False,
            "evaluator_registration_verified": False,
            "cryptographic_wallet_ownership_verified": False,
            "independent_expert_semantic_validation": False,
            "candidate_preview_rows_attributed": False,
            "note": (
                "The public mine endpoint exposes row identity, state and provenance class, "
                "not row content or a per-row active-snapshot identifier. Eligible rows are "
                "in a frozen snapshot, but this readback cannot map them to the current active "
                "snapshot or prove ranking use. Aggregate pool state is a separate endpoint."
            ),
        },
        "safety": {
            "wallet_or_signature_action": False,
            "paid_request_made": False,
            "row_content_persisted_or_logged": False,
            "raw_row_identity_persisted_or_logged": False,
            "submitter_address_persisted_or_logged": False,
            "external_repository_write": False,
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.out.is_symlink() or args.out.exists():
        parser.error("output exists; refusing to overwrite previous evidence")
    try:
        report = readback()
    except (ContributorRowsError, OSError, ValueError, TypeError, UnicodeError) as exc:
        report = {
            "schema_version": 1,
            "status": "LIVE_CONTRIBUTOR_ROW_READBACK_UNAVAILABLE_UNKNOWN",
            "intent_id": INTENT_ID,
            "observed_utc": datetime.now(timezone.utc).isoformat(),
            "error_type": type(exc).__name__,
            "error": str(exc)[:240],
            "source": {"endpoint": MINE_ENDPOINT, "method": "GET", "network_write_performed": False},
            "interpretation": {
                "active_snapshot_membership_verified": False,
                "ranking_use_verified": False,
            },
            "safety": {
                "wallet_or_signature_action": False,
                "paid_request_made": False,
                "row_content_persisted_or_logged": False,
                "raw_row_identity_persisted_or_logged": False,
                "submitter_address_persisted_or_logged": False,
            },
        }
        exit_code = 1
    else:
        exit_code = 0
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(report, handle, indent=2, sort_keys=True, allow_nan=False)
        handle.write("\n")
    summary = {
        "status": report["status"],
        "intent_id": report["intent_id"],
        "current_total_rows": report.get("contributor", {}).get("current_total_rows"),
        "current_eligible_rows": report.get("contributor", {}).get("current_eligible_rows"),
        "provenance_class_counts": report.get("contributor", {}).get("provenance_class_counts"),
        "eligible_provenance_class_counts": report.get("contributor", {}).get("eligible_provenance_class_counts"),
        "active_snapshot_membership_verified": False,
        "ranking_use_verified": False,
        "row_content_persisted_or_logged": False,
        "report_file_written": str(args.out),
    }
    print(json.dumps(summary, indent=2, sort_keys=True))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
