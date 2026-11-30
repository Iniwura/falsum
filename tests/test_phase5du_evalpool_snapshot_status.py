import unittest

from scripts.phase5du_evalpool_snapshot_status import parse_response


def payload(snapshot=None, active_snapshot=None):
    return {
        "intent_id": "SECURITY_REVIEW_GENERAL",
        "current_epoch": 83,
        "submitters": 11,
        "eligible_submitters": 11,
        "min_submitters": 3,
        "counts": [
            {"status": "eligible", "reason": None, "count": 1379},
            {"status": "rejected", "reason": "near_duplicate", "count": 44},
        ],
        "snapshot": snapshot,
        "active_snapshot": active_snapshot,
    }


def snapshot(version, activation_epoch=11):
    return {
        "corpus_version": version,
        "rows": 1379,
        "submitters": 11,
        "activation_epoch": activation_epoch,
    }


class Phase5DUEvalPoolStatusTests(unittest.TestCase):
    def test_missing_active_snapshot_is_not_treated_as_explicit_null(self):
        response = payload(snapshot("a" * 64))
        del response["active_snapshot"]
        with self.assertRaisesRegex(ValueError, "active_snapshot key missing"):
            parse_response(response, b"{}", 200, "2026-11-30T00:00:00+00:00")

    def test_missing_snapshot_is_not_treated_as_explicit_null(self):
        response = payload(active_snapshot=snapshot("a" * 64))
        del response["snapshot"]
        with self.assertRaisesRegex(ValueError, "snapshot key missing"):
            parse_response(response, b"{}", 200, "2026-11-30T00:00:00+00:00")

    def test_explicit_null_snapshots_are_valid_but_not_active(self):
        report = parse_response(
            payload(snapshot=None, active_snapshot=None),
            b"{}",
            200,
            "2026-11-30T00:00:00+00:00",
        )
        self.assertEqual(report["status"], "NO_ACTIVE_SNAPSHOT")
        self.assertIsNone(report["snapshot"])
        self.assertIsNone(report["active_snapshot"])
        self.assertFalse(report["per_row_usage_proven"])

    def test_latest_snapshot_waiting_for_activation_is_distinguished(self):
        report = parse_response(
            payload(
                snapshot("b" * 64, activation_epoch=84),
                active_snapshot=snapshot("a" * 64, activation_epoch=11),
            ),
            b"{}",
            200,
            "2026-11-30T00:00:00+00:00",
        )
        self.assertEqual(report["status"], "OLDER_SNAPSHOT_ACTIVE_LATEST_WAITING")
        self.assertFalse(report["latest_snapshot_is_active"])
        self.assertFalse(report["per_row_usage_proven"])

    def test_matching_effective_snapshot_is_global_only(self):
        report = parse_response(
            payload(snapshot("a" * 64), active_snapshot=snapshot("a" * 64)),
            b"{}",
            200,
            "2026-11-30T00:00:00+00:00",
        )
        self.assertEqual(report["status"], "ACTIVE_SNAPSHOT_CONFIRMED")
        self.assertTrue(report["latest_snapshot_is_active"])
        self.assertTrue(report["eligible_submitter_minimum_met"])
        self.assertFalse(report["per_row_usage_proven"])


if __name__ == "__main__":
    unittest.main()
