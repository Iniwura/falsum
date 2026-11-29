import hashlib
import unittest

from scripts import phase5dk_resq_anchor_build as m


def observation(code, category, *, malformed=False, signature="same", binaries=None):
    if binaries is None:
        binaries = 1 if code == 0 else 0
    return {
        "exit_code": code,
        "build_succeeded": code == 0 and binaries > 0,
        "first_error_category": category,
        "first_error_signature_sha256": (
            hashlib.sha256(signature.encode()).hexdigest() if signature else None
        ),
        "first_error_excerpt": "sanitized error" if signature else None,
        "malformed_program_id_error": malformed,
        "target_deploy_directory_exists": binaries > 0,
        "program_binary_count": binaries,
    }


class Phase5DKClassificationTests(unittest.TestCase):
    def test_program_id_parse_error_cleared_but_later_build_blocked(self):
        before = observation(1, "MALFORMED_PROGRAM_ID", malformed=True, signature="bad id")
        after = observation(1, "TOOLCHAIN_MISMATCH", signature="cargo mismatch")
        self.assertEqual(
            m.classify(before, after),
            "ID_PARSE_CORRECTED_BUT_BUILD_BLOCKED",
        )

    def test_program_id_blocker_resolved_only_when_after_build_succeeds(self):
        before = observation(1, "MALFORMED_PROGRAM_ID", malformed=True, signature="bad id")
        after = observation(0, "NONE", signature=None)
        self.assertEqual(m.classify(before, after), "ID_BLOCKER_RESOLVED")

    def test_same_successful_build_means_static_only(self):
        before = observation(0, "NONE", signature=None)
        after = observation(0, "NONE", signature=None)
        self.assertEqual(m.classify(before, after), "STATIC_ONLY_NO_BUILD_EFFECT")

    def test_post_patch_failure_after_pre_patch_success_is_regression(self):
        before = observation(0, "NONE", signature=None)
        after = observation(1, "DEPENDENCY_OR_COMPILER", signature="compiler error")
        self.assertEqual(m.classify(before, after), "PATCH_REGRESSION")

    def test_same_toolchain_error_is_not_attributed_to_program_id_patch(self):
        before = observation(1, "TOOLCHAIN_MISMATCH", signature="rust version mismatch")
        after = observation(1, "TOOLCHAIN_MISMATCH", signature="rust version mismatch")
        self.assertEqual(m.classify(before, after), "TOOLCHAIN_MISMATCH")

    def test_same_unrelated_dependency_error_is_separated_from_toolchain(self):
        before = observation(1, "DEPENDENCY_OR_COMPILER", signature="missing native library")
        after = observation(1, "DEPENDENCY_OR_COMPILER", signature="missing native library")
        self.assertEqual(m.classify(before, after), "UNRELATED_BUILD_BLOCKER")

    def test_different_errors_remain_inconclusive(self):
        before = observation(1, "DEPENDENCY_OR_COMPILER", signature="missing library a")
        after = observation(1, "DEPENDENCY_OR_COMPILER", signature="missing library b")
        self.assertEqual(m.classify(before, after), "INCONCLUSIVE")

    def test_timeout_is_not_misreported_as_a_build_blocker_correction(self):
        before = observation(1, "MALFORMED_PROGRAM_ID", malformed=True, signature="bad id")
        after = observation(None, "TIMEOUT", signature="timeout")
        self.assertEqual(m.classify(before, after), "INCONCLUSIVE")

    def test_unknown_after_error_is_not_called_a_cleared_build_blocker(self):
        before = observation(1, "MALFORMED_PROGRAM_ID", malformed=True, signature="bad id")
        after = observation(1, "OTHER", signature="unclassified failure")
        self.assertEqual(m.classify(before, after), "INCONCLUSIVE")

    def test_missing_binary_after_zero_exit_is_not_called_a_cleared_build_blocker(self):
        before = observation(1, "MALFORMED_PROGRAM_ID", malformed=True, signature="bad id")
        after = observation(1, "BUILD_OUTPUT_MISSING", signature="no binary")
        self.assertEqual(m.classify(before, after), "INCONCLUSIVE")

    def test_zero_exit_without_binary_is_not_a_successful_build(self):
        before = observation(1, "MALFORMED_PROGRAM_ID", malformed=True, signature="bad id")
        after = observation(0, "BUILD_OUTPUT_MISSING", signature=None, binaries=0)
        self.assertFalse(after["build_succeeded"])
        self.assertEqual(m.classify(before, after), "INCONCLUSIVE")

    def test_error_excerpt_redacts_urls_and_credentials(self):
        from pathlib import Path
        excerpt = m._normalise_error_line(
            "error: https://example.invalid/path token=private /tmp/build/output",
            Path("/tmp/build"),
        )
        self.assertNotIn("example.invalid", excerpt)
        self.assertNotIn("private", excerpt)
        self.assertNotIn("/tmp/build", excerpt)
        self.assertIn("<URL>", excerpt)
        self.assertIn("<REDACTED>", excerpt)

    def test_malformed_program_id_patterns_are_narrow(self):
        self.assertTrue(m.ID_ERROR_RE.search("Error: failed to parse program id"))
        self.assertTrue(m.ID_ERROR_RE.search("invalid base58 public key"))
        self.assertFalse(m.ID_ERROR_RE.search("warning: program id was configured"))
        self.assertFalse(m.ID_ERROR_RE.search("error[E0308]: mismatched types"))

    def test_toolchain_patterns_do_not_absorb_generic_compiler_errors(self):
        self.assertTrue(m.TOOLCHAIN_RE.search("requires rustc 1.80 or newer"))
        self.assertTrue(m.TOOLCHAIN_RE.search("error: no such command: build-sbf"))
        self.assertFalse(m.TOOLCHAIN_RE.search("package anchor-lang depends on incompatible solana versions"))
        self.assertFalse(m.TOOLCHAIN_RE.search("error[E0308]: mismatched types"))
        self.assertTrue(m.DEPENDENCY_RE.search("error[E0308]: mismatched types"))


class Phase5DKPinnedRustProfileTests(unittest.TestCase):
    def test_exact_stable_179_profile_is_accepted(self):
        m._require_pinned_rust_profile(
            "rustc 1.79.0 (129f3b996 2024-06-10)",
            "1.79.0-x86_64-unknown-linux-gnu (default)",
        )

    def test_moving_latest_stable_is_rejected(self):
        with self.assertRaises(m.BuildHarnessError):
            m._require_pinned_rust_profile(
                "rustc 1.100.1 (20ddd0171 2026-11-25)",
                "stable-x86_64-unknown-linux-gnu",
            )

    def test_wrong_active_toolchain_is_rejected_even_with_old_rustc_text(self):
        with self.assertRaises(m.BuildHarnessError):
            m._require_pinned_rust_profile(
                "rustc 1.79.0 (129f3b996 2024-06-10)",
                "stable-x86_64-unknown-linux-gnu",
            )


if __name__ == "__main__":
    unittest.main()
