import json
import unittest
from pathlib import Path

from falsum.mission09_lifecycle import run_integrated_lifecycle


ROOT = Path(__file__).resolve().parents[1]


class Mission09LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.evidence = json.loads((ROOT / "evidence/mission09-paid-execution-2026-12-05.json").read_text(encoding="utf-8"))

    def test_selects_verifies_and_escalates_existing_paid_task(self):
        result = run_integrated_lifecycle(self.evidence)
        self.assertEqual(result["task_selection"]["selected"], "mission09-rack-3-2-5")
        self.assertEqual(result["verification"]["decision"], "HOLD_SCHEMA_INCOMPLETE")
        self.assertTrue(result["operator_review"]["required"])
        self.assertFalse(result["budget_gate"]["payment_authorized"])

    def test_restart_reuses_review_without_duplicate_purchase(self):
        result = run_integrated_lifecycle(self.evidence, now=(1_735_000_001, 1_735_000_002, 1_735_000_003))
        self.assertEqual(len(result["cycles"]), 3)
        self.assertTrue(result["restart_recovered"])
        self.assertTrue(result["duplicate_review_reused"])
        self.assertEqual(result["additional_paid_posts"], 0)
        self.assertFalse(result["new_paid_request"])

    def test_unverified_settlement_is_rejected_before_lifecycle(self):
        evidence = json.loads(json.dumps(self.evidence))
        evidence["settlement"]["verified"] = False
        with self.assertRaises(ValueError):
            run_integrated_lifecycle(evidence)


if __name__ == "__main__":
    unittest.main()
