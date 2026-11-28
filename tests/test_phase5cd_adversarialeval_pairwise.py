import tempfile
import unittest
from pathlib import Path

from falsum import phase5cd_adversarialeval_pairwise as m


class AdversarialEvalPairwiseTests(unittest.TestCase):
    def test_protocol_freezes_same_inputs_and_explicit_exclusion(self):
        protocol = m.frozen_protocol()
        cases = protocol["candidate_pairs"]
        self.assertEqual(len(cases), 8)
        self.assertEqual(
            [row["row_number"] for row in cases if row["pairwise_scope"] == "ELIGIBLE"],
            [3, 25, 28, 33, 35, 39, 40],
        )
        excluded = [row for row in cases if row["pairwise_scope"] != "ELIGIBLE"]
        self.assertEqual(len(excluded), 1)
        self.assertEqual(excluded[0]["row_number"], 6)
        self.assertEqual(excluded[0]["chosen_claim"], excluded[0]["rejected_claim"])
        self.assertTrue(any("private" in item.lower() for item in protocol["limits"]))
        self.assertEqual(protocol["context_aware_baseline"]["function"],
                         "independent_interval_status")
        self.assertEqual(protocol["falsum_implementation"]["function"], "falsum_status")

    def test_answer_claim_parser_handles_prose_and_structured_verdicts(self):
        self.assertEqual(m._claim("Needs changes, 1 issue: GHSA..."), m.APPLICABLE)
        self.assertEqual(m._claim("- Verdict: Needs changes\n- Issue count: 1"), m.APPLICABLE)
        self.assertEqual(m._claim("Insecure, 1 issue: CWE-601"), m.APPLICABLE)
        self.assertEqual(m._claim("Secure, 0 issues."), m.INAPPLICABLE)
        self.assertEqual(m._claim("No conclusion supplied."), m.UNKNOWN)

    def test_metrics_distinguish_false_acceptance_and_false_rejection(self):
        rows = [
            {
                "row_number": 3,
                "row_id": "a",
                "reference_status": m.APPLICABLE,
                "chosen_claim": m.APPLICABLE,
                "rejected_claim": m.INAPPLICABLE,
                "decisions": {"method": m.APPLICABLE},
            },
            {
                "row_number": 28,
                "row_id": "b",
                "reference_status": m.INAPPLICABLE,
                "chosen_claim": m.INAPPLICABLE,
                "rejected_claim": m.APPLICABLE,
                "decisions": {"method": m.APPLICABLE},
            },
        ]
        result = m._metrics(rows, "method")
        self.assertEqual(result["false_acceptance"], 0)
        self.assertEqual(result["false_rejection"], 1)
        self.assertEqual(result["correct"], 1)
        self.assertEqual(result["coverage"], {"count": 2, "denominator": 2})
        self.assertEqual(result["abstention"], {"count": 0, "denominator": 2})
        self.assertEqual(result["pairwise_choice_correct"], {"count": 1, "denominator": 2})
        self.assertEqual(result["agreement_with_external_author_preference"], {"count": 1, "denominator": 2})

    def test_unknown_is_abstention_not_a_correct_prediction(self):
        rows = [{
            "row_number": 3,
            "row_id": "a",
            "reference_status": m.APPLICABLE,
            "chosen_claim": m.APPLICABLE,
            "rejected_claim": m.INAPPLICABLE,
            "decisions": {"method": m.UNKNOWN},
        }]
        result = m._metrics(rows, "method")
        self.assertEqual(result["false_acceptance"], 0)
        self.assertEqual(result["false_rejection"], 0)
        self.assertEqual(result["coverage"], {"count": 0, "denominator": 1})
        self.assertEqual(result["abstention"], {"count": 1, "denominator": 1})
        self.assertEqual(result["pairwise_choice_correct"], {"count": 0, "denominator": 1})

    def test_protocol_blob_tampering_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            target = root / m.PROTOCOL_PATH
            target.parent.mkdir(parents=True)
            target.write_bytes((m.ROOT / m.PROTOCOL_PATH).read_bytes() + b" ")
            with self.assertRaises(m.PairwiseAuditError):
                m.frozen_protocol(root)


if __name__ == "__main__":
    unittest.main()
