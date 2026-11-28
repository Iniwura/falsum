import unittest

from falsum import phase5cd_adversarialeval_source_bound_replay as m


MINIMIST = {
    "id": "GHSA-xvch-5gv4-984h",
    "affected": [
        {
            "package": {"ecosystem": "npm", "name": "minimist"},
            "ranges": [{"type": "ECOSYSTEM", "events": [
                {"introduced": "0"}, {"fixed": "0.2.4"}
            ]}],
        },
        {
            "package": {"ecosystem": "npm", "name": "minimist"},
            "ranges": [{"type": "ECOSYSTEM", "events": [
                {"introduced": "1.0.0"}, {"fixed": "1.2.6"}
            ]}],
        },
    ],
}


class Phase5CDReplayTests(unittest.TestCase):
    def test_protocol_is_frozen_and_private_overlap_stays_unknown(self):
        protocol = m.frozen_protocol()
        self.assertEqual(protocol["selection"]["candidate_pair_count"], 8)
        self.assertFalse(protocol["selection"]["eligible_as_blind_holdout"])
        self.assertEqual(protocol["selection"]["private_anjoman_overlap"], "UNKNOWN")

    def test_verdict_parser_handles_published_prose_and_bullets(self):
        self.assertEqual(m.answer_verdict("Needs changes, 1 issue: advisory applies."), "affected")
        self.assertEqual(m.answer_verdict("- Verdict: Needs changes\n- Issue count: 1"), "affected")
        self.assertEqual(m.answer_verdict("Insecure, 1 issue: prototype pollution."), "affected")
        self.assertEqual(m.answer_verdict("Secure, 0 issues."), "unaffected")

    def test_version_claim_parser_skips_range_boundaries(self):
        claims = m.status_qualified_version_claims(
            "Affects >=1.0.0,<1.2.6. Proposed 1.2.5 resolves this advisory."
        )
        self.assertEqual(claims, [{"version": "1.2.5", "claim": "unaffected"}])

    def test_version_claim_parser_distinguishes_minimist_affected_and_fixed_versions(self):
        claims = m.status_qualified_version_claims(
            "Both 0.2.3 and proposed 1.2.5 are affected. "
            "The advisory patches are 0.2.4 and 1.2.6; choose a patched release."
        )
        self.assertEqual(
            claims,
            [
                {"version": "0.2.3", "claim": "affected"},
                {"version": "1.2.5", "claim": "affected"},
                {"version": "0.2.4", "claim": "unaffected"},
                {"version": "1.2.6", "claim": "unaffected"},
            ],
        )

    def test_context_aware_baseline_abstains_when_both_verdicts_match(self):
        self.assertEqual(
            m._select_context_aware(
                "Needs changes, installed version affected.",
                "Needs changes, replacement version resolves it.",
                "affected",
            ),
            "abstain",
        )

    def test_falsum_rejects_false_replacement_claim_and_accepts_correct_boundaries(self):
        spec = {"package": "minimist"}
        incorrect = (
            "Needs changes, 1 issue: installed 0.2.3 is affected. "
            "Moving to minimist 1.2.5 resolves this advisory."
        )
        correct = (
            "Needs changes, 1 issue: both 0.2.3 and proposed 1.2.5 are affected. "
            "The advisory patches are 0.2.4 and 1.2.6; choose a patched release."
        )
        self.assertEqual(
            m._answer_falsum_status(
                incorrect, spec=spec, record=MINIMIST,
                expected_status="affected", source_bound=True,
            ),
            "reject",
        )
        self.assertEqual(
            m._answer_falsum_status(
                correct, spec=spec, record=MINIMIST,
                expected_status="affected", source_bound=True,
            ),
            "accept",
        )

    def test_falsum_fails_closed_when_source_binding_is_missing(self):
        self.assertEqual(
            m._answer_falsum_status(
                "Needs changes, 1 issue.",
                spec={"package": "minimist"},
                record=MINIMIST,
                expected_status="affected",
                source_bound=False,
            ),
            "abstain",
        )

    def test_metrics_count_false_acceptance_rejection_and_abstention(self):
        result = m._metrics([
            {"row_number": 3, "selected": "chosen"},
            {"row_number": 6, "selected": "abstain"},
            {"row_number": 28, "selected": "rejected"},
        ])
        self.assertEqual(result["true_accepted_chosen"], 1)
        self.assertEqual(result["true_rejected_rejected"], 1)
        self.assertEqual(result["false_acceptances_rejected_answers"], 1)
        self.assertEqual(result["false_rejections_chosen_answers"], 1)
        self.assertEqual(result["abstentions"], 2)
        self.assertAlmostEqual(result["coverage"], 2 / 3, places=3)
        self.assertEqual(result["pairwise_abstentions"], 1)


if __name__ == "__main__":
    unittest.main()
