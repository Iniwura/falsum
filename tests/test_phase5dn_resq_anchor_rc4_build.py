import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import phase5dn_resq_anchor_rc4_build as m


class Phase5DNToolchainTests(unittest.TestCase):
    def test_cli_help_imports_shared_harness_when_executed_by_path(self):
        script = Path(m.__file__).resolve()
        result = subprocess.run(
            [sys.executable, str(script), "--help"],
            cwd=script.parents[1],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Anchor RC4", result.stdout)

    def test_frozen_toolchain_versions_are_explicit(self):
        self.assertEqual(m.HOST_RUST, "1.100.1")
        self.assertEqual(m.ANCHOR_VERSION, "1.0.0-rc.4")
        self.assertEqual(m.ANCHOR_SOURCE_COMMIT, "750b9338820ee5708e21034df3c2ff0864a4936c")
        self.assertEqual(m.SOLANA_VERSION, "3.1.10")

    def test_verification_records_actual_platform_tools_version(self):
        outputs = iter([
            "rustc 1.100.1 (test)",
            "cargo 1.100.1 (test)",
            "1.100.1-x86_64-unknown-linux-gnu (default)",
            "anchor-cli 1.0.0-rc.4",
            "solana-cli 3.1.10",
            "solana-cargo-build-sbf 3.1.10\\nplatform-tools v1.57",
        ])
        env = {
            "FALSUM_ANCHOR_CLI_SOURCE_COMMIT": m.ANCHOR_SOURCE_COMMIT,
            "FALSUM_ANCHOR_CLI_TAG": "v1.0.0-rc.4",
        }
        with patch.object(m, "_checked", side_effect=lambda args, timeout=120: next(outputs)):
            with patch.dict(os.environ, env, clear=False):
                versions = m.verify_toolchain()
        self.assertEqual(versions["sbf_platform_tools"], "1.57")

    def test_wrong_anchor_cli_is_rejected(self):
        outputs = iter([
            "rustc 1.100.1 (test)",
            "cargo 1.100.1 (test)",
            "1.100.1-x86_64-unknown-linux-gnu (default)",
            "anchor-cli 0.30.1",
            "solana-cli 3.1.10",
            "solana-cargo-build-sbf 3.1.10\\nplatform-tools v1.57",
        ])
        env = {
            "FALSUM_ANCHOR_CLI_SOURCE_COMMIT": m.ANCHOR_SOURCE_COMMIT,
            "FALSUM_ANCHOR_CLI_TAG": "v1.0.0-rc.4",
        }
        with patch.object(m, "_checked", side_effect=lambda args, timeout=120: next(outputs)):
            with patch.dict(os.environ, env, clear=False):
                with self.assertRaises(m.Phase5DNError):
                    m.verify_toolchain()


class Phase5DNClassificationTests(unittest.TestCase):
    def test_build_success_requires_binary_validated_observation(self):
        original = {
            "first_error_category": "MALFORMED_PROGRAM_ID",
            "build_succeeded": False,
            "program_build_attempted": False,
            "cargo_metadata_preflight": {"exit_code": 0},
        }
        id_only = {
            "first_error_category": "BUILD_OUTPUT_MISSING",
            "build_succeeded": False,
            "program_build_attempted": False,
            "cargo_metadata_preflight": {"exit_code": 0},
        }
        combined = {
            "first_error_category": "NONE",
            "build_succeeded": True,
            "program_build_attempted": True,
            "cargo_metadata_preflight": {"exit_code": 0},
        }
        self.assertEqual(
            m.classify(combined),
            "WORKSPACE_MEMBERS_BUILD_SUCCEEDED",
        )

    def test_combined_build_success_is_not_hidden_by_a_different_original_error(self):
        combined = {
            "first_error_category": "NONE",
            "build_succeeded": True,
            "program_build_attempted": True,
            "cargo_metadata_preflight": {"exit_code": 0},
        }
        self.assertEqual(m.classify(combined), "WORKSPACE_MEMBERS_BUILD_SUCCEEDED")

    def test_rc4_failure_is_not_promoted_to_build_success(self):
        original = {
            "first_error_category": "MALFORMED_PROGRAM_ID",
            "build_succeeded": False,
            "program_build_attempted": False,
            "cargo_metadata_preflight": {"exit_code": 0},
        }
        id_only = {
            "first_error_category": "BUILD_OUTPUT_MISSING",
            "build_succeeded": False,
            "program_build_attempted": False,
            "cargo_metadata_preflight": {"exit_code": 0},
        }
        combined = {
            "first_error_category": "DEPENDENCY_OR_COMPILER",
            "build_succeeded": False,
            "program_build_attempted": True,
            "cargo_metadata_preflight": {"exit_code": 0},
        }
        self.assertEqual(
            m.classify(combined),
            "PROGRAM_BUILD_REACHED_BUT_BLOCKED",
        )


if __name__ == "__main__":
    unittest.main()
