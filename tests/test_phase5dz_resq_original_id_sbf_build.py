import unittest
from pathlib import Path
from scripts.phase5dz_resq_original_id_sbf_build import classify, classify_runtime


ROOT = Path(__file__).resolve().parents[1]

AUDIT_OK = {
    "program_ids_match_source": True,
    "workspace_members_match_cargo": True,
}


class OriginalIdSbfBuildTests(unittest.TestCase):
    def test_success_requires_all_original_id_binaries_and_clean_tree(self):
        self.assertEqual(
            classify(0, False, AUDIT_OK, 3, 3, True, True, True),
            "ORIGINAL_DECLARED_ID_SBF_BUILD_SUCCEEDED",
        )

    def test_key_check_failure_is_not_success(self):
        self.assertEqual(
            classify(1, False, AUDIT_OK, 0, 0, False, True, True),
            "ANCHOR_BUILD_FAILED",
        )

    def test_verified_disposable_keypairs_are_allowed_and_removed(self):
        self.assertEqual(
            classify(0, False, AUDIT_OK, 3, 3, True, True, True),
            "ORIGINAL_DECLARED_ID_SBF_BUILD_SUCCEEDED",
        )

    def test_unverified_or_wrong_count_keypairs_fail_closed(self):
        self.assertEqual(
            classify(0, False, AUDIT_OK, 3, 3, False, True, True),
            "UNEXPECTED_OR_UNSAFE_KEYPAIR_GENERATED",
        )
        self.assertEqual(
            classify(0, False, AUDIT_OK, 3, 1, True, True, True),
            "UNEXPECTED_OR_UNSAFE_KEYPAIR_GENERATED",
        )

    def test_missing_binary_fails_closed(self):
        self.assertEqual(
            classify(0, False, AUDIT_OK, 2, 3, True, True, True),
            "EXPECTED_SBF_OUTPUT_MISSING",
        )

    def test_source_or_lock_drift_fails_closed(self):
        self.assertEqual(
            classify(0, False, AUDIT_OK, 3, 3, True, False, True),
            "SOURCE_OR_LOCK_MODIFIED",
        )
        self.assertEqual(
            classify(0, False, AUDIT_OK, 3, 3, True, True, False),
            "SOURCE_OR_LOCK_MODIFIED",
        )

    def test_source_config_or_workspace_mismatch_fails_closed(self):
        self.assertEqual(
            classify(0, False, {"program_ids_match_source": False,
                                "workspace_members_match_cargo": True},
                     3, 3, True, True, True),
            "SOURCE_AND_CONFIG_ID_MISMATCH",
        )
        self.assertEqual(
            classify(0, False, {"program_ids_match_source": True,
                                "workspace_members_match_cargo": False},
                     3, 3, True, True, True),
            "WORKSPACE_MEMBERS_MISMATCH",
        )

    def test_original_id_sbf_runtime_requires_all_pinned_tests(self):
        good = {"expected_test_count": 31, "expected_tests_observed": 31,
                "passed": 42, "failed": 0}
        self.assertEqual(
            classify_runtime(0, False, good, True, True),
            "ORIGINAL_ID_SBF_RUNTIME_PASSED",
        )
        self.assertEqual(
            classify_runtime(0, False, {**good, "expected_tests_observed": 30},
                             True, True),
            "SBF_RUNTIME_EXPECTED_TESTS_MISSING",
        )
        self.assertEqual(
            classify_runtime(1, False, {**good, "failed": 1}, True, True),
            "SBF_RUNTIME_TESTS_FAILED",
        )
        self.assertEqual(
            classify_runtime(0, False, good, False, True),
            "SBF_RUNTIME_SOURCE_OR_LOCK_MODIFIED",
        )

    def test_timeout_is_not_success(self):
        self.assertEqual(
            classify(None, True, AUDIT_OK, 3, 3, True, True, True),
            "TIMEOUT",
        )

    def test_workflow_upload_uses_runner_temp_expression(self):
        workflow = (ROOT / ".github" / "workflows" / "phase5dx-resq-local-identity-build.yml").read_text(encoding="utf-8")
        self.assertIn("path: ${{ runner.temp }}/phase5dz-original-id-sbf.json", workflow)
        self.assertNotIn(r"\${{ runner.temp }}", workflow)


if __name__ == "__main__":
    unittest.main()
