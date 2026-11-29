import unittest

from falsum.phase5ct_hartel_preflight import build_source_roster, parse_review_url, split_for_repo


class Phase5CTSourceRosterTests(unittest.TestCase):
    def test_parses_public_review_comment_identity(self):
        parsed = parse_review_url(
            "Owner/Repo",
            "https://github.com/Owner/Repo/pull/42#discussion_r123456",
        )
        self.assertEqual(parsed["url_repo"], "Owner/Repo")
        self.assertEqual(parsed["pull_request_number"], 42)
        self.assertEqual(parsed["review_comment_id"], 123456)
        self.assertEqual(parsed["identity_status"], "OK")

    def test_detects_repository_mismatch(self):
        parsed = parse_review_url(
            "Owner/Other",
            "https://github.com/Owner/Repo/pull/42#discussion_r123456",
        )
        self.assertEqual(parsed["identity_status"], "REPOSITORY_MISMATCH")

    def test_repository_split_is_deterministic(self):
        self.assertEqual(split_for_repo("Owner/Repo"), split_for_repo("owner/repo"))
        self.assertIn(split_for_repo("Owner/Repo"), {"train", "validation", "holdout"})

    def test_roster_never_contains_raw_review_text_and_keeps_unclear_separate(self):
        rows = [
            {
                "repo": "Owner/Repo",
                "url": "https://github.com/Owner/Repo/pull/42#discussion_r123456",
                "body": "PRIVATE REVIEW TEXT",
                "tag_pre_qa": "yes",
                "tag_post_qa": "unclear",
                "iteration": 2,
            },
            {
                "repo": "Other/Repo",
                "url": "https://github.com/Other/Repo/pull/7#discussion_r765432",
                "body": "A security finding",
                "tag_pre_qa": "no",
                "tag_post_qa": "yes",
                "iteration": 1,
            },
        ]
        roster, summary = build_source_roster(rows)
        self.assertEqual(len(roster), 2)
        self.assertTrue(any(x["tag_post_qa"] == "unclear" and x["binary_reference"] == "REFERENCE_UNCLEAR" for x in roster))
        self.assertTrue(any(x["tag_post_qa"] == "yes" and x["eligible_for_binary_metrics"] for x in roster))
        self.assertTrue(all("body" not in x for x in roster))
        self.assertNotIn("PRIVATE REVIEW TEXT", str(roster))
        self.assertEqual(summary["rows"], 2)

    def test_duplicate_comment_identity_is_reported(self):
        row = {
            "repo": "Owner/Repo",
            "url": "https://github.com/Owner/Repo/pull/42#discussion_r123456",
            "body": "review",
            "tag_post_qa": "yes",
        }
        _, summary = build_source_roster([row, row])
        self.assertEqual(summary["duplicate_repository_comment_keys"], 1)
        self.assertEqual(summary["duplicate_review_urls"], 1)

    def test_missing_urls_are_not_counted_as_duplicate_urls(self):
        rows = [
            {"repo": "Owner/Repo", "url": "", "body": "a", "tag_post_qa": "yes"},
            {"repo": "Other/Repo", "url": "", "body": "b", "tag_post_qa": "no"},
        ]
        _, summary = build_source_roster(rows)
        self.assertEqual(summary["duplicate_review_urls"], 0)
        self.assertEqual(summary["missing_source_identity_rows"], 2)


if __name__ == "__main__":
    unittest.main()
