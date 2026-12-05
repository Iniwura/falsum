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
        self.assertTrue(result["target_applicability"]["applicable"])
        self.assertTrue(result["authorized_target_triage"]["applicability_verified"])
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

    def test_reward_holds_when_target_is_not_applicable(self):
        target = json.loads(json.dumps(self.target))
        target["asset"]["firmware_version"] = "4.0"
        result = run_connected_workflow(self.evidence, target)
        self.assertFalse(result["target_applicability"]["applicable"])
        self.assertEqual(result["authorized_target_triage"]["triage_decision"], "HOLD_TARGET_TRIAGE")
        self.assertEqual(result["simulated_reward"]["decision"], "HOLD_TARGET_NOT_APPLICABLE")
        self.assertFalse(result["simulated_reward"]["finding_validated"])

    def test_reward_holds_when_authoritative_severity_is_not_validated(self):
        evidence = json.loads(json.dumps(self.evidence))
        evidence["paid_response"]["score"] = 9.9
        result = run_connected_workflow(evidence, self.target)
        self.assertTrue(result["target_applicability"]["applicable"])
        self.assertFalse(result["severity_evaluation"]["score_verified"])
        self.assertEqual(result["simulated_reward"]["decision"], "HOLD_FINDING_NOT_VALIDATED")


if __name__ == "__main__":
    unittest.main()
