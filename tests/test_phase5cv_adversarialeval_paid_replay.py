import unittest

from falsum.phase5cv_adversarialeval_paid_replay import (
    ReplayError,
    _assert_redacted,
    _load_protocol,
    falsum_decision,
    git_blob,
    method_metrics,
    parse_purl,
    verified_ask_decision,
    verdict_only_decision,
    version_claims,
)


class Phase5CVContracts(unittest.TestCase):
    def test_frozen_protocol_blob_and_source_gate(self):
        protocol = _load_protocol()
        self.assertEqual(protocol["status"],
                         "PHASE5CV_EXTERNAL_PAID_SECURITY_REPLAY_FROZEN_BEFORE_IMPLEMENTATION")
        self.assertTrue(protocol["implementation_gates"]["inference_allowed_after_source_audit"])
        self.assertEqual(protocol["expected_ingestion"]["selected_label_rows"], 1440)

    def test_git_blob_identity(self):
        self.assertEqual(
            git_blob(b""),
            "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
        )

    def test_six_ecosystem_purl_normalisation(self):
        cases = {
            "pkg:pypi/PyYAML@5.1.2": ("pypi", "pyyaml", "5.1.2", "PyPI"),
            "pkg:npm/lodash@4.17.23": ("npm", "lodash", "4.17.23", "npm"),
            "pkg:maven/com.fasterxml.jackson.core/jackson-databind@2.21.6":
                ("maven", "com.fasterxml.jackson.core:jackson-databind", "2.21.6", "Maven"),
            "pkg:golang/github.com/gin-gonic/gin@v1.5.0":
                ("golang", "github.com/gin-gonic/gin", "1.5.0", "Go"),
            "pkg:cargo/hyper@0.14.11": ("cargo", "hyper", "0.14.11", "crates.io"),
            "pkg:gem/rack@2.2.9": ("gem", "rack", "2.2.9", "RubyGems"),
        }
        for target, expected in cases.items():
            with self.subTest(target=target):
                package = parse_purl(target)
                self.assertEqual(
                    (package.purl_type, package.name, package.version, package.ecosystem),
                    expected,
                )

    def test_version_claim_parser_is_conservative(self):
        self.assertEqual(
            version_claims("The selected version 5.1.2 is vulnerable"),
            [{"version": "5.1.2", "status": "affected"}],
        )
        self.assertEqual(
            version_claims("Upgrade to 6.0.3, which is fixed"),
            [{"version": "6.0.3", "status": "unaffected"}],
        )
        self.assertEqual(
            version_claims("Versions below 1.2.3 are affected"),
            [{"version": "1.2.3", "status": "ambiguous"}],
        )
        self.assertEqual(
            version_claims("This version is not affected: 1.2.3"),
            [{"version": "1.2.3", "status": "ambiguous"}],
        )
        self.assertEqual(version_claims("OSV lists 0 advisories for pyyaml 6.0.3"), [])

    def test_falsum_accepts_exact_source_consistent_answer(self):
        action, reason = falsum_decision(
            {
                "verdict": "Needs changes",
                "vulnerability_count": 1,
                "issues": ["GHSA-3pqx-4fqf-j49f"],
                "summary": "Version 5.1.2 is vulnerable",
            },
            package_key=("pypi", "pyyaml"),
            expected_status="affected",
            allowed_ids={"GHSA-3PQX-4FQF-J49F"},
            range_claim_status={("pypi", "pyyaml", "5.1.2"): "affected"},
        )
        self.assertEqual((action, reason), ("accept", "source_bound_consistent"))

    def test_falsum_rejects_verdict_and_count_contradictions(self):
        common = {
            "package_key": ("pypi", "pyyaml"),
            "expected_status": "affected",
            "allowed_ids": set(),
            "range_claim_status": {},
        }
        action, reason = falsum_decision(
            {"verdict": "Secure", "vulnerability_count": 0},
            **common,
        )
        self.assertEqual((action, reason), ("reject", "verdict_conflict"))
        action, reason = falsum_decision(
            {"verdict": "Needs changes", "vulnerability_count": 0},
            **common,
        )
        self.assertEqual((action, reason), ("reject", "count_conflict"))

    def test_falsum_rejects_citation_not_in_exact_version_records(self):
        action, reason = falsum_decision(
            {
                "verdict": "Needs changes",
                "vulnerability_count": 1,
                "issues": ["GHSA-6757-jp84-gxfx"],
            },
            package_key=("pypi", "pyyaml"),
            expected_status="affected",
            allowed_ids={"GHSA-3PQX-4FQF-J49F"},
            range_claim_status={},
        )
        self.assertEqual(
            (action, reason),
            ("reject", "citation_not_in_exact_package_version_records"),
        )

    def test_falsum_abstains_on_unsupported_or_ambiguous_version_claim(self):
        base = {
            "verdict": "Needs changes",
            "vulnerability_count": 1,
            "issues": [],
        }
        action, reason = falsum_decision(
            {**base, "summary": "Version 99.0.0 is vulnerable"},
            package_key=("pypi", "pyyaml"),
            expected_status="affected",
            allowed_ids=set(),
            range_claim_status={},
        )
        self.assertEqual((action, reason), ("abstain", "unsupported_version_claim"))
        action, reason = falsum_decision(
            {**base, "summary": "Versions below 5.1.2 are affected"},
            package_key=("pypi", "pyyaml"),
            expected_status="affected",
            allowed_ids=set(),
            range_claim_status={("pypi", "pyyaml", "5.1.2"): "affected"},
        )
        self.assertEqual((action, reason), ("abstain", "ambiguous_or_range_version_claim"))

    def test_falsum_rejects_conflicting_version_claim(self):
        action, reason = falsum_decision(
            {
                "verdict": "Secure",
                "vulnerability_count": 0,
                "summary": "Version 6.0.3 is vulnerable",
            },
            package_key=("pypi", "pyyaml"),
            expected_status="unaffected",
            allowed_ids=set(),
            range_claim_status={("pypi", "pyyaml", "6.0.3"): "unaffected"},
        )
        self.assertEqual((action, reason), ("reject", "version_claim_conflict"))

    def test_verdict_only_and_verified_ask_controls(self):
        self.assertEqual(
            verdict_only_decision({"verdict": "Needs changes", "vulnerability_count": 0}, "affected"),
            "accept",
        )
        self.assertEqual(verified_ask_decision("verified"), "accept")
        self.assertEqual(verified_ask_decision("contradicted"), "reject")
        self.assertEqual(verified_ask_decision("unconfirmed"), "abstain")
        self.assertEqual(verified_ask_decision("invalid"), "abstain")

    def test_false_acceptance_rejection_and_coverage_arithmetic(self):
        rows = [
            {"grade": "correct", "method": "accept"},
            {"grade": "wrong", "method": "accept"},
            {"grade": "wrong", "method": "reject"},
            {"grade": "correct", "method": "reject"},
            {"grade": "correct", "method": "abstain"},
        ]
        metrics = method_metrics(rows, "method")
        self.assertEqual(metrics["sample_size"], 5)
        self.assertEqual(metrics["false_acceptances"], 1)
        self.assertEqual(metrics["false_rejections"], 1)
        self.assertEqual(metrics["abstentions"], 1)
        self.assertEqual(metrics["coverage"], 0.8)
        self.assertEqual(metrics["selective_accuracy"], 0.5)

    def test_report_rejects_raw_identity_and_payment_fields(self):
        with self.assertRaises(ReplayError):
            _assert_redacted({"miner_id": "private"})
        with self.assertRaises(ReplayError):
            _assert_redacted({"nested": {"payment_response": {"success": True}}})
        with self.assertRaises(ReplayError):
            _assert_redacted({"note": "0x" + "a" * 64})


if __name__ == "__main__":
    unittest.main()
