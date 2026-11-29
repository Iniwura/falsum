"""Protocol and source-projection integrity tests for Phase5DQ."""
from __future__ import annotations

import unittest
from pathlib import Path

from falsum.phase5dq_vulnrank_projection import DEFAULT_PROTOCOL, DEFAULT_SNAPSHOT, load_inputs


class Phase5DQProjectionTests(unittest.TestCase):
    def test_frozen_snapshot_hash_and_cohort(self) -> None:
        protocol, snapshot = load_inputs(DEFAULT_PROTOCOL, DEFAULT_SNAPSHOT)
        self.assertEqual(protocol["status"], "FROZEN_BEFORE_IMPLEMENTATION")
        self.assertEqual(len(snapshot["cases"]), 15)
        self.assertEqual(protocol["snapshot_sha256"], "dcd33f275b9ea748c2922bb1597db11bf22ab846556c2d12efc40cc6a92f1d61")

    def test_primary_and_secondary_source_counts(self) -> None:
        _, snapshot = load_inputs(DEFAULT_PROTOCOL, DEFAULT_SNAPSHOT)
        primary = [case for case in snapshot["cases"] if case["nvd_primary_count"] == 1]
        secondary_only = [case for case in snapshot["cases"] if case["nvd_primary_count"] == 0]
        self.assertEqual(len(primary), 5)
        self.assertEqual(len(secondary_only), 10)
        self.assertTrue(all(case["other_cvss_v31"] for case in secondary_only))

    def test_lost_order_does_not_change_numeric_projection(self) -> None:
        _, snapshot = load_inputs(DEFAULT_PROTOCOL, DEFAULT_SNAPSHOT)
        for case in snapshot["cases"]:
            if case["nvd_primary_count"] == 1:
                continue
            scores = {round(float(metric["base_score"]), 4) for metric in case["other_cvss_v31"]}
            self.assertEqual(len(scores), 1, case["cve_id"])

    def test_exact_replay_and_accuracy_claims_are_explicitly_false(self) -> None:
        protocol, snapshot = load_inputs(DEFAULT_PROTOCOL, DEFAULT_SNAPSHOT)
        limits = protocol["claim_limits"]
        self.assertIs(limits["exact_raw_response_replay"], False)
        self.assertIs(limits["blind_holdout"], False)
        self.assertIs(limits["provider_accuracy"], False)
        self.assertIs(limits["telegraph_ranking_improvement"], False)
        self.assertIs(snapshot["sources"]["nvd"]["raw_response_bodies_persisted"], False)

    def test_projection_contains_no_raw_descriptions_or_response_bodies(self) -> None:
        _, snapshot = load_inputs(DEFAULT_PROTOCOL, DEFAULT_SNAPSHOT)
        self.assertNotIn("description", snapshot)
        self.assertNotIn("raw_response_body", snapshot)
        self.assertNotIn("raw_response_bodies", snapshot)
        for case in snapshot["cases"]:
            self.assertNotIn("description", case)
            self.assertNotIn("raw_response_body", case)


if __name__ == "__main__":
    unittest.main()
