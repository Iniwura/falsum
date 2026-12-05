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
        result = run_integrated_lifecycle(self.evidence, now=(1796428801, 1796428802, 1796428803))
        self.assertEqual(len(result["cycles"]), 3)
        self.assertTrue(result["restart_recovered"])
        self.assertTrue(result["duplicate_review_reused"])
        self.assertEqual(result["additional_paid_posts"], 0)
        self.assertFalse(result["new_paid_request"])

    def test_preserves_capture_timestamp_and_separates_replay_clock_from_live_freshness(self):
        result = run_integrated_lifecycle(self.evidence)
        self.assertEqual(result["historical_capture"]["captured_at_utc"], "2026-12-05T00:00:00Z")
        self.assertEqual(result["historical_capture"]["timestamp_source"], "mission09-paid-execution-evidence.captured_at_utc")
        self.assertTrue(result["replay_clock"]["derived_from_historical_capture"])
        self.assertFalse(result["replay_clock"]["is_live_clock"])
        self.assertFalse(result["live_freshness_verification"]["verified"])
        self.assertEqual(result["cycles"][0]["historical_capture_at_utc"], "2026-12-05T00:00:00Z")

    def test_invalid_capture_timestamp_is_not_replaced_by_replay_clock(self):
        evidence = json.loads(json.dumps(self.evidence))
        evidence["captured_at_utc"] = "not-a-timestamp"
        with self.assertRaises(ValueError):
            run_integrated_lifecycle(evidence)

    def test_unverified_settlement_is_rejected_before_lifecycle(self):
        evidence = json.loads(json.dumps(self.evidence))
        evidence["settlement"]["verified"] = False
        with self.assertRaises(ValueError):
            run_integrated_lifecycle(evidence)


if __name__ == "__main__":
    unittest.main()
