from __future__ import annotations

import json
from urllib.parse import parse_qs, urlsplit
import unittest

from falsum.phase5dg_contributor_row_readback import (
    INTENT_ID,
    MINE_ENDPOINT,
    PAGE_SIZE,
    ContributorRowsError,
    _validate_page,
    readback,
)

ADDRESS = "0x" + "a" * 40  # synthetic test identity only


def make_rows(count: int, *, status: str = "eligible", provenance: str = "attested"):
    return [
        {
            "intent_id": INTENT_ID,
            "row_hash": f"{index + 1:064x}",
            "case_id": f"private-case-{index}",
            "status": status,
            "provenance_class": provenance,
            "quality_rules_version": "evalpool-quality-v1",
            "prompt": "PRIVATE PROMPT MUST NOT ESCAPE",
            "chosen": "PRIVATE ANSWER MUST NOT ESCAPE",
            "rejected": "PRIVATE ANSWER MUST NOT ESCAPE",
        }
        for index in range(count)
    ]


def fake_fetch_for(rows, *, address: str = ADDRESS, mutate_count_on_second_page=False):
    def fetch(url: str, timeout: float = 20.0):
        parsed = urlsplit(url)
        if parsed.scheme != "https" or parsed.netloc != "devnode.telegraphprotocol.com":
            raise AssertionError("unexpected host")
        if parsed.path != MINE_ENDPOINT.removeprefix("https://devnode.telegraphprotocol.com"):
            raise AssertionError("unexpected endpoint")
        query = parse_qs(parsed.query)
        if query.get("submitter") != [address]:
            raise AssertionError("unexpected submitter")
        if query.get("intent_id") != [INTENT_ID]:
            raise AssertionError("unexpected Intent")
        limit = int(query["limit"][0])
        offset = int(query["offset"][0])
        count = len(rows)
        if mutate_count_on_second_page and offset > 0:
            count += 1
        return {
            "submitter": address,
            "count": count,
            "rows": rows[offset:offset + limit],
        }
    return fetch


class ContributorRowReadbackTests(unittest.TestCase):
    def test_reconfirms_twenty_eligible_attested_rows_without_leaking_identifiers(self):
        rows = make_rows(20)
        report = readback(
            fake_fetch_for(rows),
            submitter_address=ADDRESS,
            observed_utc="2026-11-29T00:00:00+00:00",
        )
        self.assertEqual(report["status"], "PRIOR_20_ELIGIBLE_COUNT_RECONFIRMED")
        contributor = report["contributor"]
        self.assertEqual(contributor["current_total_rows"], 20)
        self.assertEqual(contributor["current_eligible_rows"], 20)
        self.assertEqual(contributor["provenance_class_counts"]["attested"], 20)
        self.assertEqual(contributor["eligible_provenance_class_counts"]["attested"], 20)
        self.assertEqual(contributor["unique_row_hash_count"], 20)
        self.assertEqual(contributor["unique_case_id_count"], 20)
        self.assertNotIn("row_identity_set_sha256", contributor)
        self.assertNotIn("case_identity_set_sha256", contributor)
        serialized = json.dumps(report)
        self.assertNotIn(ADDRESS, serialized)
        self.assertNotIn("private-case-", serialized)
        self.assertNotIn("PRIVATE PROMPT", serialized)
        self.assertNotIn("PRIVATE ANSWER", serialized)
        self.assertNotIn('"row_hash":', serialized)
        self.assertNotIn('"case_id":', serialized)
        self.assertNotIn("0000000000000000000000000000000000000000000000000000000000000001", serialized)
        self.assertFalse(report["interpretation"]["active_snapshot_membership_verified"])
        self.assertFalse(report["interpretation"]["ranking_use_verified"])
        self.assertFalse(report["safety"]["wallet_or_signature_action"])

    def test_mixed_states_and_provenance_are_counted_without_promoting_them(self):
        rows = make_rows(1, status="eligible", provenance="unverified")
        rows += make_rows(1, status="admitted", provenance="attested")
        rows += make_rows(1, status="quarantine")
        rows[-1].pop("provenance_class")
        rows += make_rows(1, status="rejected", provenance="vendor-unknown")
        for index, row in enumerate(rows):
            row["row_hash"] = f"{index + 101:064x}"
            row["case_id"] = f"mixed-case-{index}"
        report = readback(fake_fetch_for(rows), submitter_address=ADDRESS)
        contributor = report["contributor"]
        self.assertEqual(report["status"], "ELIGIBLE_COUNT_BELOW_PRIOR_20")
        self.assertEqual(contributor["current_eligible_rows"], 1)
        self.assertEqual(contributor["state_counts"]["admitted"], 1)
        self.assertEqual(contributor["state_counts"]["quarantine"], 1)
        self.assertEqual(contributor["provenance_class_counts"]["unverified"], 1)
        self.assertEqual(contributor["provenance_class_counts"]["missing"], 1)
        self.assertEqual(contributor["provenance_class_counts"]["other"], 1)
        self.assertEqual(contributor["eligible_provenance_class_counts"]["unverified"], 1)

    def test_pagination_reconciles_all_rows_and_detects_duplicate_case_ids(self):
        rows = make_rows(PAGE_SIZE + 3)
        for index, row in enumerate(rows):
            row["case_id"] = "same-case" if index < 2 else f"case-{index}"
        report = readback(fake_fetch_for(rows), submitter_address=ADDRESS)
        contributor = report["contributor"]
        self.assertEqual(contributor["current_total_rows"], PAGE_SIZE + 3)
        self.assertEqual(contributor["pages_read"], 2)
        self.assertEqual(contributor["unique_row_hash_count"], PAGE_SIZE + 3)
        self.assertEqual(contributor["unique_case_id_count"], PAGE_SIZE + 2)
        self.assertEqual(contributor["duplicate_case_id_count"], 1)

    def test_row_count_change_during_pagination_fails_closed(self):
        rows = make_rows(PAGE_SIZE + 1)
        with self.assertRaises(ContributorRowsError):
            readback(
                fake_fetch_for(rows, mutate_count_on_second_page=True),
                submitter_address=ADDRESS,
            )

    def test_duplicate_row_hash_fails_closed(self):
        rows = make_rows(2)
        rows[1]["row_hash"] = rows[0]["row_hash"]
        with self.assertRaises(ContributorRowsError):
            readback(fake_fetch_for(rows), submitter_address=ADDRESS)

    def test_unknown_state_wrong_intent_or_wrong_submitter_fails_closed(self):
        row = make_rows(1)[0]
        row["status"] = "pending"
        with self.assertRaises(ContributorRowsError):
            _validate_page(
                {"submitter": ADDRESS, "count": 1, "rows": [row]},
                ADDRESS,
                None,
            )
        row = make_rows(1)[0]
        row["intent_id"] = "VULNERABILITY_TRIAGE_GENERAL"
        with self.assertRaises(ContributorRowsError):
            _validate_page(
                {"submitter": ADDRESS, "count": 1, "rows": [row]},
                ADDRESS,
                None,
            )
        row = make_rows(1)[0]
        with self.assertRaises(ContributorRowsError):
            _validate_page(
                {"submitter": "0x" + "b" * 40, "count": 1, "rows": [row]},
                ADDRESS,
                None,
            )

    def test_invalid_row_hash_and_missing_case_identity_fail_closed(self):
        row = make_rows(1)[0]
        row["row_hash"] = "not-a-hash"
        with self.assertRaises(ContributorRowsError):
            _validate_page(
                {"submitter": ADDRESS, "count": 1, "rows": [row]},
                ADDRESS,
                None,
            )
        row = make_rows(1)[0]
        row["case_id"] = ""
        with self.assertRaises(ContributorRowsError):
            _validate_page(
                {"submitter": ADDRESS, "count": 1, "rows": [row]},
                ADDRESS,
                None,
            )

    def test_empty_roster_is_a_real_zero_not_a_missing_page(self):
        report = readback(fake_fetch_for([]), submitter_address=ADDRESS)
        self.assertEqual(report["contributor"]["current_total_rows"], 0)
        self.assertEqual(report["contributor"]["current_eligible_rows"], 0)
        self.assertEqual(report["status"], "ELIGIBLE_COUNT_BELOW_PRIOR_20")

    def test_only_fixed_public_mine_endpoint_is_accepted_by_fetcher(self):
        from falsum.phase5dg_contributor_row_readback import fetch_json
        with self.assertRaises(ContributorRowsError):
            fetch_json("https://example.com/steal?submitter=" + ADDRESS)


if __name__ == "__main__":
    unittest.main()
