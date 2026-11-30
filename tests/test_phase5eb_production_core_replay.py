import json
from pathlib import Path
import unittest

from falsum import phase5bm_independent_balanced_holdout as legacy
from falsum.phase5eb_production_core_replay import (
    APPLICABLE,
    INAPPLICABLE,
    UNKNOWN,
    production_decision,
)
from falsum.osv import version_status

ROOT = Path(__file__).resolve().parents[1]


def setuptools_advisory():
    return {
        "id": "GHSA-27x4-j476-jp5f",
        "affected": [{
            "package": {"ecosystem": "PyPI", "name": "setuptools"},
            "ranges": [{"type": "ECOSYSTEM", "events": [
                {"introduced": "0"}, {"fixed": "0.7"}
            ]}],
        }],
    }


def pymongo_advisory():
    return {
        "id": "GHSA-98qm-wvgf-w4cf",
        "affected": [{
            "package": {"ecosystem": "PyPI", "name": "pymongo"},
            "ranges": [{"type": "ECOSYSTEM", "events": [
                {"introduced": "3.9.0"}, {"fixed": "4.18.3"}
            ]}],
        }],
    }


class Phase5EBProductionCoreReplayTests(unittest.TestCase):
    def test_production_core_handles_both_historical_prerelease_misses(self):
        setuptools = setuptools_advisory()
        pymongo = pymongo_advisory()
        self.assertEqual(
            production_decision(setuptools, {
                "ecosystem": "PyPI", "package": "setuptools", "version": "0.6c11"
            }),
            APPLICABLE,
        )
        self.assertEqual(
            production_decision(pymongo, {
                "ecosystem": "PyPI", "package": "pymongo", "version": "0.1pre"
            }),
            INAPPLICABLE,
        )

    def test_historical_numeric_only_candidate_abstains_on_the_same_two_cases(self):
        self.assertEqual(
            legacy.falsum_status(setuptools_advisory(), {
                "ecosystem": "PyPI", "package": "setuptools", "version": "0.6c11"
            }),
            UNKNOWN,
        )
        self.assertEqual(
            legacy.falsum_status(pymongo_advisory(), {
                "ecosystem": "PyPI", "package": "pymongo", "version": "0.1pre"
            }),
            UNKNOWN,
        )

    def test_stable_boundary_cases_remain_correct_in_production_core(self):
        self.assertEqual(
            version_status(setuptools_advisory(), "PyPI", "setuptools", "0.7.2"),
            "unaffected",
        )
        self.assertEqual(
            version_status(pymongo_advisory(), "PyPI", "pymongo", "4.18.2"),
            "affected",
        )

    def test_malformed_pep440_version_fails_closed(self):
        self.assertEqual(
            production_decision(setuptools_advisory(), {
                "ecosystem": "PyPI", "package": "setuptools", "version": "not-a-version"
            }),
            UNKNOWN,
        )

    def test_historical_phase5bn_negative_result_is_preserved(self):
        path = ROOT / "data/phase5bn-corrected-independent-holdout-result.json"
        result = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(result["policies"]["falsum"], {
            "correct": 22, "incorrect": 2, "denominator": 24
        })
        self.assertFalse(result["interpretation"]["falsum_beats_external_resolver"])
        self.assertFalse(result["interpretation"]["independent_human_appsec_gold"])

    def test_all_frozen_input_git_blob_pins_match(self):
        from falsum.phase5eb_production_core_replay import _load_inputs
        protocol, historical = _load_inputs()
        self.assertEqual(len(protocol["records"]), 12)
        self.assertEqual(len(historical["cases"]), 24)

    def test_verified_replay_result_reports_production_24_of_24_without_rewriting_history(self):
        path = ROOT / "data/phase5eb-production-core-retrospective-replay-result.json"
        result = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(result["policies"]["production_osv_core"], {
            "correct": 24, "incorrect": 0, "denominator": 24
        })
        self.assertEqual(result["policies"]["historical_phase5bn_candidate"], {
            "correct": 22, "incorrect": 2, "denominator": 24
        })
        self.assertEqual(result["historical_phase5bn_inputs"]["advisories_sha256_verified"], 12)
        self.assertEqual(len(result["cases"]), 24)
        self.assertFalse(result["interpretation"]["new_independent_holdout"])
        self.assertFalse(result["interpretation"]["historical_phase5bn_result_modified"])
        self.assertEqual(result["diagnostics"]["historical_correct_cases_regressed_by_production_core"], [])

    def test_protocol_explicitly_marks_this_as_retrospective_not_a_new_holdout(self):
        path = ROOT / "data/phase5eb-production-core-replay-protocol.json"
        protocol = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(protocol["status"], "PHASE5EB_PRODUCTION_CORE_RETROSPECTIVE_REPLAY_PROTOCOL_FROZEN")
        self.assertEqual(protocol["scope"]["cases"], 24)
        self.assertTrue(protocol["limits"][0].startswith("Same 24 cases"))
        self.assertTrue(protocol["evaluation_contract"]["no_outcome_based_reselection"])


if __name__ == "__main__":
    unittest.main()
