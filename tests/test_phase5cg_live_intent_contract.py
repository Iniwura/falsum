from __future__ import annotations

import json
import unittest
from unittest.mock import patch

from falsum import phase5cg_live_intent_contract as m


def intent_payload(intent_class: str = "judgment") -> dict:
    return {
        "intent_name": "SECURITY_REVIEW_GENERAL",
        "class": intent_class,
        "family": "SECURITY_REVIEW",
        "adapter_registration": {"registered": False, "module": "example.wasm", "register_on": "devnet", "serves_intent": ["SECURITY_REVIEW_GENERAL"], "tested_as": "judgment"},
        "lifecycle": {"state": "active"},
        "miner_count": 7,
        "request": {"params": [{"name": "code"}, {"name": "dependencies"}]},
        "response": {"fields": [{"name": "verdict"}, {"name": "vulnerability_count"}]},
        "onchain": {"request": {}, "response": {}},
    }


def scorer_payload(scorer: str = "judgment") -> dict:
    return {
        "served_by": "SECURITY_REVIEW",
        "inherited": True,
        "scorer": scorer,
        "routed": True,
    }


class LiveIntentContractTests(unittest.TestCase):
    def test_judgment_class_matches_judgment_scorer(self):
        report = m.build_report(
            json.dumps(intent_payload("judgment")).encode(),
            json.dumps(scorer_payload("judgment")).encode(),
            observed_utc="2026-11-28T00:00:00+00:00",
        )
        self.assertEqual(report["intent"]["class"], "judgment")
        self.assertEqual(report["intent"]["family"], "SECURITY_REVIEW")
        self.assertFalse(report["intent"]["adapter_registration_registered"])
        self.assertEqual(report["intent"]["adapter_registration_fields"]["serves_intent"], ["SECURITY_REVIEW_GENERAL"])
        self.assertEqual(report["scoring"]["served_by"], "SECURITY_REVIEW")
        self.assertEqual(report["interpretation"], "CLASS_AND_RESOLVED_SCORER_MATCH")
        self.assertEqual(report["intent"]["request_param_names"], ["code", "dependencies"])
        self.assertEqual(report["intent"]["response_field_names"], ["verdict", "vulnerability_count"])

    def test_hybrid_class_matches_hybrid_scorer(self):
        report = m.build_report(
            json.dumps(intent_payload("hybrid")).encode(),
            json.dumps(scorer_payload("hybrid")).encode(),
        )
        self.assertEqual(report["interpretation"], "CLASS_AND_RESOLVED_SCORER_MATCH")

    def test_class_and_resolved_scorer_conflict_is_preserved(self):
        report = m.build_report(
            json.dumps(intent_payload("hybrid")).encode(),
            json.dumps(scorer_payload("judgment")).encode(),
        )
        self.assertEqual(report["interpretation"], "CLASS_SCORER_DISCREPANCY")

    def test_unresolved_scorer_is_not_treated_as_match(self):
        report = m.build_report(
            json.dumps(intent_payload("hybrid")).encode(),
            json.dumps(scorer_payload(None)).encode(),
        )
        self.assertEqual(report["interpretation"], "SCORER_UNRESOLVED")

    def test_resolver_class_mismatch_is_preserved_even_when_scorer_matches(self):
        report = m.build_report(
            json.dumps(intent_payload("judgment")).encode(),
            json.dumps({
                "count": 1,
                "intents": {},
                "resolve": {
                    "scorer": "judgment",
                    "class": "hybrid",
                    "served_by": "GENERIC",
                    "inherited": True,
                    "routed": True,
                    "generic_fallback": True,
                },
            }).encode(),
        )
        self.assertEqual(report["interpretation"], "CLASS_SCORER_DISCREPANCY")

    def test_live_field_descriptors_preserve_types_required_and_enum_only(self):
        payload = intent_payload()
        payload["request"]["params"] = [{
            "name": "target",
            "type": "string",
            "required": True,
            "description": "do not retain this descriptive payload",
        }]
        payload["response"]["fields"] = [
            {
                "name": "verdict",
                "type": "string",
                "required": True,
                "enum": ["ALLOW", "REVIEW"],
                "description": "do not retain this description",
            },
            {"name": "vulnerability_count", "type": "integer", "required": True},
            {
                "name": "issues",
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "severity": {"type": "string"},
                        "line": {"type": "integer"},
                    },
                },
            },
            {"name": "summary", "type": "string"},
        ]
        parsed = m.parse_intent(json.dumps(payload).encode())
        self.assertEqual(parsed["request_param_schema"], [
            {"name": "target", "type": "string", "required": True},
        ])
        self.assertEqual(parsed["response_field_schema"][0], {
            "name": "verdict",
            "type": "string",
            "required": True,
            "enum": ["ALLOW", "REVIEW"],
        })
        self.assertEqual(parsed["response_field_schema"][2]["items"]["properties"], {
            "severity": {"type": "string"},
            "line": {"type": "integer"},
        })
        serialized = json.dumps(parsed)
        self.assertNotIn("do not retain", serialized)

    def test_field_descriptor_map_form_and_duplicate_names(self):
        payload = intent_payload()
        payload["request"]["params"] = {"target": {"type": "string", "required": True}}
        parsed = m.parse_intent(json.dumps(payload).encode())
        self.assertEqual(parsed["request_param_schema"], [
            {"name": "target", "type": "string", "required": True},
        ])
        payload["response"]["fields"] = [
            {"name": "verdict", "type": "string"},
            {"name": "verdict", "type": "integer"},
        ]
        with self.assertRaisesRegex(m.IntentContractError, "duplicate field name"):
            m.parse_intent(json.dumps(payload).encode())

    def test_onchain_request_and_response_field_descriptors_are_allowlisted(self):
        payload = intent_payload()
        payload["onchain"] = {
            "request": {
                "fields": [{"name": "target", "type": "string", "required": True}],
                "opaque": "do not retain",
            },
            "response": {
                "fields": [
                    {"name": "verdict", "type": "enum", "values": ["SAFE", "REVIEW"]},
                    {"name": "issues", "type": "list", "item_type": "object"},
                ],
                "opaque": "do not retain",
            },
        }
        parsed = m.parse_intent(json.dumps(payload).encode())
        self.assertEqual(parsed["onchain_request_field_schema"], [
            {"name": "target", "type": "string", "required": True},
        ])
        self.assertEqual(parsed["onchain_response_field_schema"][0], {
            "name": "verdict", "type": "enum", "values": ["SAFE", "REVIEW"],
        })
        self.assertEqual(parsed["onchain_response_field_schema"][1], {
            "name": "issues", "type": "list", "item_type": "object",
        })
        self.assertNotIn("do not retain", json.dumps(parsed))

    def test_array_form_onchain_contract_preserves_allowed_values_and_byte_caps(self):
        payload = intent_payload()
        payload["onchain"] = {
            "request": [{"name": "target", "type": "string", "max_bytes": 4096}],
            "response": [
                {"name": "verdict", "type": "enum", "allowed": ["SAFE", "REVIEW", "BLOCK"]},
                {"name": "vulnerability_count", "type": "uint64"},
            ],
        }
        parsed = m.parse_intent(json.dumps(payload).encode())
        self.assertEqual(parsed["onchain_request_field_schema"], [
            {"name": "target", "type": "string", "max_bytes": 4096},
        ])
        self.assertEqual(parsed["onchain_response_field_schema"][0], {
            "name": "verdict", "type": "enum", "allowed": ["SAFE", "REVIEW", "BLOCK"],
        })
        self.assertEqual(parsed["onchain_response_field_schema"][1], {
            "name": "vulnerability_count", "type": "uint64",
        })

    def test_non_object_onchain_schema_is_reported_without_assumptions(self):
        payload = intent_payload()
        payload["onchain"] = ["opaque-public-schema-entry"]
        parsed = m.parse_intent(json.dumps(payload).encode())
        self.assertTrue(parsed["onchain_schema_present"])
        self.assertEqual(parsed["onchain_schema_shape"]["type"], "array")
        self.assertEqual(parsed["onchain_request_field_schema"], [])
        self.assertEqual(parsed["onchain_response_field_schema"], [])
        self.assertNotIn("opaque-public-schema-entry", json.dumps(parsed))

    def test_wrong_intent_is_rejected(self):
        payload = intent_payload()
        payload["intent_name"] = "CODE_REVIEW_GENERAL"
        with self.assertRaises(m.IntentContractError):
            m.parse_intent(json.dumps(payload).encode())

    def test_unsupported_class_and_boolean_miner_count_are_rejected(self):
        payload = intent_payload("unknown")
        with self.assertRaises(m.IntentContractError):
            m.parse_intent(json.dumps(payload).encode())
        payload = intent_payload()
        payload["miner_count"] = True
        with self.assertRaises(m.IntentContractError):
            m.parse_intent(json.dumps(payload).encode())

    def test_duplicate_json_keys_and_oversized_responses_are_rejected(self):
        with self.assertRaises(m.IntentContractError):
            m.parse_intent(b'{"intent_name":"SECURITY_REVIEW_GENERAL","intent_name":"OTHER","class":"judgment"}')
        with self.assertRaises(m.IntentContractError):
            m.parse_intent(b"x" * (m.MAX_RESPONSE_BYTES + 1))

    def test_declared_oversized_response_is_rejected_before_body_read(self):
        class FakeResponse:
            status = 200
            headers = {"Content-Length": str(m.MAX_RESPONSE_BYTES + 1)}

            def __init__(self):
                self.read_called = False

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc, tb):
                return False

            def geturl(self):
                return m.INTENT_URL

            def read(self, size):
                self.read_called = True
                return b"{}"

        response = FakeResponse()
        with patch.object(m, "urlopen", return_value=response):
            with self.assertRaisesRegex(m.IntentContractError, "Content-Length"):
                m.fetch_bytes(m.INTENT_URL)
        self.assertFalse(response.read_called)

    def test_family_module_no_champion_is_reported_without_inference(self):
        parsed = m.parse_family_module(json.dumps({
            "count": 1,
            "intents": {"SECURITY_REVIEW": {"champion": None, "entries": []}},
        }).encode())
        self.assertIsNone(parsed["champion"])
        self.assertEqual(parsed["entry_count"], 0)
        self.assertEqual(parsed["family"], "SECURITY_REVIEW")

    def test_family_module_reports_allowlisted_registration_state(self):
        parsed = m.parse_family_module(json.dumps({
            "count": 1,
            "intents": {"SECURITY_REVIEW": {
                "champion": {"registration_id": 51, "eval_score": 0.74, "opaque": "not copied"},
                "entries": [{
                    "registration_id": 51,
                    "activation_status": "active",
                    "stage": "canonical",
                    "class": "judgment",
                    "opaque": "not copied",
                }],
            }},
        }).encode())
        self.assertEqual(parsed["champion"], {"registration_id": 51, "eval_score": 0.74})
        self.assertEqual(parsed["entries"][0]["activation_status"], "active")
        self.assertNotIn("not copied", json.dumps(parsed))

    def test_family_module_rejects_invalid_score_and_wrong_family(self):
        missing = m.parse_family_module(json.dumps({
            "count": 1, "intents": {"OTHER": {"champion": None, "entries": []}},
        }).encode())
        self.assertFalse(missing["family_entry_present"])
        with self.assertRaises(m.IntentContractError):
            m.parse_family_module(json.dumps({
                "count": 1, "intents": {"SECURITY_REVIEW": {
                    "champion": {"registration_id": 1, "eval_score": 2.0},
                    "entries": [],
                }},
            }).encode())

    def test_resolver_envelope_extracts_only_allowlisted_configuration(self):
        payload = {
            "count": 1,
            "intents": [{"name": "OTHER", "opaque": "not copied"}],
            "resolve": {
                "scorer": "judgment",
                "served_by": "SECURITY_REVIEW",
                "class": "judgment",
                "intent": "SECURITY_REVIEW",
                "generic_fallback": True,
                "inherited": True,
                "routed": True,
                "opaque": "not copied",
            },
        }
        parsed = m.parse_scorer(json.dumps(payload).encode())
        self.assertEqual(parsed["scorer"], "judgment")
        self.assertEqual(parsed["served_by"], "SECURITY_REVIEW")
        self.assertEqual(parsed["resolver_class"], "judgment")
        self.assertEqual(parsed["resolved_intent"], "SECURITY_REVIEW")
        self.assertTrue(parsed["generic_fallback"])
        self.assertEqual(parsed["resolver_shape"]["resolve"]["keys"],
                         ["class", "generic_fallback", "inherited", "intent", "opaque", "routed", "scorer", "served_by"])
        serialized = json.dumps(parsed)
        self.assertNotIn("not copied", serialized)

    def test_resolver_array_selects_only_exact_target_entry(self):
        payload = {
            "count": 2,
            "intents": [
                {"name": "OTHER", "scorer": "hybrid"},
                {"name": m.INTENT_NAME, "scorer": "judgment", "served_by": "SECURITY_REVIEW"},
            ],
            "resolve": None,
        }
        parsed = m.parse_scorer(json.dumps(payload).encode())
        self.assertEqual(parsed["scorer"], "judgment")
        self.assertEqual(parsed["served_by"], "SECURITY_REVIEW")
        self.assertEqual(parsed["resolver_shape"]["intents"]["length"], 2)

    def test_invalid_resolver_flags_are_rejected(self):
        payload = scorer_payload()
        payload["routed"] = "true"
        with self.assertRaises(m.IntentContractError):
            m.parse_scorer(json.dumps(payload).encode())

    def test_read_only_and_no_private_payload_are_declared(self):
        report = m.build_report(
            json.dumps(intent_payload()).encode(),
            json.dumps(scorer_payload()).encode(),
        )
        self.assertFalse(report["source"]["authenticated"])
        self.assertFalse(report["source"]["payment_performed"])
        self.assertFalse(report["source"]["network_write_performed"])
        self.assertFalse(report["source"]["wallet_or_signature_used"])
        self.assertNotIn("prompt", json.dumps(report))
        self.assertNotIn("answer", json.dumps(report))


if __name__ == "__main__":
    unittest.main()
