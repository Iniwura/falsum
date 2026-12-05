"""Constructed listing input and mocked controls; no actual token audit."""
import hashlib
import json
import unittest
from unittest.mock import patch
from falsum import mission01_listing_preflight as m
from falsum import phase5au_solana_anchor_evidence as anchor

# Syntactic 32-byte public keys generated for fixtures, not real candidate accounts.
def b58(raw):
    n=int.from_bytes(raw,"big")
    out=""
    while n:
        n,r=divmod(n,58)
        out=m.ALPHABET[r]+out
    return "1"*(len(raw)-len(raw.lstrip(b"\0")))+out

def case(**kw):
    c={"network":"solana-mainnet","candidate_contract":b58(bytes([42])*32),
       "treasury_wallet":b58(bytes([43])*32),"ecosystem":"crates.io",
       "package":"anchor-lang","declared_version":"1.0.1","reference":anchor.ADVISORY}
    c.update(kw)
    return c

def encode(v):return json.dumps(v).encode()

class ListingTests(unittest.TestCase):
    def setUp(self):
        self.source=dict(original_git_sources_verified=3,original_test_definitions_verified=4,
                         source_bound_matches=12,sources=anchor.protocol()["sources"])
    def run_case(self,**kw):
        with patch.object(anchor,"audit",return_value=self.source):
            return m.preflight(encode(case(**kw)))
    def test_affected_declaration_rejects_only_preflight(self):
        r=self.run_case()["memo"]
        self.assertEqual(r["decision"],"REJECT_DECLARED_DEPENDENCY_PRECHECK")
        self.assertEqual(r["dependency_applicability"],"APPLICABLE")
        self.assertFalse(r["deployed_inventory_authenticated"])
        self.assertFalse(r["listing_authorized"])
    def test_outside_interval_never_lists(self):
        r=self.run_case(declared_version="1.0.2")["memo"]
        self.assertEqual(r["decision"],"REVIEW")
        self.assertEqual(r["dependency_applicability"],"INAPPLICABLE")
        self.assertEqual(r["unresolved_domains"],list(m.UNRESOLVED))
    def test_bad_addresses_and_scope_no_source_fetch(self):
        for kw in [{"candidate_contract":"0"*32},{"candidate_contract":"1"*31},
                   {"candidate_contract":"1"*33},{"treasury_wallet":case()["candidate_contract"]},
                   {"network":"wrong"},{"reference":"unknown"},{"package":"wrong"},
                   {"declared_version":"1.0.2-rc.1"},{"declared_version":None}]:
            with patch.object(anchor,"audit") as audit:
                r=m.preflight(encode(case(**kw)))["memo"]
                self.assertEqual(r["decision"],"REVIEW")
                self.assertFalse(r["source_authenticated"])
                audit.assert_not_called()
    def test_missing_conflicting_or_extra_input(self):
        c=case();del c["treasury_wallet"]
        duplicate=encode(case())[:-1]+b',"declared_version":"1.0.2"}'
        for raw in [encode(c),duplicate,encode(case(source_authenticated=True)),b'{"x":NaN}',b' '*8193]:
            r=m.preflight(raw)["memo"]
            self.assertFalse(r["source_authenticated"])
            self.assertEqual(r["decision"],"REVIEW")
    def test_tampered_and_unavailable_sources_hold(self):
        def unavailable(_):raise OSError("unavailable")
        for fetch in [lambda _:b"tampered",unavailable]:
            r=m.preflight(encode(case()),fetch=fetch)["memo"]
            self.assertEqual(r["reason"],"PINNED_SOURCE_UNAVAILABLE_OR_INVALID")
            self.assertEqual(r["decision"],"REVIEW")
            self.assertFalse(r["source_authenticated"])
    def test_incomplete_source_audit_holds(self):
        self.source["original_git_sources_verified"]=2
        r=self.run_case()["memo"]
        self.assertFalse(r["source_authenticated"])
        self.assertEqual(r["decision"],"REVIEW")
    def test_digest_repeat_and_input_substitution(self):
        r=self.run_case()
        self.assertEqual(r,self.run_case())
        self.assertEqual(r["memo_sha256"],hashlib.sha256(m.canonical_bytes(r["memo"])).hexdigest())
        self.assertNotEqual(r["memo_sha256"],self.run_case(treasury_wallet=b58(bytes([44])*32))["memo_sha256"])
        self.assertFalse(r["signature_verified"])
        self.assertFalse(r["external_digest_anchor_verified"])
    def test_cost_and_safety_limits(self):
        for version in ["1.0.1","1.0.2"]:
            r=self.run_case(declared_version=version)["memo"]
            for key in ["listing_authorized","payment_authorized","automatic_action_authorized",
                        "security_clearance","mission_complete","treasury_verified",
                        "contract_exists_verified","sanctions_screened","token_supply_verified"]:
                self.assertIs(r[key],False)
            self.assertEqual(r["new_paid_requests"],0)
            self.assertEqual(r["additional_test_usdc_micro"],"0")
            self.assertIsNone(r["total_due_diligence_cost"])
            self.assertIsNone(r["listing_specific_paid_receipt"])
