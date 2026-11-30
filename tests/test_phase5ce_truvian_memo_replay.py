import unittest

from falsum.phase5ce_truvian_memo_replay import (
    ReplayError, assess_truvian_fields, canonical_json, memo_digest,
    load_protocol, parse_json, replay, replay_one, truvian_security_decision, verify_memo,
)

WETH = "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2"


def memo_fixture(fields, findings=None, purchase_ok=None, memo_id="B4k2AxbY"):
    memo = {
        "version": "truvian-shield-memo/1",
        "kind": "token-preflight",
        "createdAt": "2026-11-21T08:19:35.000Z",
        "input": {"mode": "trade", "chain": "ethereum", "token": WETH,
                  "pool": None, "tradeUsd": 1000, "issuer": None, "treasury": None},
        "chainReads": {"symbol": "WETH", "name": "Wrapped Ether", "address": WETH},
        "purchases": [{
            "key": "security", "intent": "SECURITY_REVIEW_GENERAL", "params": {"token": WETH},
            "ok": fields is not None if purchase_ok is None else purchase_ok,
            "fields": fields, "fieldStatus": {},
            "minerId": "9002", "minerName": "Fixture miner", "costUsd": 0.01,
            "signalHash": "0x" + "1" * 64, "receipt": {
                "hash": "0x" + "2" * 64, "rail": "escrow", "payer": "0x" + "3" * 40,
                "miner": "3858", "amountUsd": 0.01, "epochId": 30, "settlement": "epoch"
            }
        }],
        "findings": findings or [],
        "decision": "HOLD",
    }
    digest = memo_digest(memo)
    return {
        "id": memo_id, "memo": memo, "sha256": digest,
        "message": f"Truvian Shield memo sha256:{digest}",
        "signature": "0x" + "4" * 130, "signer": "0x" + "5" * 40,
    }


class CanonicalMemoTests(unittest.TestCase):
    def test_canonical_json_matches_javascript_number_rendering(self):
        self.assertEqual(canonical_json({"z": 1.0, "a": [1e-6, 1e-7, -0.0]}),
                         '{"a":[0.000001,1e-7,0],"z":1}')
        self.assertEqual(canonical_json({"b": True, "a": None}), '{"a":null,"b":true}')

    def test_duplicate_keys_and_non_finite_numbers_are_rejected(self):
        with self.assertRaises(ReplayError):
            parse_json(b'{"memo":1,"memo":2}')
        with self.assertRaises(ReplayError):
            parse_json(b'{"value":NaN}')

    def test_local_digest_mismatch_is_rejected_before_remote_verification(self):
        envelope = memo_fixture({"verdict": "Secure", "vulnerability_count": 0,
                                 "issues": [], "summary": "WETH at " + WETH})
        envelope["sha256"] = "0" * 64
        with self.assertRaises(ReplayError):
            verify_memo(envelope, verifier=lambda *_: self.fail("must not call verifier"))


class TargetBoundAssessmentTests(unittest.TestCase):
    def test_generic_secure_answer_is_not_target_bound(self):
        fields = {"verdict": "Secure", "vulnerability_count": 0, "issues": [],
                  "summary": "Secure. No issues identified."}
        result = assess_truvian_fields(fields, {"token": WETH}, {"symbol": "WETH", "name": "Wrapped Ether"})
        self.assertEqual(result["decision"], "REVIEW")
        self.assertIn("TARGET_NOT_IDENTIFIED", result["reasons"])

    def test_target_address_or_symbol_binds_a_secure_response(self):
        for summary in (f"Reviewed {WETH}; no issues identified.",
                        "WETH has no reported security issues."):
            fields = {"verdict": "Secure", "vulnerability_count": 0, "issues": [], "summary": summary}
            result = assess_truvian_fields(fields, {"token": WETH}, {"symbol": "WETH", "name": "Wrapped Ether"})
            self.assertEqual(result["decision"], "CLEAN_CANDIDATE")
            self.assertFalse(result["security_clearance"])

    def test_complete_target_bound_clean_scan_can_be_a_scan_candidate(self):
        fields = {
            "verdict": None, "vulnerability_count": None, "issues": [],
            "summary": f"Wrapped Ether (WETH) at {WETH}: honeypot: no; buy tax 0%, sell tax 0%; top 10 holders own 22.5%.",
        }
        result = assess_truvian_fields(fields, {"token": WETH}, {"symbol": "WETH", "name": "Wrapped Ether"})
        self.assertEqual(result["decision"], "SCAN_CANDIDATE")
        self.assertIn("COMPLETE_TARGET_BOUND_CLEAN_SCAN_FACTS", result["reasons"])

    def test_complete_scan_facts_without_asset_identity_remain_review(self):
        fields = {
            "verdict": None, "vulnerability_count": None, "issues": [],
            "summary": "Honeypot: no; buy tax 0%, sell tax 0%; top 10 holders own 22.5%.",
        }
        result = assess_truvian_fields(fields, {"token": WETH}, {"symbol": "WETH", "name": "Wrapped Ether"})
        self.assertEqual(result["decision"], "REVIEW")
        self.assertIsNone(result["target_basis"])
        self.assertNotEqual(result["decision"], "SCAN_CANDIDATE")

    def test_unknown_honeypot_or_high_concentration_requires_review(self):
        for summary in (
            f"WETH at {WETH}: honeypot: not determined; buy tax 0%, sell tax 0%; top 10 holders own 20%.",
            f"WETH at {WETH}: honeypot: no; buy tax 0%, sell tax 0%; top 10 holders own 58.2%.",
        ):
            fields = {"verdict": None, "vulnerability_count": None, "issues": [], "summary": summary}
            result = assess_truvian_fields(fields, {"token": WETH}, {"symbol": "WETH", "name": "Wrapped Ether"})
            self.assertEqual(result["decision"], "REVIEW")

    def test_honeypot_or_extreme_tax_blocks(self):
        for summary in (
            f"WETH at {WETH}: honeypot: yes; buy tax 0%, sell tax 0%; top 10 holders own 20%.",
            f"WETH at {WETH}: honeypot: no; buy tax 50%, sell tax 0%; top 10 holders own 20%.",
        ):
            fields = {"verdict": None, "vulnerability_count": None, "issues": [], "summary": summary}
            result = assess_truvian_fields(fields, {"token": WETH}, {"symbol": "WETH", "name": "Wrapped Ether"})
            self.assertEqual(result["decision"], "FLAG")

    def test_insufficient_data_is_not_evidence_even_with_secure_zero_count(self):
        fields = {
            "verdict": "Secure", "vulnerability_count": 0, "issues": [],
            "summary": f"WETH at {WETH}: Insufficient data to assess this contract.",
        }
        result = assess_truvian_fields(fields, {"token": WETH}, {"symbol": "WETH", "name": "Wrapped Ether"})
        self.assertEqual(result["decision"], "REVIEW")
        self.assertIn("PROVIDER_SAYS_NOT_EXAMINED", result["reasons"])

    def test_request_only_query_phrase_in_issues_is_not_examination(self):
        fields = {
            "verdict": "Secure", "vulnerability_count": 0,
            "issues": [
                "The input is merely a token contract address query with no executable code, configuration, or data handling to assess."
            ],
            "summary": f"WETH at {WETH}: no issues identified.",
        }
        result = assess_truvian_fields(fields, {"token": WETH}, {"symbol": "WETH", "name": "Wrapped Ether"})
        self.assertEqual(result["decision"], "REVIEW")
        self.assertIn("PROVIDER_SAYS_NOT_EXAMINED", result["reasons"])

    def test_ordinary_owner_address_language_is_not_a_no_examination_match(self):
        fields = {
            "verdict": "Secure", "vulnerability_count": 0, "issues": [],
            "summary": f"WETH at {WETH}: only the owner address can pause; no issues identified.",
        }
        result = assess_truvian_fields(fields, {"token": WETH}, {"symbol": "WETH", "name": "Wrapped Ether"})
        self.assertEqual(result["decision"], "CLEAN_CANDIDATE")
        self.assertNotIn("PROVIDER_SAYS_NOT_EXAMINED", result["reasons"])

    def test_blocking_verdict_is_not_downgraded_by_no_examination_text(self):
        fields = {
            "verdict": "Insecure", "vulnerability_count": 1, "issues": [],
            "summary": f"WETH at {WETH}: Insufficient data.",
        }
        result = assess_truvian_fields(fields, {"token": WETH}, {"symbol": "WETH", "name": "Wrapped Ether"})
        self.assertEqual(result["decision"], "FLAG")
        self.assertIn("NEGATIVE_VERDICT", result["reasons"])

    def test_needs_changes_is_review_not_flag(self):
        fields = {
            "verdict": "Needs changes", "vulnerability_count": 1,
            "issues": ["The proxy owner can replace implementation code."],
            "summary": f"WETH at {WETH}: Needs changes before approval.",
        }
        result = assess_truvian_fields(fields, {"token": WETH}, {"symbol": "WETH", "name": "Wrapped Ether"})
        self.assertEqual(result["decision"], "REVIEW")
        self.assertIn("VERDICT_NEEDS_CHANGES", result["reasons"])

    def test_needs_changes_keeps_independent_blocking_scan_fact(self):
        fields = {
            "verdict": "Needs changes", "vulnerability_count": 1, "issues": [],
            "summary": f"WETH at {WETH}: honeypot: yes; buy tax 0%, sell tax 0%; top 10 holders own 20%.",
        }
        result = assess_truvian_fields(fields, {"token": WETH}, {"symbol": "WETH", "name": "Wrapped Ether"})
        self.assertEqual(result["decision"], "FLAG")
        self.assertIn("SCAN_FACT_BLOCK_HONEYPOT", result["reasons"])

    def test_needs_changes_keeps_independent_blocking_issue(self):
        fields = {
            "verdict": "Needs changes", "vulnerability_count": 1,
            "issues": ["The contract owner can blacklist any holder."],
            "summary": f"WETH at {WETH}: review required.",
        }
        result = assess_truvian_fields(fields, {"token": WETH}, {"symbol": "WETH", "name": "Wrapped Ether"})
        self.assertEqual(result["decision"], "FLAG")
        self.assertIn("ISSUE_BLOCK", result["reasons"])

    def test_existing_issue_and_missing_code_still_require_review(self):
        fields = {"verdict": "Secure", "vulnerability_count": 0,
                  "issues": ["it is an upgradeable proxy, so its code can be replaced"],
                  "summary": "No code, configuration, or system description was provided to evaluate."}
        result = assess_truvian_fields(fields, {"token": WETH}, {"symbol": "WETH", "name": "Wrapped Ether"})
        self.assertEqual(result["decision"], "REVIEW")
        self.assertIn("EXPLICIT_NO_CODE_EVIDENCE", result["reasons"])


class TruvianDispositionTests(unittest.TestCase):
    def test_security_findings_map_only_the_security_family(self):
        decision, selected = truvian_security_decision([
            {"rule": "security.not_examined", "severity": "review", "evidence": ["security"]},
            {"rule": "supply.agrees", "severity": "pass", "evidence": ["supply"]},
        ])
        self.assertEqual(decision, "REVIEW")
        self.assertEqual(len(selected), 1)

    def test_security_scan_pass_is_distinct_from_secure_verdict(self):
        self.assertEqual(truvian_security_decision([
            {"rule": "security.scan_clean", "severity": "pass", "evidence": ["security"]}
        ])[0], "SCAN_CANDIDATE")
        self.assertEqual(truvian_security_decision([
            {"rule": "security.secure", "severity": "pass", "evidence": ["security"]}
        ])[0], "CLEAN_CANDIDATE")

    def test_block_dominates_review(self):
        self.assertEqual(truvian_security_decision([
            {"rule": "security.issue", "severity": "review", "evidence": ["security"]},
            {"rule": "security.honeypot", "severity": "block", "evidence": ["security"]},
        ])[0], "FLAG")

    def test_signed_public_memo_shape_uses_only_verification_endpoint(self):
        fields = {"verdict": "Secure", "vulnerability_count": 0, "issues": [],
                  "summary": f"WETH at {WETH}: no issues identified."}
        envelope = memo_fixture(fields, findings=[
            {"rule": "security.secure", "severity": "pass", "evidence": ["security"]}
        ])
        calls = []
        def verifier(url, payload):
            calls.append((url, payload))
            return {
                "sha256": envelope["sha256"], "message": envelope["message"],
                "recoveredSigner": envelope["signer"], "shieldSigner": envelope["signer"],
                "signedByThisShield": True,
            }
        result = verify_memo(envelope, verifier=verifier)
        self.assertTrue(result["verified"])
        self.assertEqual(len(calls), 1)
        self.assertTrue(calls[0][0].endswith("/api/memo/verify"))
        self.assertEqual(calls[0][1]["signature"], envelope["signature"])


    def test_protocol_roster_is_pinned(self):
        protocol = load_protocol()
        self.assertEqual(
            [item["id"] for item in protocol["memo_roster"]],
            ["FKLfi2qT", "WOYbyG3x", "63zSY25V", "B4k2AxbY", "-gDEis7Y", "JAdz203v", "x0bwcUae"],
        )

    def test_replay_one_emits_only_aggregate_memo_fields(self):
        fields = {"verdict": "Secure", "vulnerability_count": 0, "issues": [],
                  "summary": f"WETH at {WETH}: no issues identified."}
        envelope = memo_fixture(fields, findings=[
            {"rule": "security.secure", "severity": "pass", "evidence": ["security"]}
        ])
        def fetcher(url):
            self.assertTrue(url.endswith("/api/memo/B4k2AxbY"))
            return envelope
        def verifier(url, payload):
            self.assertTrue(url.endswith("/api/memo/verify"))
            return {
                "sha256": envelope["sha256"], "message": envelope["message"],
                "recoveredSigner": envelope["signer"], "shieldSigner": envelope["signer"],
                "signedByThisShield": True,
            }
        row = replay_one("B4k2AxbY", fetcher=fetcher, verifier=verifier)
        self.assertTrue(row["signature_verified"])
        self.assertEqual(row["falsum_security_decision"], "CLEAN_CANDIDATE")
        self.assertEqual(row["truvian_security_decision"], "CLEAN_CANDIDATE")
        self.assertTrue(row["exact_agreement"])
        self.assertTrue(row["telegraph_response_contract_valid"])
        self.assertTrue(row["telegraph_response_contract_complete"])
        self.assertTrue(row["telegraph_onchain_projection_valid"])
        self.assertTrue(row["telegraph_onchain_projection_complete"])
        self.assertEqual(row["telegraph_onchain_projection_fields"], ["verdict", "vulnerability_count"])
        self.assertEqual(row["telegraph_response_state"], "ANSWERED")
        self.assertTrue(row["telegraph_response_contract_applicable"])
        self.assertTrue(row["telegraph_onchain_projection_applicable"])
        self.assertNotIn("summary", row)
        self.assertNotIn("token", row)

    def test_failed_purchase_is_not_counted_as_a_malformed_provider_response(self):
        envelope = memo_fixture(None, purchase_ok=False, findings=[
            {"rule": "security.unavailable", "severity": "review", "evidence": ["security"]}
        ])
        def fetcher(url):
            self.assertTrue(url.endswith("/api/memo/B4k2AxbY"))
            return envelope
        def verifier(url, payload):
            return {
                "sha256": envelope["sha256"], "message": envelope["message"],
                "recoveredSigner": envelope["signer"], "shieldSigner": envelope["signer"],
                "signedByThisShield": True,
            }
        row = replay_one("B4k2AxbY", fetcher=fetcher, verifier=verifier)
        self.assertEqual(row["telegraph_response_state"], "NOT_ANSWERED")
        self.assertFalse(row["telegraph_response_contract_applicable"])
        self.assertIsNone(row["telegraph_response_contract_valid"])
        self.assertEqual(row["telegraph_response_contract_missing_fields"], [])
        self.assertEqual(row["telegraph_response_contract_invalid_fields"], {})
        self.assertFalse(row["telegraph_onchain_projection_applicable"])
        self.assertIsNone(row["telegraph_onchain_projection_valid"])
        self.assertFalse(row["security_purchase_ok"])

    def test_successful_purchase_without_object_is_a_malformed_response(self):
        envelope = memo_fixture(None, purchase_ok=True)
        def fetcher(url):
            return envelope
        def verifier(url, payload):
            return {
                "sha256": envelope["sha256"], "message": envelope["message"],
                "recoveredSigner": envelope["signer"], "shieldSigner": envelope["signer"],
                "signedByThisShield": True,
            }
        row = replay_one("B4k2AxbY", fetcher=fetcher, verifier=verifier)
        self.assertEqual(row["telegraph_response_state"], "ANSWERED_WITHOUT_OBJECT")
        self.assertTrue(row["telegraph_response_contract_applicable"])
        self.assertFalse(row["telegraph_response_contract_valid"])
        self.assertEqual(row["telegraph_response_contract_invalid_fields"], {"$": "object_required"})
        self.assertFalse(row["telegraph_onchain_projection_applicable"])

    def test_replay_summary_separates_answered_invalid_and_unanswered(self):
        good = memo_fixture({
            "verdict": "Secure", "vulnerability_count": 0, "issues": [],
            "summary": f"WETH at {WETH}: no issues identified.",
        }, purchase_ok=True, memo_id="B4k2AxbY")
        malformed = memo_fixture({
            "verdict": "Secure", "vulnerability_count": 0, "issues": None,
            "summary": f"WETH at {WETH}: no issues identified.",
        }, purchase_ok=True, memo_id="A1234567")
        unavailable = memo_fixture(None, purchase_ok=False, memo_id="C1234567",
                                    findings=[{"rule": "security.unavailable", "severity": "review", "evidence": ["security"]}])
        failed_with_fields = memo_fixture({
            "verdict": "Secure", "vulnerability_count": 0, "issues": [],
            "summary": f"WETH at {WETH}: no issues identified.",
        }, purchase_ok=False, memo_id="D1234567")
        answered_without_object = memo_fixture(None, purchase_ok=True, memo_id="E1234567")
        envelopes = {item["id"]: item for item in (
            good, malformed, unavailable, failed_with_fields, answered_without_object
        )}
        protocol = {
            "protocol_version": 1,
            "memo_roster": [{"id": key} for key in envelopes],
            "external_source": {},
            "api_contract": {},
        }
        def fetcher(url):
            memo_id = url.rsplit("/", 1)[1]
            return envelopes[memo_id]
        def verifier(url, payload):
            envelope = next(item for item in envelopes.values() if item["memo"] == payload["memo"])
            return {
                "sha256": envelope["sha256"], "message": envelope["message"],
                "recoveredSigner": envelope["signer"], "shieldSigner": envelope["signer"],
                "signedByThisShield": True,
            }
        report = replay(protocol=protocol, fetcher=fetcher, verifier=verifier)
        contract = report["response_contract"]
        self.assertEqual(report["status"], "PHASE5CE_TRUVIAN_PUBLIC_MEMO_REPLAY")
        self.assertEqual(contract["purchases_checked"], 5)
        self.assertEqual(contract["responses_checked"], 3)
        self.assertEqual(contract["not_answered"], 1)
        self.assertEqual(contract["failed_with_fields"], 1)
        self.assertEqual(contract["answered_without_object"], 1)
        self.assertEqual(contract["offchain_valid"], 1)
        self.assertEqual(contract["offchain_invalid"], 2)
        self.assertEqual(contract["onchain_projection_checked"], 2)
        self.assertEqual(contract["onchain_projection_not_applicable"], 3)
        self.assertEqual(contract["onchain_projection_valid"], 2)
        self.assertEqual(contract["onchain_projection_complete"], 2)
        self.assertEqual(contract["onchain_projection_invalid"], 0)
        failed_row = next(row for row in report["memos"] if row["memo_id"] == "D1234567")
        self.assertEqual(failed_row["telegraph_response_state"], "FAILED_WITH_FIELDS")
        self.assertEqual(failed_row["falsum_security_decision"], "REVIEW")
        self.assertEqual(failed_row["falsum_reasons"], ["NO_VALID_ANSWER"])

if __name__ == "__main__":
    unittest.main()
