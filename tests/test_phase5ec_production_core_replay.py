import json
from pathlib import Path
import unittest

from falsum.phase5ec_production_core_replay import _is_prerelease_target, run_replay
from falsum.phase5bo_ecosystem_semantics import _is_prerelease_target as phase5bo_is_prerelease_target
from falsum.osv import version_status

ROOT = Path(__file__).resolve().parents[1]


class Phase5ECProductionCoreReplayTests(unittest.TestCase):
    def test_production_core_replays_all_frozen_phase5bo_cases_offline(self):
        result = run_replay()
        self.assertEqual(result["inputs"]["advisory_snapshots_sha256_verified"], 6)
        self.assertEqual(result["inputs"]["registry_snapshots_sha256_verified"], 6)
        self.assertEqual(result["policies"]["production_osv_core"], {
            "correct": 14, "incorrect": 0, "denominator": 14
        })
        self.assertEqual(result["policies"]["phase5bo_historical_candidate"], {
            "correct": 14, "incorrect": 0, "denominator": 14
        })
        self.assertEqual(result["diagnostics"]["historical_candidate_correct_cases_regressed"], [])
        self.assertEqual(result["diagnostics"]["production_core_unknown_cases"], [])
        self.assertEqual(result["coverage"]["prerelease_cases"], 5)
        self.assertEqual(result["coverage"]["phase5bo_reported_prerelease_cases"], 4)
        self.assertEqual(result["coverage"]["phase5bo_original_prerelease_cases_before_metadata_correction"], 4)
        correction = result["diagnostics"]["phase5bo_prerelease_count_metadata_correction"]
        self.assertEqual(correction["historical_reported_count"], 4)
        self.assertEqual(correction["corrected_reported_count"], 5)
        self.assertEqual(correction["recomputed_pep440_semver_count"], 5)
        self.assertEqual(
            result["diagnostics"]["phase5bo_prerelease_count_metadata_correction"]["missed_case_ids"],
            ["dde13b57d6502181"],
        )
        self.assertFalse(result["interpretation"]["new_independent_holdout"])
        self.assertFalse(result["interpretation"]["independent_human_appsec_gold"])
        self.assertFalse(result["interpretation"]["live_registry_reads"])

    def test_phase5bo_historical_result_remains_unchanged(self):
        result = json.loads((ROOT / "data/phase5bo-ecosystem-semantics-result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["policies"]["improved_candidate"], {
            "correct": 14, "denominator": 14, "incorrect": 0
        })
        self.assertEqual(result["coverage"]["additional_unseen_cases"], 12)
        self.assertEqual(result["coverage"]["regression_cases"], 2)
        self.assertEqual(result["coverage"]["prerelease_cases"], 4)
        self.assertNotIn("metadata_correction", result)

    def test_protocol_is_explicitly_retrospective(self):
        protocol = json.loads((ROOT / "data/phase5ec-production-core-replay-protocol.json").read_text(encoding="utf-8"))
        self.assertEqual(protocol["status"], "PHASE5EC_PRODUCTION_CORE_RETROSPECTIVE_REPLAY_PROTOCOL_FROZEN")
        self.assertEqual(protocol["scope"]["cases"], 14)
        self.assertTrue(any("retrospective" in x for x in protocol["limits"]))

    def test_prerelease_metadata_uses_the_same_strict_semver_parser(self):
        for version in ("1.2.3-rc.1", "1.2.3-0", "1.2.3-notvalid"):
            target = {"ecosystem": "npm", "version": version}
            self.assertTrue(_is_prerelease_target(target))
            self.assertEqual(_is_prerelease_target(target), phase5bo_is_prerelease_target(target))
        for version in ("1.2.3+build.1", "1.2.3", "not-a-semver", "1.2.3-01"):
            target = {"ecosystem": "npm", "version": version}
            self.assertFalse(_is_prerelease_target(target))
            self.assertEqual(_is_prerelease_target(target), phase5bo_is_prerelease_target(target))

    def test_production_resolver_preserves_prerelease_semantics(self):
        # These are exact targets from the frozen Phase5BO cohort.
        result = run_replay()
        by_case = {case["case_id"]: case for case in result["cases"]}
        self.assertEqual(by_case["52544753136f814c"]["production_core_decision"], "APPLICABLE")
        self.assertEqual(by_case["dde13b57d6502181"]["production_core_decision"], "APPLICABLE")
        self.assertEqual(by_case["b8cfbb8df540aa98"]["production_core_decision"], "INAPPLICABLE")
        self.assertEqual(by_case["ebad8e977101df8b"]["production_core_decision"], "APPLICABLE")
        self.assertEqual(by_case["1e139f78da63bac4"]["production_core_decision"], "APPLICABLE")


if __name__ == "__main__":
    unittest.main()
