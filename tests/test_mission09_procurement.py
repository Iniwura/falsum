import hashlib
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from falsum.mission09_heartbeat import claim_procurement, init_state


def fixture(budget=10000, captured=1000, ttl=300):
    packet = json.dumps({
        "intent": "SECURITY_REVIEW_GENERAL",
        "target": {"ecosystem": "RubyGems", "package": "rack", "version": "3.2.5"},
        "references": ["GHSA-example-example-example"],
        "response": {"verdict": "Needs changes", "vulnerability_count": 1,
                      "issues": ["GHSA-example-example-example"], "summary": "fixture"},
    }, separators=(",", ":")).encode()
    manifest = json.dumps({
        "task_id": "mission09-rack-3-2-5",
        "packet_sha256": hashlib.sha256(packet).hexdigest(),
        "captured_at_epoch": captured, "ttl_seconds": ttl,
        "budget_micro": budget, "quote_micro": 10000,
        "purchase_state": "NOT_ATTEMPTED",
    }, separators=(",", ":")).encode()
    return manifest, packet


class ProcurementClaimTests(unittest.TestCase):
    def test_claim_is_single_and_survives_restart(self):
        manifest, packet = fixture()
        with tempfile.TemporaryDirectory() as directory:
            state = Path(directory) / "state.db"
            first_db = sqlite3.connect(state, isolation_level=None)
            init_state(first_db)
            first = claim_procurement(first_db, manifest, packet, 1001, 10000)
            first_db.close()
            self.assertTrue(first["claimed"])

            second_db = sqlite3.connect(state, isolation_level=None)
            init_state(second_db)
            second = claim_procurement(second_db, manifest, packet, 1002, 10000)
            second_db.close()
            self.assertFalse(second["claimed"])
            self.assertEqual(second["decision"], "DUPLICATE_PURCHASE_PREVENTED")

            check_db = sqlite3.connect(state)
            self.assertEqual(check_db.execute("SELECT attempts,payment_state FROM procurement").fetchone(),
                             (1, "CLAIMED"))
            check_db.close()

            expired_db = sqlite3.connect(state, isolation_level=None)
            expired = claim_procurement(expired_db, manifest, packet, 5000, 10000)
            expired_db.close()
            self.assertEqual(expired["decision"], "DUPLICATE_PURCHASE_PREVENTED")

    def test_budget_and_freshness_hold_before_claim(self):
        for budget, now, expected in ((0, 1001, "HOLD_INSUFFICIENT_BUDGET"),
                                      (10000, 1300, "HOLD_STALE_PACKET"),
                                      (10000, 999, "HOLD_FUTURE_TIMESTAMP")):
            manifest, packet = fixture(budget=budget)
            db = sqlite3.connect(":memory:", isolation_level=None)
            init_state(db)
            result = claim_procurement(db, manifest, packet, now, 10000)
            self.assertFalse(result["claimed"])
            self.assertEqual(result["decision"], expected)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM procurement").fetchone()[0], 0)
            db.close()


if __name__ == "__main__":
    unittest.main()
