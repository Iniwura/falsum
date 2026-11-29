import os
import unittest
from pathlib import Path

from falsum import phase5cx_resq_full_lockfile_scan as m


class Phase5CXProtocolTests(unittest.TestCase):
    def test_protocol_freezes_application_database_and_selection_before_candidate(self):
        protocol = m._load_protocol()
        self.assertTrue(protocol["frozen_before_candidate_implementation"])
        self.assertFalse(protocol["selection"]["candidate_dependent_filtering"])
        self.assertFalse(protocol["selection"]["baseline_dependent_filtering"])
        self.assertEqual(protocol["application"]["commit"],
                         "76ac2d3765b7d5defa403c1b141e898782b4c923")
        self.assertEqual(protocol["advisory_database"]["commit"],
                         "c5279d0b0c9e8b70df666eb6d1edbabcfd1176bd")
        self.assertEqual(protocol["baseline"]["cargo_audit"]["version"], "0.22.2")
        self.assertEqual(protocol["baseline"]["semver_reference"]["version"], "7.8.6")

    def test_unsupported_ranges_abstain_and_empty_ranges_preserve_rustsec_semantics(self):
        self.assertEqual(m._range_status("1.2.3", [], lambda *_: None), m.APPLICABLE)
        self.assertEqual(m._range_status("1.2.3", ["^1.0.0"], lambda *_: None), m.UNKNOWN)
        self.assertEqual(m._range_status(
            "1.2.3", [">= 2.0.0"], lambda version, requirement: False
        ), m.APPLICABLE)
        self.assertEqual(m._range_status(
            "2.2.0", [">= 2.0.0"], lambda version, requirement: True
        ), m.INAPPLICABLE)


class Phase5CXRealSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw_dir = os.environ.get("FALSUM_PHASE5CX_DB_DIR")
        if not raw_dir:
            raise unittest.SkipTest(
                "Requires the pinned RustSec checkout; the dedicated Phase 5CX workflow runs these source tests."
            )
        cls.db_dir = Path(raw_dir)
        cls.roster = m.build_roster(cls.db_dir)

    def test_roster_is_derived_from_the_exact_resq_lockfile_and_rustsec_commit(self):
        roster = self.roster
        self.assertEqual(roster["application_commit"],
                         "76ac2d3765b7d5defa403c1b141e898782b4c923")
        self.assertEqual(roster["lockfile_git_blob"],
                         "73f06efd4b385fb1629ccf06d2e1f540d42c47d7")
        self.assertEqual(roster["rustsec_commit"],
                         "c5279d0b0c9e8b70df666eb6d1edbabcfd1176bd")
        self.assertGreater(roster["unique_registry_package_versions"], 0)
        self.assertGreater(roster["matched_active_security_advisories"], 0)
        self.assertEqual(roster["selected_package_advisory_pairs"], len(roster["pairs"]))
        self.assertEqual(len(roster["sha256"]), 64)
        self.assertTrue(all(len(row["advisory_blob"]) == 40 for row in roster["pairs"]))

    def test_pinned_cargo_audit_artifact_matches_the_frozen_application_and_tool(self):
        raw_path = os.environ.get("FALSUM_PHASE5CX_BASELINE_REPORT")
        if not raw_path:
            raise unittest.SkipTest("Requires the exact prior cargo-audit artifact")
        report, baseline, digest = m._load_baseline_report(
            Path(raw_path), m._load_protocol()
        )
        self.assertEqual(digest, m.BASELINE_REPORT_SHA256)
        self.assertEqual(baseline["tool"], "cargo-audit")
        self.assertEqual(baseline["version"], "0.22.2")
        self.assertEqual(baseline["lockfile_dependency_count"], 805)
        self.assertEqual(baseline["full_lockfile_vulnerability_count"], 4)
        self.assertEqual(
            report["execution"]["working_directory"],
            "temporary directory outside the pinned application repository",
        )

    def test_prior_phase5by_cases_are_marked_calibration_not_new_holdout(self):
        pairs = {
            (row["package"], row["version"], row["advisory_id"]): row["prior_used_calibration"]
            for row in self.roster["pairs"]
        }
        expected = {
            ("crypto-bigint", "0.5.5", "RUSTSEC-2026-0387"),
            ("curve25519-dalek", "3.2.0", "RUSTSEC-2024-0344"),
            ("ed25519-dalek", "1.0.1", "RUSTSEC-2022-0093"),
            ("url", "2.5.8", "RUSTSEC-2026-0592"),
            ("anchor-lang", "1.0.0-rc.4", "RUSTSEC-2026-0144"),
            ("anchor-lang", "1.0.0-rc.4", "RUSTSEC-2026-0146"),
        }
        self.assertTrue(expected.issubset(pairs))
        for key in expected:
            self.assertTrue(pairs[key], key)

    def test_roster_hash_authenticates_manifest_and_selected_pairs(self):
        import copy
        tampered = copy.deepcopy(self.roster)
        tampered["manifest"]["selected_pair_count"] += 1
        with self.assertRaises(m.FullLockfileScanError):
            m.evaluate(self.db_dir, tampered, Path('unused-baseline.json'))
        tampered = copy.deepcopy(self.roster)
        tampered["pairs"][0]["version"] = "0.0.0"
        with self.assertRaises(m.FullLockfileScanError):
            m.evaluate(self.db_dir, tampered, Path('unused-baseline.json'))

    def test_roster_hash_is_deterministic(self):
        second = m.build_roster(self.db_dir)
        self.assertEqual(self.roster["sha256"], second["sha256"])
        self.assertEqual(self.roster["selected_package_advisory_pairs"],
                         second["selected_package_advisory_pairs"])


if __name__ == "__main__":
    unittest.main()
