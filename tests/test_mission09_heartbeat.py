"""Constructed local runtime controls; no live provider or payment."""
import hashlib
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from falsum.mission09_heartbeat import init_state,tick

def packet():
    return json.dumps({"intent":"SECURITY_REVIEW_GENERAL","target":{"ecosystem":"npm","package":"axios","version":"1.5.0"},
      "references":["GHSA-wf5p-g6vw-rhxx"],"response":{"verdict":"Secure","vulnerability_count":0,"issues":[],"summary":"Constructed review fixture only."}}).encode()
def manifest(raw,**kw):
    m={"task_id":"review-1","packet_sha256":hashlib.sha256(raw).hexdigest(),
       "captured_at_epoch":1000,"ttl_seconds":60,"budget_micro":10000,"quote_micro":10000,"purchase_state":"NOT_ATTEMPTED"}
    m.update(kw)
    return json.dumps(m).encode()
class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:",isolation_level=None)
        init_state(self.db)
        self.raw=packet()
    def tearDown(self): self.db.close()
    def run_tick(self,now=1001,**kw):return tick(self.db,manifest(self.raw,**kw),self.raw,now)
    def test_conflicting_source_flags_and_no_payment(self):
        r=self.run_tick()
        self.assertEqual(r["decision"],"FLAG_FOR_REVIEW")
        self.assertFalse(r["payment_authorized"])
        self.assertFalse(r["provider_freshness_verified"])
    def test_duplicate_review_and_expiration(self):
        self.run_tick()
        with patch("falsum.mission09_heartbeat.assess_packet",side_effect=AssertionError("duplicate")):
            self.assertTrue(self.run_tick(now=1002)["review_reused"])
            self.assertEqual(self.run_tick(now=1060)["decision"],"HOLD_STALE_PACKET")
    def test_state_persists_across_connections(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"state.db"
            db=sqlite3.connect(p,isolation_level=None);init_state(db)
            tick(db,manifest(self.raw),self.raw,1001);db.close()
            db=sqlite3.connect(p,isolation_level=None);init_state(db)
            self.assertTrue(tick(db,manifest(self.raw),self.raw,1002)["review_reused"])
            db.close()
    def test_future_stale_and_timestamp_rebind(self):
        self.assertEqual(self.run_tick(now=999)["decision"],"HOLD_FUTURE_TIMESTAMP")
        self.assertEqual(self.run_tick(now=1060)["decision"],"HOLD_STALE_PACKET")
        self.assertEqual(self.run_tick(now=1061,captured_at_epoch=1061,task_id="new")["decision"],"HOLD_TIMESTAMP_REBIND")
    def test_digest_and_malformed_manifest(self):
        self.assertEqual(tick(self.db,manifest(self.raw),b"changed",1001)["decision"],"HOLD_PACKET_MISSING_OR_DIGEST_MISMATCH")
        self.assertEqual(self.run_tick(ttl_seconds=True)["decision"],"HOLD_INVALID_INPUT_OR_STATE")
    def test_no_budget_and_no_authorization(self):
        r=self.run_tick(budget_micro=0)
        self.assertEqual(r["procurement"],"HOLD_INSUFFICIENT_BUDGET")
        self.assertFalse(r["new_paid_request"])
    def test_failed_unknown_no_review(self):
        for state in ("FAILED","UNKNOWN"):
            r=self.run_tick(purchase_state=state,task_id=state)
            self.assertEqual(r["decision"],"HOLD_PAYMENT_FAILED_OR_UNKNOWN")
    def test_clock_regression_and_changed_policy(self):
        self.run_tick(now=1005)
        self.assertEqual(self.run_tick(now=1004)["decision"],"HOLD_STATE_OR_POLICY_MISMATCH")
        self.assertEqual(self.run_tick(now=1006,ttl_seconds=120)["decision"],"HOLD_STATE_OR_POLICY_MISMATCH")
    def test_inconclusive_never_clear(self):
        p=json.loads(self.raw);p["references"]=[]
        p["target"]={"ecosystem":"RubyGems","package":"rack","version":"3.2.5"}
        raw=json.dumps(p).encode()
        r=tick(self.db,manifest(raw),raw,1001)
        self.assertEqual(r["decision"],"REVIEW_REQUIRED")
        self.assertFalse(r["security_clearance"])
    def test_corrupt_state_fails_closed(self):
        self.db.execute("DROP TABLE reviews")
        self.assertEqual(self.run_tick()["decision"],"HOLD_INVALID_INPUT_OR_STATE")
