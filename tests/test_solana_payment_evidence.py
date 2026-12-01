from copy import deepcopy
import unittest
from unittest.mock import patch
from falsum import solana_payment_evidence as m

SRC="1"*31+"2"
DST="1"*31+"3"
PAYER="1"*31+"4"
OTHER="1"*31+"5"
SIG="1"*63+"2"
BLOCK="1"*31+"6"

def fixture():
    return {"slot":12345,"version":"legacy","transaction":{
        "signatures":[SIG],"message":{"recentBlockhash":BLOCK,
        "accountKeys":[{"pubkey":SRC,"signer":True,"writable":True},{"pubkey":DST,"signer":False,"writable":True},
                       {"pubkey":m.SYSTEM,"signer":False,"writable":False}],
        "instructions":[{"programId":m.SYSTEM,"parsed":{"type":"transfer",
                         "info":{"source":SRC,"destination":DST,"lamports":1000000}}}]}},
        "meta":{"err":None,"fee":5000,"innerInstructions":[],"preTokenBalances":[],"postTokenBalances":[],
                "preBalances":[2000000,100000,1],"postBalances":[995000,1100000,1]}}

def claim():
    return {"genesis_hash":m.GENESIS,"signature":SIG,"slot":12345,"source":SRC,"destination":DST,"lamports":1000000}

class NativePaymentTests(unittest.TestCase):
    def test_exact_evidence_does_not_authorize_release(self):
        obs=m.observation(fixture(),SIG,m.GENESIS)
        result=m.compare(claim(),{u:obs for u in m.RPC_SOURCES})
        self.assertEqual(result["decision"],"MATCHED_TRANSFER_EVIDENCE")
        self.assertFalse(result["payment_release_authorized"])
        self.assertFalse(result["replay_prevention_performed"])
        self.assertFalse(result["invoice_ownership_verified"])
        self.assertFalse(result["security_clearance"])

    def test_wrong_amount_recipient_sender_slot_and_signature(self):
        obs=m.observation(fixture(),SIG,m.GENESIS)
        for k,v in [("lamports",1000001),("destination",OTHER),("source",OTHER),("slot",12346),("signature","1"*63+"3")]:
            with self.subTest(k=k):
                c=claim();c[k]=v
                result=m.compare(c,{u:obs for u in m.RPC_SOURCES})
                self.assertEqual(result["decision"],"REJECT_CLAIM_MISMATCH")
                self.assertEqual(result["reason"],k)
                self.assertFalse(result["payment_release_authorized"])

    def test_wrong_cluster_bad_uint_and_unexpected_fields_hold(self):
        for k,v in [("genesis_hash","devnet"),("lamports",True),("lamports",0),("lamports",2**64),("extra","data")]:
            c=claim();c[k]=v
            self.assertEqual(m.compare(c,{})["decision"],"HOLD_UNVERIFIED")

    def test_missing_or_disagreeing_observations_hold(self):
        obs=m.observation(fixture(),SIG,m.GENESIS)
        altered={**obs,"fee_lamports":5001}
        a,b=m.RPC_SOURCES
        for inputs in ({a:obs},{a:obs,b:altered},{}):
            self.assertEqual(m.compare(claim(),inputs)["decision"],"HOLD_UNVERIFIED")

    def test_unreconciled_balance_holds(self):
        tx=fixture();tx["meta"]["postBalances"][1]+=1
        with self.assertRaises(m.EvidenceError):m.observation(tx,SIG,m.GENESIS)

    def test_failed_missing_metadata_wrong_genesis_signature(self):
        for kind in ("failed","missing","genesis","signature"):
            tx=fixture();gen=m.GENESIS;sig=SIG
            if kind=="failed":tx["meta"]["err"]={"InstructionError":[0,"Custom"]}
            if kind=="missing":del tx["meta"]["err"]
            if kind=="genesis":gen="other"
            if kind=="signature":sig="1"*63+"3"
            with self.subTest(kind=kind),self.assertRaises(m.EvidenceError):m.observation(tx,sig,gen)

    def test_extra_instruction_or_missing_inner_recording_holds(self):
        for kind in ("second_transfer","inner_missing","inner_nonempty","token_balances","unparsed"):
            tx=fixture()
            if kind=="second_transfer":tx["transaction"]["message"]["instructions"].append(deepcopy(tx["transaction"]["message"]["instructions"][0]))
            if kind=="inner_missing":tx["meta"]["innerInstructions"]=None
            if kind=="inner_nonempty":tx["meta"]["innerInstructions"]=[{"index":0,"instructions":[]}]
            if kind=="token_balances":tx["meta"]["postTokenBalances"]=[{"accountIndex":1}]
            if kind=="unparsed":tx["transaction"]["message"]["instructions"][0].pop("parsed")
            with self.subTest(kind=kind),self.assertRaises(m.EvidenceError):m.observation(tx,SIG,m.GENESIS)

    def test_compute_budget_instruction_permitted(self):
        tx=fixture()
        tx["transaction"]["message"]["instructions"].insert(0,{"programId":m.COMPUTE,"accounts":[],"data":"test"})
        self.assertEqual(m.observation(tx,SIG,m.GENESIS)["lamports"],1000000)

    def test_status_not_finalized_holds(self):
        with patch.object(m,"rpc",side_effect=[m.GENESIS,{"value":[{"slot":12345,"err":None,"confirmationStatus":"confirmed"}]}]):
            with self.assertRaises(m.EvidenceError):m.fetch_observation(m.RPC_SOURCES[0],SIG)

    def test_live_fetch_requests_two_sources(self):
        obs=m.observation(fixture(),SIG,m.GENESIS)
        with patch.object(m,"fetch_observation",return_value=obs) as fetch:
            result=m.verify_live(claim())
        self.assertEqual(fetch.call_count,2)
        self.assertTrue(result["public_rpc_fetch_performed"])
        self.assertEqual(result["decision"],"MATCHED_TRANSFER_EVIDENCE")

    def test_rpc_error_is_not_payment_confirmation(self):
        with patch.object(m,"fetch_observation",side_effect=OSError("unavailable")):
            self.assertEqual(m.verify_live(claim())["decision"],"HOLD_UNVERIFIED")

if __name__=="__main__":unittest.main()
