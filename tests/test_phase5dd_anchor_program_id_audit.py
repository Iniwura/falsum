from __future__ import annotations

import unittest

from falsum.phase5dd_anchor_program_id_audit import (
    audit_workspace_texts,
    decoded_base58_length,
    telegraph_response_for_workspace,
)
from falsum.phase5ci_telegraph_response_contract import (
    project_onchain_response,
    validate_onchain_response,
    validate_response,
)

VALID_ID = "11111111111111111111111111111111"
INVALID_LENGTH_ID = "111111111111111111111111111111111"


def workspace_spec() -> dict:
    return {
        "name": "fixture",
        "repository": "example/anchor-app",
        "commit": "a" * 40,
        "license": "Apache-2.0",
        "anchor_path": "Anchor.toml",
        "anchor_blob_sha1": "b" * 40,
        "clusters": ["localnet", "devnet"],
        "programs": [
            {
                "anchor_name": "demo_program",
                "source_path": "programs/demo-program/src/lib.rs",
                "source_blob_sha1": "c" * 40,
            }
        ],
    }


def anchor_text(localnet: str = VALID_ID, devnet: str = VALID_ID) -> str:
    return (
        "[programs.localnet]\n"
        f'demo_program = "{localnet}"\n'
        "\n"
        "[programs.devnet]\n"
        f'demo_program = "{devnet}"\n'
    )


def source_text(program_id: str = VALID_ID) -> str:
    return f'use anchor_lang::prelude::*;\n\ndeclare_id!("{program_id}");\n'


class AnchorProgramIdAuditTests(unittest.TestCase):
    def test_ignores_declare_id_text_in_comments_and_string_literals(self) -> None:
        source = (
            '// declare_id!("comment fake");\n'
            '/* outer /* declare_id!("nested fake"); */ still comment */\n'
            'const EXAMPLE: &str = "declare_id!(\\"ordinary fake\\");";\n'
            'const RAW: &str = r#"declare_id!("raw fake");"#;\n'
            + source_text()
        )
        report = audit_workspace_texts(
            anchor_text(),
            {"demo_program": source},
            workspace_spec(),
        )
        self.assertEqual(report["status"], "CONSISTENT")
        self.assertEqual(report["matching_entries"], 2)
        self.assertEqual(report["mismatched_entries"], 0)

    def test_comment_only_declaration_is_not_accepted(self) -> None:
        with self.assertRaisesRegex(ValueError, "expected exactly one declare_id"):
            audit_workspace_texts(
                anchor_text(),
                {"demo_program": '// declare_id!("' + VALID_ID + '");\n'},
                workspace_spec(),
            )

    def test_rejects_non_literal_or_escaped_declare_id_arguments(self) -> None:
        with self.assertRaisesRegex(ValueError, "plain string literal"):
            audit_workspace_texts(
                anchor_text(),
                {"demo_program": 'declare_id!(concat!("' + VALID_ID + '", ""));\n'},
                workspace_spec(),
            )
        with self.assertRaisesRegex(ValueError, "unescaped Base58 literal"):
            audit_workspace_texts(
                anchor_text(),
                {"demo_program": 'declare_id!("111\\x31");\n'},
                workspace_spec(),
            )

    def test_base58_byte_lengths(self) -> None:
        self.assertEqual(decoded_base58_length(VALID_ID), 32)
        self.assertEqual(decoded_base58_length(INVALID_LENGTH_ID), 33)
        self.assertIsNone(decoded_base58_length("0" + VALID_ID))

    def test_matching_ids_across_clusters_are_consistent(self) -> None:
        report = audit_workspace_texts(
            anchor_text(),
            {"demo_program": source_text()},
            workspace_spec(),
        )
        self.assertEqual(report["status"], "CONSISTENT")
        self.assertEqual(report["program_cluster_entries"], 2)
        self.assertEqual(report["matching_entries"], 2)
        self.assertEqual(report["mismatched_entries"], 0)
        self.assertEqual(report["mismatched_programs"], 0)
        self.assertEqual(report["mismatches"], [])
        self.assertIsNone(telegraph_response_for_workspace(report, workspace_spec()))

    def test_same_program_mismatch_in_two_clusters_is_one_program_finding(self) -> None:
        report = audit_workspace_texts(
            anchor_text(INVALID_LENGTH_ID, INVALID_LENGTH_ID),
            {"demo_program": source_text()},
            workspace_spec(),
        )
        self.assertEqual(report["status"], "MISMATCHES_FOUND")
        self.assertEqual(report["program_cluster_entries"], 2)
        self.assertEqual(report["matching_entries"], 0)
        self.assertEqual(report["mismatched_entries"], 2)
        self.assertEqual(report["mismatched_programs"], 1)
        mismatch = report["mismatches"][0]
        self.assertEqual(mismatch["program"], "demo_program")
        self.assertEqual(mismatch["mismatched_clusters"], ["localnet", "devnet"])
        self.assertEqual(
            [item["config_line"] for item in mismatch["entries"]],
            [2, 5],
        )
        self.assertEqual(mismatch["declared_decoded_bytes"], 32)
        self.assertEqual(mismatch["entries"][0]["configured_decoded_bytes"], 33)

    def test_single_cluster_mismatch_does_not_hide_matching_cluster(self) -> None:
        report = audit_workspace_texts(
            anchor_text(INVALID_LENGTH_ID, VALID_ID),
            {"demo_program": source_text()},
            workspace_spec(),
        )
        self.assertEqual(report["matching_entries"], 1)
        self.assertEqual(report["mismatched_entries"], 1)
        self.assertEqual(report["mismatches"][0]["mismatched_clusters"], ["localnet"])

    def test_invalid_base58_config_is_reported_not_normalized(self) -> None:
        report = audit_workspace_texts(
            anchor_text("0" + VALID_ID, VALID_ID),
            {"demo_program": source_text()},
            workspace_spec(),
        )
        self.assertEqual(report["mismatched_entries"], 1)
        self.assertIsNone(report["mismatches"][0]["entries"][0]["configured_decoded_bytes"])

    def test_telegraph_projection_is_complete_and_never_claims_secure(self) -> None:
        spec = workspace_spec()
        report = audit_workspace_texts(
            anchor_text(INVALID_LENGTH_ID, INVALID_LENGTH_ID),
            {"demo_program": source_text()},
            spec,
        )
        response = telegraph_response_for_workspace(report, spec)
        self.assertIsNotNone(response)
        assert response is not None
        self.assertEqual(response["verdict"], "Needs changes")
        self.assertEqual(response["vulnerability_count"], 1)
        self.assertEqual(len(response["issues"]), 1)
        self.assertIn("not an adjudicated security vulnerability", response["issues"][0]["description"])
        self.assertTrue(validate_response(response)["complete"])
        self.assertTrue(
            validate_onchain_response(project_onchain_response(response))["complete"]
        )

    def test_rejects_missing_cluster_table(self) -> None:
        with self.assertRaisesRegex(ValueError, "cluster tables differ"):
            audit_workspace_texts(
                "[programs.localnet]\n"
                f'demo_program = "{VALID_ID}"\n',
                {"demo_program": source_text()},
                workspace_spec(),
            )

    def test_rejects_unlisted_program_entry(self) -> None:
        text = (
            "[programs.localnet]\n"
            f'demo_program = "{VALID_ID}"\n'
            f'other_program = "{VALID_ID}"\n'
            "\n"
            "[programs.devnet]\n"
            f'demo_program = "{VALID_ID}"\n'
        )
        with self.assertRaisesRegex(ValueError, "entries differ from frozen roster"):
            audit_workspace_texts(text, {"demo_program": source_text()}, workspace_spec())

    def test_rejects_duplicate_declare_id_invocations(self) -> None:
        with self.assertRaisesRegex(ValueError, "expected exactly one declare_id"):
            audit_workspace_texts(
                anchor_text(),
                {
                    "demo_program": source_text()
                    + f'declare_id!("{VALID_ID}");\n'
                },
                workspace_spec(),
            )

    def test_rejects_missing_source_mapping(self) -> None:
        with self.assertRaisesRegex(ValueError, "source text keys differ"):
            audit_workspace_texts(anchor_text(), {}, workspace_spec())


if __name__ == "__main__":
    unittest.main()
