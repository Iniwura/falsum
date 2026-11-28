import unittest

from falsum.phase5ce_truvian_memo_replay import memo_digest
from falsum.phase5ci_truvian_wire_compatibility import (
    STATUS,
    classify_request,
    load_contract,
    load_protocol,
    replay,
    replay_one,
    validate_response,
)

TOKEN = "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2"
SIGNER = "0x" + "5" * 40


def signed_memo(memo_id, params, fields):
    memo = {
        "version": "truvian-shield-memo/1",
        "kind": "token-preflight",
        "createdAt": "2026-11-21T08:19:35.000Z",
        "input": {"mode": "trade", "chain": "ethereum", "token": TOKEN},
        "chainReads": {"symbol": "WETH", "name": "Wrapped Ether", "address": TOKEN},
        "purchases": [{
            "key": "security",
            "intent": "SECURITY_REVIEW_GENERAL",
            "params": params,
            "ok": True,
            "fields": fields,
            "minerId": "9002",
            "minerName": "fixture",
        }],
        "findings": [],
        "decision": "HOLD",
    }
    digest = memo_digest(memo)
    return {
        "id": memo_id,
        "memo": memo,
        "sha256": digest,
        "message": f"Truvian Shield memo sha256:{digest}",
        "signature": "0x" + "4" * 130,
        "signer": SIGNER,
    }


class FrozenProtocolTests(unittest.TestCase):
    def test_protocol_and_live_contract_are_blob_pinned(self):
        protocol = load_protocol()
        contract = load_contract(protocol)
        self.assertEqual(protocol["phase"], "5CI")
        self.assertEqual(len(protocol["memo_ids"]), 7)
        self.assertEqual(protocol["documented_request_mode"]["observed_parameter_names"], ["token"])
        self.assertEqual(protocol["source_contract_parameter_names"], ["target"])
        self.assertEqual(protocol["source_contract_blob"], "3de968c428b2a305032d498627ce5858f9696111")
        self.assertEqual(contract["intent_name"], "SECURITY_REVIEW_GENERAL")
        self.assertEqual(contract["response"]["onchain"], [
            {"name": "verdict", "type": "enum",
             "allowed": ["Secure", "Needs changes", "Insecure"], "max_bytes": 256},
            {"name": "vulnerability_count", "type": "number"},
        ])


class RequestCompatibilityTests(unittest.TestCase):
    def test_exact_target_is_canonical_and_utf8_cap_is_enforced(self):
        self.assertEqual(
            classify_request({"target": "a" * 256}, {"token": TOKEN})["kind"],
            "CANONICAL_REQUEST",
        )
        too_long = classify_request({"target": "a" * 257}, {"token": TOKEN})
        self.assertEqual(too_long["kind"], "INCOMPATIBLE_REQUEST")
        self.assertEqual(too_long["validation_codes"], ["TARGET_EXCEEDS_256_UTF8_BYTES"])
        multibyte = classify_request({"target": "é" * 129}, {"token": TOKEN})
        self.assertEqual(multibyte["kind"], "INCOMPATIBLE_REQUEST")

    def test_exact_pinned_truvian_token_request_is_documented_proxy_not_canonical(self):
        result = classify_request({"token": TOKEN.lower()}, {"token": TOKEN}, ["token"])
        self.assertEqual(result["kind"], "DOCUMENTED_PROXY_INTENT_REQUEST")
        self.assertEqual(result["parameter_names"], ["token"])
        self.assertEqual(result["validation_codes"], ["DOCUMENTED_PROXY_TOKEN_PARAMETER"])

    def test_live_source_shape_mismatch_is_reported_without_rewriting_request(self):
        result = classify_request(
            {"target": f"{TOKEN} (WETH token contract) on Ethereum"},
            {"token": TOKEN},
            ["token"],
        )
        self.assertEqual(result["kind"], "CANONICAL_REQUEST")
        self.assertEqual(result["parameter_names"], ["target"])
        self.assertFalse(result["protocol_expectation_match"])
        self.assertEqual(
            result["protocol_expectation_codes"],
            ["PRECOMMITTED_REQUEST_SHAPE_EXPECTATION_MISMATCH"],
        )

    def test_mismatched_token_and_extra_parameter_are_incompatible(self):
        mismatch = classify_request({"token": "0x" + "1" * 40}, {"token": TOKEN})
        self.assertEqual(mismatch["kind"], "INCOMPATIBLE_REQUEST")
        extra = classify_request({"target": "contract", "debug": True}, {"token": TOKEN})
        self.assertEqual(extra["kind"], "INCOMPATIBLE_REQUEST")

    def test_empty_and_non_object_requests_fail_closed(self):
        self.assertEqual(
            classify_request({"target": "  "}, {"token": TOKEN})["kind"],
            "INCOMPATIBLE_REQUEST",
        )
        self.assertEqual(
            classify_request(None, {"token": TOKEN})["validation_codes"],
            ["REQUEST_PARAMS_NOT_OBJECT"],
        )


class ResponseCompatibilityTests(unittest.TestCase):
    def valid_fields(self):
        return {
            "verdict": "Secure",
            "vulnerability_count": 0,
            "issues": [],
            "summary": "Reviewed WETH; no issues identified.",
        }

    def test_complete_response_is_valid_and_projection_is_exact(self):
        result = validate_response(self.valid_fields())
        self.assertEqual(result["status"], "VALID")
        self.assertTrue(result["schema_valid"])
        self.assertTrue(result["onchain_projection_eligible"])
        self.assertEqual(result["onchain_projection"], {
            "verdict": "Secure", "vulnerability_count": 0,
        })
        self.assertEqual(result["issue_count"], 0)

    def test_missing_fields_preserve_unknown_requiredness(self):
        result = validate_response({
            "verdict": "Needs changes",
            "vulnerability_count": 2,
        })
        self.assertEqual(result["status"], "INCOMPLETE_REQUIREDNESS_UNKNOWN")
        self.assertFalse(result["schema_invalid"])
        self.assertTrue(result["onchain_projection_eligible"])
        self.assertEqual(result["missing_fields"], ["issues", "summary"])

    def test_wrong_types_and_enum_are_invalid(self):
        result = validate_response({
            "verdict": "SAFE",
            "vulnerability_count": True,
            "issues": {},
            "summary": 12,
        })
        self.assertEqual(result["status"], "INVALID")
        self.assertEqual(set(result["invalid_codes"]), {
            "INVALID_VERDICT_ENUM",
            "INVALID_VULNERABILITY_COUNT",
            "INVALID_ISSUES_LIST",
            "INVALID_SUMMARY_STRING",
        })
        self.assertFalse(result["onchain_projection_eligible"])

    def test_negative_infinite_and_boolean_counts_are_rejected(self):
        for count in (-1, float("inf"), float("nan"), True):
            with self.subTest(count=count):
                result = validate_response({
                    "verdict": "Insecure",
                    "vulnerability_count": count,
                    "issues": [],
                    "summary": "finding",
                })
                self.assertIn("INVALID_VULNERABILITY_COUNT", result["invalid_codes"])

    def test_onchain_verdict_byte_limit_is_enforced(self):
        result = validate_response({
            "verdict": "é" * 129,
            "vulnerability_count": 1,
            "issues": [],
            "summary": "finding",
        })
        self.assertIn("VERDICT_EXCEEDS_256_UTF8_BYTES", result["invalid_codes"])
        self.assertFalse(result["onchain_projection_eligible"])

    def test_no_fields_on_failed_purchase_is_not_a_schema_violation(self):
        result = validate_response(None, purchase_ok=False)
        self.assertEqual(result["status"], "NOT_RETURNED")
        self.assertFalse(result["schema_invalid"])
        self.assertEqual(result["invalid_codes"], [])
        self.assertFalse(result["onchain_projection_eligible"])

    def test_no_fields_on_successful_purchase_is_invalid(self):
        result = validate_response(None, purchase_ok=True)
        self.assertEqual(result["status"], "INVALID")
        self.assertIn("RESPONSE_NOT_OBJECT", result["invalid_codes"])

    def test_non_object_response_is_invalid(self):
        result = validate_response(None)
        self.assertEqual(result["status"], "INVALID")
        self.assertIn("RESPONSE_NOT_OBJECT", result["invalid_codes"])
        self.assertFalse(result["onchain_projection_eligible"])

    def test_unknown_fields_are_not_copied_into_projection(self):
        fields = self.valid_fields()
        fields["private_debug"] = "do not emit"
        result = validate_response(fields)
        self.assertEqual(result["unknown_field_count"], 1)
        self.assertEqual(set(result["onchain_projection"]), {
            "verdict", "vulnerability_count",
        })


class FrozenMemoReplayTests(unittest.TestCase):
    def test_signed_memo_is_classified_and_raw_response_content_is_not_emitted(self):
        issue_text = "private issue text " + TOKEN
        summary = "private summary " + TOKEN
        envelope = signed_memo(
            "B4k2AxbY",
            {"token": TOKEN},
            {
                "verdict": "Needs changes",
                "vulnerability_count": 1,
                "issues": [issue_text],
                "summary": summary,
            },
        )
        row = replay_one(
            "B4k2AxbY",
            fetcher=lambda _: envelope,
            verifier=lambda _, payload: {
                "sha256": envelope["sha256"],
                "message": envelope["message"],
                "recoveredSigner": SIGNER,
                "shieldSigner": SIGNER,
                "signedByThisShield": True,
            },
        )
        self.assertTrue(row["signature_verified"])
        self.assertEqual(row["request_kind"], "DOCUMENTED_PROXY_INTENT_REQUEST")
        self.assertEqual(row["response_schema_status"], "VALID")
        self.assertEqual(row["issue_count"], 1)
        self.assertEqual(row["summary_utf8_bytes"], len(summary.encode("utf-8")))
        serialized = str(row)
        self.assertNotIn(TOKEN, serialized)
        self.assertNotIn(issue_text, serialized)
        self.assertNotIn(summary, serialized)
        self.assertEqual(set(row["onchain_projection"]), {
            "verdict", "vulnerability_count",
        })

    def test_all_frozen_ids_are_processed_without_replacement(self):
        protocol = load_protocol()
        envelopes = {
            memo_id: signed_memo(
                memo_id,
                {"target": f"{TOKEN} (WETH token contract) on Ethereum"},
                {
                    "verdict": "Secure",
                    "vulnerability_count": 0,
                    "issues": [],
                    "summary": "WETH",
                },
            )
            for memo_id in protocol["memo_ids"]
        }

        def fetcher(url):
            return envelopes[url.rsplit("/", 1)[-1]]

        def verifier(url, payload):
            matched = next(item for item in envelopes.values() if item["memo"] is payload["memo"])
            return {
                "sha256": matched["sha256"],
                "message": matched["message"],
                "recoveredSigner": SIGNER,
                "shieldSigner": SIGNER,
                "signedByThisShield": True,
            }

        report = replay(protocol=protocol, fetcher=fetcher, verifier=verifier)
        self.assertEqual(report["status"], STATUS)
        self.assertEqual(report["sample_sizes"]["fetched_memos"], 7)
        self.assertEqual(report["sample_sizes"]["signature_verified"], 7)
        self.assertEqual(report["sample_sizes"]["purchases_ok"], 7)
        self.assertEqual(report["sample_sizes"]["purchases_not_ok"], 0)
        self.assertEqual(report["sample_sizes"]["canonical_requests"], 7)
        self.assertEqual(report["sample_sizes"]["documented_proxy_requests"], 0)
        self.assertEqual(report["sample_sizes"]["request_protocol_expectation_mismatches"], 7)
        self.assertEqual(report["request_contract"]["pinned_truvian_preflight_parameter_names"], ["target"])
        self.assertEqual(report["sample_sizes"]["response_schema_valid"], 7)
        self.assertEqual(report["sample_sizes"]["response_not_returned"], 0)
        self.assertEqual(report["sample_sizes"]["onchain_projection_eligible"], 7)
        self.assertEqual(report["sample_sizes"]["failures"], 0)


if __name__ == "__main__":
    unittest.main()
