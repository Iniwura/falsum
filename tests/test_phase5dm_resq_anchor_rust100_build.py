import subprocess
import sys
import unittest
from pathlib import Path

from scripts import phase5dm_resq_anchor_rust100_build as m


def observation(category, *, metadata_exit=0, succeeded=False, attempted=False):
    return {
        "first_error_category": category,
        "build_succeeded": succeeded,
        "program_build_attempted": attempted,
        "cargo_metadata_preflight": {"exit_code": metadata_exit},
    }


class Phase5DMClassificationTests(unittest.TestCase):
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
        self.assertIn("host Rust 1.100.1", result.stdout)

    def test_combined_arm_success_requires_actual_binary_validated_success(self):
        original = observation("MALFORMED_PROGRAM_ID")
        id_only = observation("BUILD_OUTPUT_MISSING")
        combined = observation("NONE", succeeded=True, attempted=True)
        self.assertEqual(
            m.classify(original, id_only, combined),
            "WORKSPACE_MEMBERS_BUILD_SUCCEEDED",
        )

    def test_new_host_cargo_metadata_failure_is_explicitly_blocked(self):
        original = observation("MALFORMED_PROGRAM_ID")
        id_only = observation("BUILD_OUTPUT_MISSING")
        combined = observation("OTHER", metadata_exit=101)
        self.assertEqual(
            m.classify(original, id_only, combined),
            "HOST_CARGO_METADATA_BLOCKED",
        )

    def test_program_compilation_failure_is_not_reported_as_success(self):
        original = observation("MALFORMED_PROGRAM_ID")
        id_only = observation("BUILD_OUTPUT_MISSING")
        combined = observation(
            "DEPENDENCY_OR_COMPILER",
            metadata_exit=0,
            attempted=True,
        )
        self.assertEqual(
            m.classify(original, id_only, combined),
            "PROGRAM_BUILD_REACHED_BUT_BLOCKED",
        )

    def test_actual_program_build_progress_takes_precedence_over_preflight_failure(self):
        original = observation("MALFORMED_PROGRAM_ID")
        id_only = observation("BUILD_OUTPUT_MISSING")
        combined = observation(
            "DEPENDENCY_OR_COMPILER",
            metadata_exit=101,
            attempted=True,
        )
        self.assertEqual(
            m.classify(original, id_only, combined),
            "PROGRAM_BUILD_REACHED_BUT_BLOCKED",
        )

    def test_zero_exit_without_binary_remains_non_build(self):
        original = observation("MALFORMED_PROGRAM_ID")
        id_only = observation("BUILD_OUTPUT_MISSING")
        combined = observation("BUILD_OUTPUT_MISSING", metadata_exit=0)
        self.assertEqual(
            m.classify(original, id_only, combined),
            "NO_PROGRAM_OUTPUT_AFTER_MEMBERS",
        )

    def test_unconfirmed_original_id_failure_does_not_claim_correction(self):
        original = observation("OTHER")
        id_only = observation("BUILD_OUTPUT_MISSING")
        combined = observation("DEPENDENCY_OR_COMPILER", attempted=True)
        self.assertEqual(
            m.classify(original, id_only, combined),
            "BASELINE_ID_FAILURE_NOT_CONFIRMED",
        )

    def test_diagnostic_capture_redacts_secrets_urls_and_work_paths(self):
        root = Path("/tmp/phase5dm-private")
        lines = m._diagnostics(
            "error: token=secret-value at https://registry.example/private "
            "/tmp/phase5dm-private/build.rs",
            root,
        )
        self.assertEqual(len(lines), 1)
        self.assertNotIn("secret-value", lines[0])
        self.assertNotIn("https://", lines[0])
        self.assertNotIn("/tmp/phase5dm-private", lines[0])
        self.assertIn("<REDACTED>", lines[0])

    def test_diagnostic_tail_is_bounded_to_eight_lines(self):
        root = Path("/tmp/phase5dm")
        output = "\n".join(f"error: diagnostic {index}" for index in range(12))
        lines = m._diagnostics(output, root)
        self.assertEqual(len(lines), m.DIAGNOSTIC_LIMIT)
        self.assertLessEqual(max(map(len, lines)), m.DIAGNOSTIC_LINE_LIMIT)


if __name__ == "__main__":
    unittest.main()
