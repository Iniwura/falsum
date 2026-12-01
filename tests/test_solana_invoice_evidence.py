from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sqlite3
from contextlib import closing
import tempfile
import unittest
from unittest.mock import patch
from falsum import solana_invoice_evidence as m
from falsum.solana_payment_evidence import GENESIS

def claim():
    return {"genesis_hash":GENESIS,"signature":"1"*63+"2","slot":12345,
            "source":"1"*31+"2","destination":"1"*31+"3","lamports":295000}

def matched(c):
    return {"decision":"MATCHED_TRANSFER_EVIDENCE","public_rpc_fetch_performed":True,
            "two_observations_match":True,"observed":dict(c)}

class InvoiceEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db=Path(self.tmp.name)/"trusted.sqlite3"

    def assert_safe(self,r,decision,new=False):
        self.assertEqual(r["decision"],decision)
        self.assertEqual(r["new_binding_recorded"],new)
        self.assertTrue(r["review_required"])
        for k in ("payment_release_authorized","security_clearance","invoice_ownership_verified","automated_action_allowed"):
            self.assertFalse(r[k])

    @patch.object(m,"verify_live",side_effect=matched)
    def test_persistent_idempotence_and_reuse(self,verify):
        c=claim()
        self.assert_safe(m.bind_for_review(self.db,"invoice-A",c),"RECORDED_FOR_REVIEW",True)
        self.assert_safe(m.bind_for_review(self.db,"invoice-A",c),"ALREADY_RECORDED_FOR_REVIEW")
        self.assert_safe(m.bind_for_review(self.db,"invoice-B",c),"REJECT_TRANSACTION_REUSE")
        self.assertEqual(verify.call_count,3)
        with closing(sqlite3.connect(self.db)) as con:
            self.assertEqual(con.execute("SELECT COUNT(*) FROM payment_review_v1").fetchone()[0],1)
            self.assertNotEqual(con.execute("SELECT invoice_hash FROM payment_review_v1").fetchone()[0],"invoice-A")

    @patch.object(m,"verify_live",side_effect=matched)
    def test_invoice_cannot_be_rebound(self,verify):
        c=claim()
        m.bind_for_review(self.db,"A",c)
        c["signature"]="1"*63+"3"
        self.assert_safe(m.bind_for_review(self.db,"A",c),"REJECT_INVOICE_REBIND")

    @patch.object(m,"verify_live",side_effect=matched)
    def test_concurrent_reuse_exactly_one_binding(self,verify):
        c=claim()
        with ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(lambda i:m.bind_for_review(self.db,i,c),["A","B"]))
        self.assertEqual({r["decision"] for r in results},{"RECORDED_FOR_REVIEW","REJECT_TRANSACTION_REUSE"})
        self.assertEqual(sum(r["new_binding_recorded"] for r in results),1)

    @patch.object(m,"verify_live",return_value={"decision":"HOLD_UNVERIFIED"})
    def test_missing_source_does_not_create_database(self,verify):
        self.assert_safe(m.bind_for_review(self.db,"A",claim()),"HOLD_UNVERIFIED")
        self.assertFalse(self.db.exists())

    @patch.object(m,"verify_live",return_value={"decision":"REJECT_CLAIM_MISMATCH","public_rpc_fetch_performed":True,"two_observations_match":True})
    def test_mismatch_never_creates_database(self,verify):
        self.assert_safe(m.bind_for_review(self.db,"A",claim()),"REJECT_CLAIM_MISMATCH")
        self.assertFalse(self.db.exists())

    @patch.object(m,"verify_live",side_effect=matched)
    def test_storage_failure_holds(self,verify):
        self.db.mkdir()
        self.assert_safe(m.bind_for_review(self.db,"A",claim()),"HOLD_UNVERIFIED")

    @patch.object(m,"verify_live",side_effect=matched)
    def test_malformed_invoice_prevents_fetch(self,verify):
        self.assert_safe(m.bind_for_review(self.db,"bad\nid",claim()),"HOLD_UNVERIFIED")
        verify.assert_not_called()

    def test_unauthenticated_observation_holds(self):
        c=claim()
        with patch.object(m,"verify_live",return_value={"decision":"MATCHED_TRANSFER_EVIDENCE","observed":c}):
            self.assert_safe(m.bind_for_review(self.db,"A",c),"HOLD_UNVERIFIED")
        self.assertFalse(self.db.exists())

if __name__=="__main__":unittest.main()
