import unittest
from io import BytesIO
from unittest.mock import patch

from falsum.phase5by_resq_rustsec_advisory_expansion import (
    APPLICABLE, INAPPLICABLE, UNKNOWN, _candidate_status,
)
from falsum.phase5cl_jito_solana_audit_policy import (
    MAX_JITO_SOURCE_BYTES, JitoPolicyError, _confusion, fetch_jito_source_bytes,
    git_blob, load_protocol, parse_affected_functions, parse_clippy_controls,
    parse_lockfile, parse_policy_ids,
)


class Phase5CLJitoAuditPolicyTests(unittest.TestCase):
    def test_jito_fetch_accepts_lockfile_larger_than_shared_fixture_cap(self):
        raw = b"x" * 250_000
        spec = {
            "repo": "jito-foundation/jito-solana",
            "commit": "a" * 40,
            "path": "Cargo.lock",
            "blob": git_blob(raw),
            "key": "Cargo.lock",
        }
        url = ("https://raw.githubusercontent.com/" + spec["repo"] + "/" +
               spec["commit"] + "/" + spec["path"])
        with patch(
            "falsum.phase5cl_jito_solana_audit_policy.urlopen",
            return_value=BytesIO(raw),
        ) as mocked:
            self.assertEqual(fetch_jito_source_bytes(spec), raw)
        mocked.assert_called_once_with(url, timeout=30)

    def test_jito_fetch_rejects_source_above_512_kib(self):
        raw = b"x" * (MAX_JITO_SOURCE_BYTES + 1)
        spec = {
            "repo": "jito-foundation/jito-solana",
            "commit": "a" * 40,
            "path": "Cargo.lock",
            "blob": git_blob(raw),
            "key": "Cargo.lock",
        }
        with patch(
            "falsum.phase5cl_jito_solana_audit_policy.urlopen",
            return_value=BytesIO(raw),
        ):
            with self.assertRaisesRegex(JitoPolicyError, "bounded 512 KiB limit"):
                fetch_jito_source_bytes(spec)

    def test_frozen_source_roster_counts_and_prior_use(self):
        protocol = load_protocol()
        self.assertEqual(protocol["counts"]["lockfiles"], 4)
        self.assertEqual(protocol["counts"]["registry_package_records"], 2877)
        self.assertEqual(protocol["counts"]["lockfile_pair_occurrences"], 27)
        self.assertEqual(protocol["counts"]["unique_package_advisory_pairs"], 10)
        self.assertEqual(protocol["selection"]["previously_used_unique_pairs"], 2)
        self.assertEqual(protocol["selection"]["previously_unused_unique_pairs"], 8)
        self.assertEqual(protocol["selection"]["advisory_ids_without_matching_packages"],
                         ["RUSTSEC-2023-0071"])

    def test_policy_ignore_scopes_are_distinct(self):
        text = """default_cargo_audit_extra_args=(
  --ignore RUSTSEC-2024-0344
  --ignore RUSTSEC-2026-0381
)

xtask_cargo_audit_extra_args=(
  --ignore RUSTSEC-2023-0071
)
"""
        self.assertEqual(
            parse_policy_ids(text),
            [
                ("default", "RUSTSEC-2024-0344"),
                ("default", "RUSTSEC-2026-0381"),
                ("ci/xtask", "RUSTSEC-2023-0071"),
            ],
        )

    def test_lockfile_parser_excludes_path_packages(self):
        raw = b'''[[package]]
name = "example"
version = "1.2.3"
source = "registry+https://github.com/rust-lang/crates.io-index"
checksum = "abc"
dependencies = [
 "dep 2.0.0",
]

[[package]]
name = "local-example"
version = "0.1.0"
dependencies = ["example"]
'''
        packages = parse_lockfile(raw)
        self.assertEqual(set(packages), {("example", "1.2.3")})
        self.assertEqual(packages[("example", "1.2.3")]["checksum"], "abc")

    def test_falsum_semver_candidate_handles_patched_and_unaffected(self):
        self.assertEqual(
            _candidate_status("0.26.11", {
                "patched": [">= 1.0.10"],
                "unaffected": ["= 0.26.11"],
            }),
            INAPPLICABLE,
        )
        self.assertEqual(
            _candidate_status("1.0.10", {
                "patched": [">= 1.0.10"],
                "unaffected": ["= 0.26.11"],
            }),
            INAPPLICABLE,
        )
        self.assertEqual(
            _candidate_status("1.7.2", {"patched": [">= 2.5.9"], "unaffected": []}),
            APPLICABLE,
        )
        self.assertEqual(
            _candidate_status("2.5.9", {"patched": [">= 2.5.9"], "unaffected": []}),
            INAPPLICABLE,
        )

    def test_abstentions_remain_in_primary_denominators(self):
        rows = [
            {"prediction": APPLICABLE, "reference": APPLICABLE},
            {"prediction": INAPPLICABLE, "reference": INAPPLICABLE},
            {"prediction": UNKNOWN, "reference": INAPPLICABLE},
        ]
        result = _confusion(rows, "prediction", "reference")
        self.assertEqual(result["sample_size"], 3)
        self.assertEqual(result["coverage"], 2)
        self.assertEqual(result["abstentions"], 1)
        self.assertEqual(result["false_acceptance_denominator"], 2)
        self.assertEqual(result["false_rejection_denominator"], 1)
        self.assertEqual(result["false_acceptance_rate"], 0.0)
        self.assertEqual(result["false_rejection_rate"], 0.0)


    def test_function_scoped_advisory_metadata_is_preserved(self):
        raw = b"""\x60\x60\x60toml
[advisory]
id = "RUSTSEC-2026-0592"
package = "url"

[affected.functions]
"url::Url::origin" = ["<= 2.5.8"]
"url::quirks::origin" = ["<= 2.5.8"]

[versions]
patched = [">= 2.5.9"]
\x60\x60\x60"""
        self.assertEqual(
            parse_affected_functions(raw),
            {
                "url::Url::origin": ["<= 2.5.8"],
                "url::quirks::origin": ["<= 2.5.8"],
            },
        )


    def test_clippy_blocks_both_function_scoped_url_calls(self):
        methods = parse_clippy_controls("""disallowed-methods = [
  { path = "url::Url::origin", reason = "RUSTSEC-2026-0592" },
  { path = "url::quirks::origin", reason = "RUSTSEC-2026-0592" },
]
""")
        self.assertEqual(
            set(methods),
            {"url::Url::origin", "url::quirks::origin"},
        )
        self.assertTrue(all("RUSTSEC-2026-0592" in reason for reason in methods.values()))

    def test_project_policy_is_not_encoded_as_clean_version_status(self):
        protocol = load_protocol()
        policy_ids = {row["advisory_id"] for row in protocol["policy_ignores"]}
        self.assertIn("RUSTSEC-2026-0592", policy_ids)
        self.assertIn("RUSTSEC-2024-0421", policy_ids)
        # Policy exceptions are separate from FALSUM's version applicability.
        self.assertEqual(
            _candidate_status("1.7.2", {"patched": [">= 2.5.9"], "unaffected": []}),
            APPLICABLE,
        )


if __name__ == "__main__":
    unittest.main()
