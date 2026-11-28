import hashlib
import unittest

from falsum.phase5cp_ironbee_prompt_reconstruction import (
    is_text_path,
    load_protocol,
    parse_dataset_rules,
    parse_settings,
    reconstruct_prompt,
    should_fetch_content,
)


class Phase5CPPromptReconstructionTests(unittest.TestCase):
    def test_frozen_protocol_and_upstream_settings(self):
        protocol = load_protocol()
        self.assertEqual(protocol["source_roster"]["source_pr_count"], 7)
        self.assertEqual(
            protocol["dataset"]["commit"],
            "d7300e86b568dad527f501f50510ab5bdbff3bb5",
        )
        runs = """prompt:
  file_chars_max: 60000
  files_chars_budget: 500000
  patch_chars_max: 40000
"""
        self.assertEqual(
            parse_settings(runs, protocol["dataset"]["run_settings"]),
            {"file_chars_max": 60000, "files_chars_budget": 500000,
             "patch_chars_max": 40000},
        )

    def test_prompt_reconstruction_preserves_file_order_and_patch_only(self):
        pr = {
            "title": "T",
            "body": "Description",
            "base": {"sha": "a" * 40},
            "head": {"sha": "b" * 40},
        }
        files = [
            {
                "path": "a.py", "status": "modified", "additions": 1,
                "deletions": 0, "previous_path": None,
                "patch": "@@ -1 +1 @@\n-old\n+new", "content": "x\n",
            },
            {
                "path": "b.py", "status": "added", "additions": 1,
                "deletions": 0, "previous_path": None,
                "patch": "@@ -0,0 +1 @@\n+z", "content": None,
            },
        ]
        template = (
            "{title}|{repo}|{language}|{base_sha}|{head_sha}|{description}|{file_count}\n"
            "{file_table}\n{files}"
        )
        settings = {
            "file_chars_max": 10,
            "files_chars_budget": 10,
            "patch_chars_max": 100,
        }
        result = reconstruct_prompt(
            pr, files, "fixture", "Python", "SYS", template, settings,
        )
        tick = chr(96)
        fence = tick * 3
        file_table = "\n".join([
            "| file | status | +/- | shown as |",
            "|---|---|---|---|",
            f"| {tick}a.py{tick} | modified | +1/-0 | full content + diff |",
            f"| {tick}b.py{tick} | added | +1/-0 | diff only |",
        ])
        file_sections = "\n\n".join([
            "\n\n".join([
                f"### {tick}a.py{tick} (modified, +1/-0)",
                "Full content at the head (line numbers on the left):",
                fence + "\n1 | x\n2 | \n" + fence,
                "Unified diff:",
                fence + "diff\n@@ -1 +1 @@\n-old\n+new\n" + fence,
            ]),
            "\n\n".join([
                f"### {tick}b.py{tick} (added, +1/-0)",
                "Unified diff:",
                fence + "diff\n@@ -0,0 +1 @@\n+z\n" + fence,
            ]),
        ])
        expected_user = template.format(
            title="T", repo="fixture", language="Python",
            base_sha="a" * 40, head_sha="b" * 40,
            description="Description", file_count=2,
            file_table=file_table, files=file_sections,
        )
        expected_prompt = "SYS\n\x00\n" + expected_user
        self.assertEqual(result["patch_only"], ["b.py"])
        self.assertEqual(result["cut_patches"], [])
        self.assertEqual(result["file_count"], 2)
        self.assertEqual(result["full_content_file_count"], 1)
        self.assertEqual(result["chars"], len("SYS") + len(expected_user))
        self.assertEqual(
            result["sha256"],
            hashlib.sha256(expected_prompt.encode("utf-8")).hexdigest(),
        )

    def test_pinned_dataset_builder_excludes_lockfiles_and_non_text_paths(self):
        source = '''
CONTENT_MAX_BYTES = 1000000
BINARY_EXT = {".lock", ".snap", ".png"}
'''
        protocol = {
            "dataset": {"dataset_content_max_bytes": 1000000},
            "reconstruction": {"binary_extensions": [".lock", ".snap", ".png"]},
        }
        extensions = parse_dataset_rules(source, protocol)
        self.assertFalse(is_text_path("Gemfile_rails4.lock", extensions))
        self.assertTrue(is_text_path("handler.rb", extensions))
        self.assertFalse(should_fetch_content({
            "filename": "Gemfile_rails4.lock", "status": "modified",
            "patch": "@@ -1 +1 @@", "changes": 7, "additions": 7,
        }, extensions))
        self.assertFalse(should_fetch_content({
            "filename": "handler.rb", "status": "removed",
            "patch": "@@ -1 +0,0 @@", "changes": 1, "additions": 0,
        }, extensions))
        self.assertFalse(should_fetch_content({
            "filename": "handler.rb", "status": "modified",
            "patch": None, "changes": 5, "additions": 0,
        }, extensions))
        self.assertTrue(should_fetch_content({
            "filename": "handler.rb", "status": "modified",
            "patch": "@@ -1 +1 @@", "changes": 5, "additions": 1,
        }, extensions))

    def test_unicode_character_budget_uses_codepoints(self):
        pr = {
            "title": "T", "body": "", "base": {"sha": "a" * 40},
            "head": {"sha": "b" * 40},
        }
        files = [{
            "path": "unicode.txt", "status": "modified", "additions": 0,
            "deletions": 0, "previous_path": None, "patch": "@@",
            "content": "é" * 3,
        }]
        result = reconstruct_prompt(
            pr, files, "fixture", "Text", "S",
            "{title}|{repo}|{language}|{base_sha}|{head_sha}|{description}|{file_count}|{file_table}|{files}",
            {"file_chars_max": 3, "files_chars_budget": 3, "patch_chars_max": 100},
        )
        self.assertEqual(result["full_content_file_count"], 1)
        self.assertEqual(result["patch_only"], [])


if __name__ == "__main__":
    unittest.main()
