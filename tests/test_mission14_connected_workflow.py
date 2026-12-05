import json
import unittest
from pathlib import Path

from falsum.mission14_connected_workflow import load_authorized_target, run_connected_workflow


ROOT = Path(__file__).resolve().parents[1]


class Mission14ConnectedWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.evidence = json.loads((ROOT / "evidence/mission14-paid-result-2026-12-04.json").read_text(encoding="utf-8"))
        self.target = load_authorized_target(ROOT / "data/mission14-authorized-target.json")

    def test_connects_paid_evidence_authorized_triage_and_reward_simulation(self):
        result = run_connected_workflow(self.evidence, self.target)
        self.assertTrue(result["connected"])
        self.assertTrue(result["purchased_evidence"]["settlement_verified"])
        self.assertTrue(result["authorized_target_triage"]["authorization_verified"])
        self.assertEqual(result["authorized_target_triage"]["triage_decision"], "REVIEW_TARGET_DUE_TO_KEV")
        self.assertEqual(result["simulated_reward"]["decision"], "HOLD_NO_PAYOUT_CAPTURE_INCOMPLETE")
        self.assertFalse(result["simulated_reward"]["payout_authorized"])

    def test_target_substitution_and_capture_upgrade_fail_closed(self):
        wrong = dict(self.target, cve_id="CVE-2020-0001")
        with self.assertRaises(ValueError):
            run_connected_workflow(self.evidence, wrong)
        altered = json.loads(json.dumps(self.evidence))
        altered["status"] = "PAID_CAPTURE_COMPLETE"
        with self.assertRaises(ValueError):
            run_connected_workflow(altered, self.target)


if __name__ == "__main__":
    unittest.main()
