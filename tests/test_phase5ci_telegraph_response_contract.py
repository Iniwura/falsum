import unittest

from falsum.phase5ci_telegraph_response_contract import (
    LIVE_SCHEMA_SHA256,
    MAX_ONCHAIN_TARGET_BYTES,
    OFFCHAIN_FIELDS,
    ONCHAIN_FIELDS,
    project_onchain_response,
    validate_onchain_response,
    validate_request,
    validate_response,
)


class TelegraphRequestContractTests(unittest.TestCase):
    def test_target_is_required_string(self):
        self.assertTrue(validate_request({"target": "inspect this PR"})["valid"])
        self.assertEqual(validate_request({})["invalid_fields"], {"target": "required"})
        self.assertEqual(
            validate_request({"target": 42})["invalid_fields"],
            {"target": "string_required"},
        )

    def test_unpaired_surrogate_is_rejected_without_crashing(self):
        result = validate_request({"target": chr(0xD800)}, onchain=True)
        self.assertEqual(result["invalid_fields"], {"target": "invalid_unicode"})

    def test_onchain_target_uses_utf8_bytes_not_character_count(self):
        allowed = "é" * (MAX_ONCHAIN_TARGET_BYTES // 2)
        rejected = allowed + "é"
        self.assertTrue(validate_request({"target": allowed}, onchain=True)["valid"])
        self.assertEqual(
            validate_request({"target": rejected}, onchain=True)["invalid_fields"],
            {"target": "max_bytes_exceeded"},
        )
        # The off-chain request contract publishes no byte cap.
        self.assertTrue(validate_request({"target": rejected})["valid"])


class TelegraphResponseContractTests(unittest.TestCase):
    def test_complete_live_response_shape(self):
        payload = {
            "verdict": "Needs changes",
            "vulnerability_count": 2,
            "issues": ["missing authorization check", {"evidence": "opaque item"}],
            "summary": "Two findings require changes.",
        }
        result = validate_response(payload)
        self.assertTrue(result["valid"])
        self.assertTrue(result["complete"])
        self.assertEqual(result["present_fields"], list(OFFCHAIN_FIELDS))
        self.assertEqual(result["missing_fields"], [])
        self.assertEqual(result["invalid_fields"], {})
        self.assertEqual(result["unknown_fields"], [])

    def test_absent_response_fields_are_reported_not_assumed_required(self):
        result = validate_response({"verdict": "Secure"})
        self.assertTrue(result["valid"])
        self.assertFalse(result["complete"])
        self.assertEqual(
            result["missing_fields"],
            ["vulnerability_count", "issues", "summary"],
        )

    def test_invalid_present_types_and_enum_are_reported(self):
        result = validate_response({
            "verdict": "SAFE",
            "vulnerability_count": True,
            "issues": None,
            "summary": 123,
        })
        self.assertFalse(result["valid"])
        self.assertEqual(result["invalid_fields"], {
            "verdict": "enum_mismatch",
            "vulnerability_count": "finite_json_number_required",
            "issues": "array_required",
            "summary": "string_required",
        })

    def test_nonfinite_numbers_and_boolean_are_not_json_numbers(self):
        for value in (True, float("nan"), float("inf"), float("-inf")):
            result = validate_response({"vulnerability_count": value})
            self.assertFalse(result["valid"])
            self.assertEqual(
                result["invalid_fields"]["vulnerability_count"],
                "finite_json_number_required",
            )

    def test_issue_item_shape_is_not_invented_and_unknown_keys_are_not_rejected(self):
        result = validate_response({
            "issues": [{"arbitrary": ["nested", 1, None]}],
            "provider_extension": {"opaque": True},
        })
        self.assertTrue(result["valid"])
        self.assertFalse(result["complete"])
        self.assertEqual(result["unknown_fields"], ["provider_extension"])

    def test_non_object_response_fails_closed(self):
        result = validate_response([])
        self.assertFalse(result["valid"])
        self.assertEqual(result["invalid_fields"], {"$": "object_required"})
        self.assertEqual(result["missing_fields"], list(OFFCHAIN_FIELDS))


class TelegraphOnchainProjectionTests(unittest.TestCase):
    def test_projection_keeps_only_the_two_live_onchain_fields(self):
        source = {
            "verdict": "Insecure",
            "vulnerability_count": 3,
            "issues": ["private detail not projected"],
            "summary": "off-chain explanation not projected",
            "provider_extension": "not projected",
        }
        projected = project_onchain_response(source)
        self.assertEqual(projected, {
            "verdict": "Insecure",
            "vulnerability_count": 3,
        })
        result = validate_onchain_response(projected)
        self.assertTrue(result["valid"])
        self.assertTrue(result["complete"])
        self.assertEqual(result["present_fields"], list(ONCHAIN_FIELDS))

    def test_invalid_values_are_omitted_from_projection(self):
        projected = project_onchain_response({
            "verdict": "SAFE",
            "vulnerability_count": True,
            "issues": [],
            "summary": "unknown verdict",
        })
        self.assertEqual(projected, {})
        result = validate_onchain_response(projected)
        self.assertTrue(result["valid"])
        self.assertFalse(result["complete"])
        self.assertEqual(result["missing_fields"], list(ONCHAIN_FIELDS))

    def test_onchain_verdict_byte_bound_is_enforced(self):
        result = validate_onchain_response({
            "verdict": "é" * 129,
            "vulnerability_count": 0,
        })
        self.assertFalse(result["valid"])
        self.assertEqual(
            result["invalid_fields"]["verdict"],
            "max_bytes_exceeded",
        )

    def test_onchain_extra_fields_are_reported_not_assumed_forbidden(self):
        result = validate_onchain_response({
            "verdict": "Secure",
            "vulnerability_count": 0,
            "summary": "not an on-chain field",
        })
        self.assertTrue(result["valid"])
        self.assertEqual(result["unknown_fields"], ["summary"])


class PinnedContractIdentityTests(unittest.TestCase):
    def test_schema_identity_is_the_recorded_live_read(self):
        self.assertEqual(
            LIVE_SCHEMA_SHA256,
            "5aa601520e854dafbf822e1fda4d227a699b55423a2c189e1a5d6ef64b1aadf0",
        )


if __name__ == "__main__":
    unittest.main()
