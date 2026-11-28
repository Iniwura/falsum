import unittest

from falsum.phase5ck_resq_full_lockfile_matrix import (
    APPLICABLE,
    INAPPLICABLE,
    UNKNOWN,
    frozen_pairs,
    load_protocol,
    metrics,
    parse_advisory,
    package_inventory,
    prior_use_keys,
    ResQMatrixError,
)


class Phase5CKMatrixTests(unittest.TestCase):
    def test_frozen_inventory_and_pair_roster(self):
        protocol = load_protocol()
        pairs = frozen_pairs(protocol)
        self.assertEqual(len(protocol["application"]["packages"]), 799)
        self.assertEqual(len(protocol["advisory_database"]["advisories"]), 210)
        self.assertEqual(len(pairs), 234)
        self.assertEqual(len(prior_use_keys(protocol)), 6)
        self.assertEqual(len(pairs) - len(prior_use_keys(protocol)), 228)

    def test_package_inventory_is_order_independent_but_checksum_exact(self):
        protocol = {
            "application": {
                "packages": [
                    {"name": "z-crate", "version": "1.0.0", "checksum": "z" * 64},
                    {"name": "a-crate", "version": "2.0.0", "checksum": "a" * 64},
                ]
            }
        }
        lock_packages = {
            ("a-crate", "2.0.0"): [{"checksum": "a" * 64}],
            ("z-crate", "1.0.0"): [{"checksum": "z" * 64}],
        }
        package_inventory(lock_packages, protocol)

        changed = {
            "application": {
                "packages": [
                    {"name": "z-crate", "version": "1.0.0", "checksum": "0" * 64},
                    {"name": "a-crate", "version": "2.0.0", "checksum": "a" * 64},
                ]
            }
        }
        with self.assertRaises(ResQMatrixError):
            package_inventory(lock_packages, changed)

        missing = {
            "application": {
                "packages": [
                    {"name": "a-crate", "version": "2.0.0", "checksum": "a" * 64},
                ]
            }
        }
        with self.assertRaises(ResQMatrixError):
            package_inventory(lock_packages, missing)

    def test_withdrawn_advisory_is_excluded_from_primary_metrics(self):
        marker = chr(96) * 3
        raw = (
            marker + "toml\n"
            "[advisory]\n"
            'id = "RUSTSEC-2099-0001"\n'
            'package = "sample-crate"\n'
            'withdrawn = "2025-01-01"\n'
            "[versions]\n"
            "patched = []\n"
            "unaffected = []\n"
            + marker + "\n"
        ).encode()
        result = parse_advisory(raw, "RUSTSEC-2099-0001", "sample-crate")
        self.assertTrue(result["metadata_valid"])
        self.assertEqual(result["excluded_reason"], "withdrawn")

    def test_informational_advisory_is_excluded_from_primary_metrics(self):
        marker = chr(96) * 3
        raw = (
            marker + "toml\n"
            "[advisory]\n"
            'id = "RUSTSEC-2099-0002"\n'
            'package = "sample-crate"\n'
            'informational = "unmaintained"\n'
            "[versions]\n"
            "patched = []\n"
            "unaffected = []\n"
            + marker + "\n"
        ).encode()
        result = parse_advisory(raw, "RUSTSEC-2099-0002", "sample-crate")
        self.assertTrue(result["metadata_valid"])
        self.assertEqual(result["excluded_reason"], "informational")

    def test_missing_version_metadata_fails_closed_for_candidate(self):
        marker = chr(96) * 3
        raw = (
            marker + "toml\n"
            "[advisory]\n"
            'id = "RUSTSEC-2099-0003"\n'
            'package = "sample-crate"\n'
            + marker + "\n"
        ).encode()
        result = parse_advisory(raw, "RUSTSEC-2099-0003", "sample-crate")
        self.assertFalse(result["metadata_valid"])
        self.assertEqual(result["metadata_error"], "versions_table_missing")
        self.assertIsNone(result["versions"])

    def test_metrics_keep_abstentions_in_full_reference_denominators(self):
        rows = [
            {
                "falsum_candidate": APPLICABLE,
                "cargo_audit_reference": APPLICABLE,
                "semver_reference": APPLICABLE,
            },
            {
                "falsum_candidate": INAPPLICABLE,
                "cargo_audit_reference": INAPPLICABLE,
                "semver_reference": INAPPLICABLE,
            },
            {
                "falsum_candidate": UNKNOWN,
                "cargo_audit_reference": INAPPLICABLE,
                "semver_reference": UNKNOWN,
            },
            {
                "falsum_candidate": UNKNOWN,
                "cargo_audit_reference": APPLICABLE,
                "semver_reference": UNKNOWN,
            },
        ]
        result = metrics(rows)
        cargo = result["cargo_audit"]
        self.assertEqual(cargo["sample_size"], 4)
        self.assertEqual(cargo["coverage"], 2)
        self.assertEqual(cargo["abstentions"], 2)
        self.assertEqual(cargo["true_positives"], 1)
        self.assertEqual(cargo["true_negatives"], 1)
        self.assertEqual(cargo["false_acceptances"], 0)
        self.assertEqual(cargo["false_rejections"], 0)
        # Full reference denominators include abstained positive and negative cases.
        self.assertEqual(cargo["reference_positive"], 2)
        self.assertEqual(cargo["reference_negative"], 2)
        self.assertEqual(cargo["false_acceptance_denominator"], 2)
        self.assertEqual(cargo["false_rejection_denominator"], 2)
        # Selective rates expose the smaller covered denominators separately.
        self.assertEqual(cargo["covered_false_acceptance_denominator"], 1)
        self.assertEqual(cargo["covered_false_rejection_denominator"], 1)


if __name__ == "__main__":
    unittest.main()
