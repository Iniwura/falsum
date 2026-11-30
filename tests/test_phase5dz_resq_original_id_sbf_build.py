import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from scripts.phase5dz_resq_original_id_sbf_build import (
    PROGRAM_NAMES, classify, classify_runtime, inspect_and_remove_ephemeral_keypairs,
)


ROOT = Path(__file__).resolve().parents[1]

SOURCE_IDS = {
    "resq_airspace": "A1rSpAcE111111111111111111111111111111111111",
    "resq_delivery": "DeL1v3ry111111111111111111111111111111111111",
    "resq_gating": "GaT1ngA1rSpAcE111111111111111111111111111111",
}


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

    def test_ephemeral_keypairs_are_verified_and_removed_before_runtime(self):
        with tempfile.TemporaryDirectory() as temp:
            deploy = Path(temp)
            for name in PROGRAM_NAMES:
                (deploy / f"{name}-keypair.json").write_text(
                    json.dumps(list(range(64))), encoding="utf-8"
                )
            with patch(
                "scripts.phase5dz_resq_original_id_sbf_build._checked",
                side_effect=lambda args, cwd, env: f"Ephemeral-{Path(args[2]).stem}",
            ):
                safe, records, removed = inspect_and_remove_ephemeral_keypairs(
                    deploy, {}, SOURCE_IDS
                )
            self.assertTrue(safe)
            self.assertEqual(len(records), 3)
            self.assertEqual(set(removed), {f"{name}-keypair.json" for name in PROGRAM_NAMES})
            self.assertEqual(list(deploy.glob("*-keypair.json")), [])

    def test_every_pinned_source_id_is_rejected_as_an_ephemeral_keypair(self):
        for matched_name in PROGRAM_NAMES:
            with self.subTest(program=matched_name), tempfile.TemporaryDirectory() as temp:
                deploy = Path(temp)
                for name in PROGRAM_NAMES:
                    (deploy / f"{name}-keypair.json").write_text(
                        json.dumps(list(range(64))), encoding="utf-8"
                    )

                def public_key(args, cwd, env):
                    name = Path(args[2]).name.removesuffix("-keypair.json")
                    return SOURCE_IDS[matched_name] if name == matched_name else f"Ephemeral-{name}"

                with patch(
                    "scripts.phase5dz_resq_original_id_sbf_build._checked",
                    side_effect=public_key,
                ):
                    safe, records, removed = inspect_and_remove_ephemeral_keypairs(
                        deploy, {}, SOURCE_IDS
                    )
                self.assertFalse(safe)
                self.assertEqual(removed, [])
                self.assertEqual(len(list(deploy.glob("*-keypair.json"))), 3)

    def test_incomplete_source_id_map_fails_closed_without_deleting_keys(self):
        with tempfile.TemporaryDirectory() as temp:
            deploy = Path(temp)
            for name in PROGRAM_NAMES:
                (deploy / f"{name}-keypair.json").write_text(
                    json.dumps(list(range(64))), encoding="utf-8"
                )
            safe, records, removed = inspect_and_remove_ephemeral_keypairs(
                deploy, {}, {"resq_airspace": SOURCE_IDS["resq_airspace"]}
            )
            self.assertFalse(safe)
            self.assertEqual(records, [])
            self.assertEqual(removed, [])
            self.assertEqual(len(list(deploy.glob("*-keypair.json"))), 3)

    def test_original_declared_id_keypair_is_rejected_and_not_deleted(self):
        with tempfile.TemporaryDirectory() as temp:
            deploy = Path(temp)
            for name in PROGRAM_NAMES:
                (deploy / f"{name}-keypair.json").write_text(
                    json.dumps(list(range(64))), encoding="utf-8"
                )
            def public_key(args, cwd, env):
                name = Path(args[2]).name.removesuffix("-keypair.json")
                return SOURCE_IDS[name]
            with patch(
                "scripts.phase5dz_resq_original_id_sbf_build._checked",
                side_effect=public_key,
            ):
                safe, records, removed = inspect_and_remove_ephemeral_keypairs(
                    deploy, {}, SOURCE_IDS
                )
            self.assertFalse(safe)
            self.assertEqual(removed, [])
            self.assertEqual(len(list(deploy.glob("*-keypair.json"))), 3)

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
        good = {
            "expected_test_count": 31,
            "expected_tests_observed": 31,
            "expected_tests_passed": 31,
            "expected_tests_failed": 0,
            "expected_tests_ignored": 0,
            "expected_test_duplicate_names": [],
            "failed": 0,
            "ignored": 0,
            "passed": 42,
        }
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

    def test_ignored_expected_test_fails_even_with_extra_aggregate_passes(self):
        ignored = {
            "expected_test_count": 31,
            "expected_tests_observed": 31,
            "expected_tests_passed": 30,
            "expected_tests_failed": 0,
            "expected_tests_ignored": 1,
            "expected_test_duplicate_names": [],
            "failed": 0,
            "ignored": 1,
            "passed": 42,
        }
        self.assertEqual(
            classify_runtime(0, False, ignored, True, True),
            "SBF_RUNTIME_EXPECTED_TESTS_NOT_PASSED",
        )

    def test_duplicate_expected_test_fails_even_with_aggregate_passes(self):
        duplicate = {
            "expected_test_count": 31,
            "expected_tests_observed": 31,
            "expected_tests_passed": 30,
            "expected_tests_failed": 0,
            "expected_tests_ignored": 0,
            "expected_test_duplicate_names": ["test_record_delivery_happy_path"],
            "failed": 0,
            "ignored": 0,
            "passed": 42,
        }
        self.assertEqual(
            classify_runtime(0, False, duplicate, True, True),
            "SBF_RUNTIME_EXPECTED_TESTS_NOT_PASSED",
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
