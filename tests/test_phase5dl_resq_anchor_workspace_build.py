import subprocess
import sys
import unittest
from pathlib import Path

from scripts import phase5dl_resq_anchor_workspace_build as m


def observation(category, *, succeeded=False, attempted=False):
    return {
        "first_error_category": category,
        "build_succeeded": succeeded,
        "program_build_attempted": attempted,
    }


class Phase5DLClassificationTests(unittest.TestCase):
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
        self.assertIn("three-arm", result.stdout)

    def test_original_id_parse_failure_and_id_only_no_output_reach_combined_arm(self):
        original = observation("MALFORMED_PROGRAM_ID")
        id_only = observation("BUILD_OUTPUT_MISSING")
        combined = observation("DEPENDENCY_OR_COMPILER", attempted=True)
        self.assertEqual(
            m.classify(original, id_only, combined),
            "PROGRAMS_DISCOVERED_BUT_BUILD_BLOCKED",
        )

    def test_combined_build_is_success_only_when_binary_validation_succeeded(self):
        original = observation("MALFORMED_PROGRAM_ID")
        id_only = observation("BUILD_OUTPUT_MISSING")
        combined = observation("NONE", succeeded=True, attempted=True)
        self.assertEqual(
            m.classify(original, id_only, combined),
            "WORKSPACE_MEMBERS_BUILD_SUCCEEDED",
        )

    def test_zero_exit_without_binary_remains_inconclusive(self):
        original = observation("MALFORMED_PROGRAM_ID")
        id_only = observation("BUILD_OUTPUT_MISSING")
        combined = observation("BUILD_OUTPUT_MISSING", succeeded=False)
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

    def test_id_only_arm_must_reproduce_missing_output(self):
        original = observation("MALFORMED_PROGRAM_ID")
        id_only = observation("DEPENDENCY_OR_COMPILER")
        combined = observation("DEPENDENCY_OR_COMPILER", attempted=True)
        self.assertEqual(
            m.classify(original, id_only, combined),
            "ID_ONLY_RESULT_CHANGED_OR_INCONCLUSIVE",
        )

    def test_compiler_error_without_observed_program_build_is_not_called_discovery(self):
        original = observation("MALFORMED_PROGRAM_ID")
        id_only = observation("BUILD_OUTPUT_MISSING")
        combined = observation("DEPENDENCY_OR_COMPILER", attempted=False)
        self.assertEqual(m.classify(original, id_only, combined), "INCONCLUSIVE")

    def test_exact_pubkey_length_error_is_recognized(self):
        self.assertTrue(m.ID_ERROR_RE.search("Error: String is the wrong size"))
        self.assertTrue(m.ID_ERROR_RE.search("failed to parse program id"))
        self.assertFalse(m.ID_ERROR_RE.search("warning: program id configured"))
        self.assertFalse(m.ID_ERROR_RE.search("error[E0308]: mismatched types"))


if __name__ == "__main__":
    unittest.main()
