"""Constructed stable crates.io OSV regressions; not independent evaluator gold."""
import copy
import unittest

from falsum.osv import version_status


def record():
    return {"id": "GHSA-aaaa-bbbb-cccc", "affected": [{
        "package": {"ecosystem": "crates.io", "name": "fixture-crate"},
        "ranges": [{"type": "ECOSYSTEM", "events": [
            {"introduced": "1.0.0"}, {"fixed": "1.0.2"},
            {"introduced": "2.0.0"}, {"last_affected": "2.1.0"}
        ]}]
    }]}


class StableCrateTests(unittest.TestCase):
    def status(self, version, r=None, package="fixture-crate"):
        return version_status(record() if r is None else r, "crates.io", package, version)

    def test_stable_boundaries(self):
        for version, expected in {
            "0.9.9": "unaffected", "1.0.0": "affected",
            "1.0.1": "affected", "1.0.2": "unaffected",
            "1.9.9": "unaffected", "2.0.0": "affected",
            "2.1.0": "affected", "2.1.1": "unaffected"
        }.items():
            with self.subTest(version=version):
                self.assertEqual(self.status(version), expected)

    def test_zero_sentinel(self):
        r = record()
        r["affected"][0]["ranges"][0]["events"] = [{"introduced": "0"}, {"fixed": "1.0.2"}]
        self.assertEqual(self.status("0.0.1", r), "affected")
        self.assertEqual(self.status("1.0.2", r), "unaffected")

    def test_prerelease_and_build_metadata_abstain(self):
        for version in ("1.0.2-rc.1", "1.0.2+build.1", "v1.0.2", "01.0.2"):
            self.assertEqual(self.status(version), "unknown")

    def test_non_ascii_version_digits_abstain(self):
        # Python's Unicode digit matching/int conversion must not turn a
        # non-SemVer spelling into a determinate crate version verdict.
        for version in ("1.0.1\u0661", "1.0.2\uff11", "1\u0661.0.0"):
            with self.subTest(version=version):
                self.assertEqual(self.status(version), "unknown")

    def test_non_ascii_range_bound_abstains(self):
        r = record()
        r["affected"][0]["ranges"][0]["events"][1]["fixed"] = "1.0.2\u0661"
        self.assertEqual(self.status("1.0.2", r), "unknown")

    def test_nonstable_bound_abstains(self):
        r = record()
        r["affected"][0]["ranges"][0]["events"][1]["fixed"] = "1.0.2-rc.1"
        self.assertEqual(self.status("1.0.2", r), "unknown")

    def test_malformed_range_abstains(self):
        r = record()
        r["affected"][0]["ranges"][0]["events"] = [{"introduced": "2.0.0"}, {"fixed": "1.0.0"}]
        self.assertEqual(self.status("1.5.0", r), "unknown")

    def test_unknown_package_and_unsupported_negative_range(self):
        self.assertEqual(self.status("1.0.1", package="another-crate"), "unknown")
        r = record()
        r["affected"][0]["ranges"].append({"type": "GIT", "events": [{"introduced": "0"}]})
        self.assertEqual(self.status("1.0.2", r), "unknown")
        self.assertEqual(self.status("1.0.1", r), "affected")

    def test_explicit_prerelease_positive_still_allowed(self):
        r = record()
        r["affected"][0]["versions"] = ["1.0.2-rc.1"]
        self.assertEqual(self.status("1.0.2-rc.1", r), "affected")


if __name__ == "__main__":
    unittest.main()
