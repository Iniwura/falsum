"""Adversarial tests for Phase5BO ecosystem-native semantics."""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
from unittest.mock import patch
import unittest

from falsum import phase5bo_ecosystem_semantics as m


ROOT = Path(__file__).resolve().parents[1]


def pypi_advisory(events, *, range_type="ECOSYSTEM"):
    return {
        "id": "GHSA-test-test-test",
        "database_specific": {"github_reviewed": True},
        "affected": [{
            "package": {"ecosystem": "PyPI", "name": "demo"},
            "ranges": [{"type": range_type, "events": events}],
        }],
    }


def npm_advisory(events):
    return {
        "id": "GHSA-test-test-test",
        "database_specific": {"github_reviewed": True},
        "affected": [{
            "package": {"ecosystem": "npm", "name": "demo"},
            "ranges": [{"type": "ECOSYSTEM", "events": events}],
        }],
    }


class EcosystemSemanticsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with (ROOT / m.PROTOCOL).open(encoding="utf-8") as handle:
            cls.protocol = json.load(handle)
        with (ROOT / "data/phase5bo-ecosystem-semantics-result.json").open(encoding="utf-8") as handle:
            cls.result = json.load(handle)

    def test_snapshot_backed_audit_never_reads_live_registry(self):
        with patch.object(m, "_fetch", side_effect=AssertionError("live fetch used during audit")):
            report = m.audit(ROOT)
        self.assertTrue(report["offline_snapshot_only"])
        self.assertEqual(report["registry_snapshot_verification"]["live_registry_reads"], 0)
        self.assertEqual(report["registry_snapshot_verification"]["claimed_versions_verified"], 14)

    def test_legacy_and_prerelease_regressions_are_resolved(self):
        self.assertEqual(self.result["policies"]["improved_candidate"], {
            "correct": 14, "incorrect": 0, "denominator": 14,
        })
        regression_targets = {
            ("PyPI", "pymongo", "0.1pre"),
            ("PyPI", "setuptools", "0.6c11"),
        }
        rows = {(row["target"]["ecosystem"], row["target"]["package"], row["target"]["version"]): row
                for row in self.result["cases"]}
        for target in regression_targets:
            self.assertIn(target, rows)
            self.assertTrue(rows[target]["candidate_correct"])
            self.assertNotEqual(rows[target]["candidate_decision"], m.UNKNOWN)

    def test_additional_unseen_cases_and_claim_actions_are_scored(self):
        self.assertEqual(self.result["coverage"]["additional_unseen_cases"], 12)
        # The committed Phase5BO result is historical and must remain byte-for-byte unchanged.
        self.assertEqual(self.result["coverage"]["prerelease_cases"], 4)
        self.assertNotIn("metadata_correction", self.result)

        # Recompute the corrected metadata from the same frozen source cohort.
        recomputed = m.audit(ROOT)
        self.assertEqual(recomputed["coverage"]["prerelease_cases"], 5)
        self.assertEqual(recomputed["metadata_correction"]["previous_prerelease_cases"], 4)
        self.assertEqual(recomputed["metadata_correction"]["corrected_prerelease_cases"], 5)
        self.assertFalse(recomputed["metadata_correction"]["decision_labels_changed"])
        self.assertFalse(recomputed["metadata_correction"]["case_decisions_changed"])
        self.assertFalse(recomputed["metadata_correction"]["policy_scores_changed"])
        self.assertEqual(recomputed["policies"]["improved_candidate"], self.result["policies"]["improved_candidate"])
        self.assertEqual(
            recomputed["policies"]["structured_claim_action_selection"],
            self.result["policies"]["structured_claim_action_selection"],
        )
        self.assertEqual(self.result["policies"]["structured_claim_action_selection"], {
            "correct": 14, "incorrect": 0, "denominator": 14,
        })
        self.assertTrue(self.result["answer_surface_audit"]["selection_by_candidate_claim_and_action"])
        self.assertFalse(self.result["answer_surface_audit"]["reference_label_to_token_mapping_used"])
        self.assertEqual(self.result["answer_surface_audit"]["selection_contract"],
                         "structured_decision_and_action")
        self.assertFalse(self.result["answer_surface_audit"]["natural_language_answer_evaluation_performed"])
        self.assertEqual(self.result["interpretation"]["natural_language_answer_evaluation"], {
            "performed": False,
            "scored": False,
            "reason": "Phase5BO evaluates structured decision/action claims; option prose is display text, not a natural-language model answer.",
        })
        for case in self.protocol["cases"]:
            self.assertEqual(len(case["options"]), 3)
            self.assertNotIn("correct_answer_token", case["reference"])
            self.assertEqual({option["claim"]["decision"] for option in case["options"]},
                             {m.APPLICABLE, m.INAPPLICABLE, m.UNKNOWN})

    def test_answer_selection_uses_candidate_claim_not_reference_label(self):
        case = next(case for case in self.protocol["cases"] if case["reference"]["label"] == m.INAPPLICABLE)
        selected = m._select_structured_claim_action(case["options"], m.APPLICABLE, m.BLOCK_OR_UPGRADE)
        self.assertEqual(selected["claim"]["decision"], m.APPLICABLE)
        self.assertEqual(case["reference"]["label"], m.INAPPLICABLE)

    def test_structured_selection_requires_matching_action(self):
        case = self.protocol["cases"][0]
        with self.assertRaises(m.EcosystemSemanticsError):
            m._select_structured_claim_action(case["options"], m.APPLICABLE, m.NO_ACTION_FOR_ADVISORY)

    def test_natural_language_option_text_is_not_scored_as_model_answer(self):
        case = self.protocol["cases"][0]
        self.assertTrue(all(isinstance(option["claim"]["text"], str) for option in case["options"]))
        self.assertNotIn("natural_language_answer", case)

    def test_pypi_disjoint_intervals_and_boundaries(self):
        advisory = pypi_advisory([
            {"introduced": "0"}, {"fixed": "1.0"},
            {"introduced": "2.0"}, {"last_affected": "3.0"},
        ])
        self.assertEqual(m._candidate_status(advisory, "PyPI", "demo", "0.6c11"), m.APPLICABLE)
        self.assertEqual(m._candidate_status(advisory, "PyPI", "demo", "1.5"), m.INAPPLICABLE)
        self.assertEqual(m._candidate_status(advisory, "PyPI", "demo", "2.5"), m.APPLICABLE)
        self.assertEqual(m._candidate_status(advisory, "PyPI", "demo", "3.0"), m.APPLICABLE)
        self.assertEqual(m._candidate_status(advisory, "PyPI", "demo", "3.1"), m.INAPPLICABLE)

    def test_pypi_reference_unions_disjoint_intervals(self):
        advisory = pypi_advisory([
            {"introduced": "0"}, {"fixed": "1.0"},
            {"introduced": "2.0"}, {"last_affected": "3.0"},
        ])
        self.assertEqual(m._pypi_reference_status(advisory, "demo", "0.6c11"), m.APPLICABLE)
        self.assertEqual(m._pypi_reference_status(advisory, "demo", "1.5"), m.INAPPLICABLE)
        self.assertEqual(m._pypi_reference_status(advisory, "demo", "2.5"), m.APPLICABLE)
        self.assertEqual(m._pypi_reference_status(advisory, "demo", "3.0"), m.APPLICABLE)
        self.assertEqual(m._pypi_reference_status(advisory, "demo", "3.1"), m.INAPPLICABLE)

    def test_npm_prerelease_interval_is_semver_aware(self):
        advisory = npm_advisory([
            {"introduced": "1.7.2"}, {"fixed": "2.1.2"},
        ])
        self.assertEqual(m._candidate_status(advisory, "npm", "demo", "2.0.0-rc1"), m.APPLICABLE)
        self.assertEqual(m._candidate_status(advisory, "npm", "demo", "2.1.2"), m.INAPPLICABLE)

    def test_unsupported_range_fails_closed(self):
        advisory = pypi_advisory([
            {"introduced": "0"}, {"fixed": "1.0"},
        ], range_type="GIT")
        self.assertEqual(m._candidate_status(advisory, "PyPI", "demo", "0.5"), m.UNKNOWN)
        self.assertEqual(m._candidate_status(advisory, "PyPI", "demo", "2.0"), m.UNKNOWN)
        self.assertEqual(m._pypi_reference_status(advisory, "demo", "0.5"), m.UNKNOWN)

    def test_numeric_limit_and_late_malformed_events_fail_closed(self):
        for events in (
            [{"introduced": "0"}, {"limit": "1.0"}],
            [{"introduced": "0"}, {"fixed": "1.0"}, {"unexpected": "2.0"}],
        ):
            advisory = pypi_advisory(events)
            self.assertEqual(m._candidate_status(advisory, "PyPI", "demo", "0.5"), m.UNKNOWN)
            self.assertEqual(m._pypi_reference_status(advisory, "demo", "0.5"), m.UNKNOWN)

    def test_malformed_advisory_shape_fails_closed_without_crashing(self):
        advisory = pypi_advisory([{ "introduced": "0" }, { "fixed": "1.0" }])
        advisory["database_specific"] = []
        self.assertEqual(m._candidate_status(advisory, "PyPI", "demo", "0.5"), m.UNKNOWN)
        advisory = pypi_advisory([{ "introduced": "0" }, { "fixed": "1.0" }])
        advisory["affected"].append("not-an-affected-row")
        self.assertEqual(m._candidate_status(advisory, "PyPI", "demo", "0.5"), m.UNKNOWN)
        self.assertEqual(m._pypi_reference_status(advisory, "demo", "0.5"), m.UNKNOWN)

    def test_supported_unbounded_limit_is_not_confused_with_numeric_limit(self):
        advisory = pypi_advisory([{ "introduced": "1.0" }, { "limit": "*" }])
        self.assertEqual(m._candidate_status(advisory, "PyPI", "demo", "99.0"), m.APPLICABLE)
        self.assertEqual(m._pypi_reference_status(advisory, "demo", "99.0"), m.APPLICABLE)

    def test_candidate_semantics_do_not_call_reference_resolver(self):
        advisory = pypi_advisory([{ "introduced": "0" }, {"fixed": "1.0"}])
        with patch.object(m, "_reference_status", side_effect=AssertionError("reference used by candidate")):
            self.assertEqual(m._candidate_status(advisory, "PyPI", "demo", "0.5"), m.APPLICABLE)

    def test_prerelease_coverage_counts_pep440_c_and_pre_aliases(self):
        self.assertTrue(m._is_prerelease_target({"ecosystem": "PyPI", "version": "0.6c11"}))
        self.assertTrue(m._is_prerelease_target({"ecosystem": "PyPI", "version": "0.1pre"}))
        self.assertTrue(m._is_prerelease_target({"ecosystem": "npm", "version": "2.0.0-rc1"}))
        self.assertTrue(m._is_prerelease_target({"ecosystem": "npm", "version": "0.20.0-0"}))
        self.assertTrue(m._is_prerelease_target({"ecosystem": "npm", "version": "1.7.0-beta.0"}))
        self.assertFalse(m._is_prerelease_target({"ecosystem": "PyPI", "version": "0.7.2"}))
        self.assertFalse(m._is_prerelease_target({"ecosystem": "npm", "version": "1.2.3"}))

    def test_audit_preserves_historical_result_and_reports_prerelease_metadata_correction(self):
        historical_path = ROOT / "data/phase5bo-ecosystem-semantics-result.json"
        historical_raw = historical_path.read_bytes()
        historical = json.loads(historical_raw.decode("utf-8"))
        actual = m.audit(ROOT)
        correction = actual["metadata_correction"]
        historical_blob = hashlib.sha1(
            b"blob " + str(len(historical_raw)).encode("ascii") + bytes([0]) + historical_raw
        ).hexdigest()

        self.assertEqual(correction["previous_result_git_blob_sha1"], historical_blob)
        self.assertEqual(correction["previous_prerelease_cases"], historical["coverage"]["prerelease_cases"])
        self.assertEqual(correction["corrected_prerelease_cases"], actual["coverage"]["prerelease_cases"])
        self.assertEqual(actual["coverage"]["prerelease_cases"], 5)
        self.assertEqual(actual["cases"], historical["cases"])
        self.assertEqual(actual["policies"], historical["policies"])

        normalized = copy.deepcopy(actual)
        normalized.pop("metadata_correction")
        normalized["coverage"]["prerelease_cases"] = historical["coverage"]["prerelease_cases"]
        self.assertEqual(normalized, historical)

    def test_snapshot_manifest_has_hashes_for_every_registry_and_advisory(self):
        self.assertEqual(len(self.protocol["registries"]), 6)
        self.assertEqual(len(self.protocol["advisories"]), 6)
        for item in list(self.protocol["registries"].values()) + list(self.protocol["advisories"].values()):
            self.assertRegex(item["sha256"], r"^[0-9a-f]{64}$")
            self.assertTrue(item["snapshot"].startswith("data/phase5bo-registry-snapshots/"))


if __name__ == "__main__":
    unittest.main()
