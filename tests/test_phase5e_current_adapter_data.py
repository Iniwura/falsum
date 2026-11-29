from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from falsum import phase5e_current_adapter_data as m


class Phase5ECurrentAdapterDataTests(unittest.TestCase):
    def test_clean_label_words_removes_direct_ground_truth_tells(self):
        cleaned = m._clean_label_words("NOT vulnerable as written; this vulnerability is plausible")
        self.assertNotIn("not vulnerable", cleaned.casefold())
        self.assertNotIn("vulnerability", cleaned.casefold())

    def test_answer_contrast_is_not_a_human_authorship_claim(self):
        finding = {
            "id": "fixture-1", "file": "app.py", "location": {"start_line": 10, "end_line": 10},
            "vulnerability_class": "reflected_xss", "is_vulnerable": False,
            "evidence": {"description": "NOT vulnerable as written because the callee is undefined."},
        }
        chosen, rejected, audit = m._answer_pair(finding, "<h5>{{ msg }}</h5>")
        self.assertNotEqual(chosen, rejected)
        self.assertRegex(chosen, r"case fingerprint [0-9a-f]{10}")
        self.assertEqual(chosen.split("case fingerprint ")[1][:10], rejected.split("case fingerprint ")[1][:10])
        self.assertNotIn("NOT vulnerable", chosen)
        self.assertIn("does not establish", chosen)
        self.assertIn("supports a potential", rejected)
        self.assertEqual(audit["preferred_strategy"], "dataflow")

    def test_candidates_are_generated_without_reference_label(self):
        finding = {
            "id": "fixture-2", "file": "templates/login.html",
            "location": {"start_line": 10, "end_line": 10},
            "vulnerability_class": "reflected_xss", "is_vulnerable": False,
            "evidence": {"description": "manual review only"},
        }
        source = "<h5>{{ msg }}</h5>"
        original = finding["is_vulnerable"]
        _, _, audit = m._answer_pair(finding, source)
        self.assertEqual(finding["is_vulnerable"], original)
        self.assertEqual(audit["candidates"]["dataflow"]["status"], "no_issue")
        self.assertEqual(audit["candidates"]["keyword_surface"]["status"], "issue")
        self.assertEqual(audit["preferred_strategy"], "dataflow")

    def test_adjudication_uses_claim_and_action_content_not_strategy_name(self):
        finding = {
            "vulnerability_class": "sql_injection", "is_vulnerable": True,
        }
        good = {"status": "issue", "category": "sql_injection", "action_kind": "remediate"}
        bad = {"status": "no_issue", "category": "sql_injection", "action_kind": "verify"}
        self.assertGreater(
            m._adjudicate_candidate(good, finding)["score"],
            m._adjudicate_candidate(bad, finding)["score"],
        )
        self.assertNotIn("strategy", m._adjudicate_candidate(good, finding)["reasons"])

    def test_tied_claims_are_not_promoted_to_preference_signal(self):
        finding = {
            "id": "fixture-3", "file": "plain.txt",
            "location": {"start_line": 1, "end_line": 1},
            "vulnerability_class": "security_issue", "is_vulnerable": False,
        }
        self.assertIsNone(m._answer_pair(finding, "a harmless literal"))

    def test_reference_labels_are_separate_from_trainer_files(self):
        def row(repo: str, index: int) -> dict:
            return {
                "prompt": f"p{index}", "chosen": "c", "rejected": f"r{index}",
                "source_provenance": {
                    "repo_id": repo, "finding_id": f"f{index}",
                    "ground_truth_sha256": "a" * 64,
                    "human_authored_case": True, "human_authored_answer": False,
                    "eligible_for_anjoman": False,
                },
                "claim_action_audit": {"candidates": {}},
                "_reference": {
                    "repo_id": repo, "finding_id": f"f{index}",
                    "is_vulnerable": index == 0, "vulnerability_class": "sql_injection",
                    "ground_truth_sha256": "a" * 64,
                },
            }
        rows = [row(repo, index) for index, repo in enumerate(("a", "b", "c"))]
        with tempfile.TemporaryDirectory() as directory:
            m.write_outputs(rows, Path(directory), ("a", "b", "c"))
            trainer_text = (Path(directory) / "train.jsonl").read_text(encoding="utf-8")
            reference_text = (Path(directory) / "reference_train.jsonl").read_text(encoding="utf-8")
            self.assertNotIn("is_vulnerable", trainer_text)
            self.assertIn("is_vulnerable", reference_text)

    def test_split_is_repository_disjoint(self):
        def row(repo: str, index: int) -> dict:
            return {
                "prompt": f"p{index}", "chosen": "c", "rejected": f"r{index}",
                "source_provenance": {"repo_id": repo, "human_authored_case": True,
                                      "human_authored_answer": False, "eligible_for_anjoman": False},
            }
        repos = ["a", "b", "c", "d"]
        splits = m.split_rows([row(repo, i) for i, repo in enumerate(repos)], repos)
        self.assertEqual([item["source_provenance"]["repo_id"] for item in splits["validation"]], ["c"])
        self.assertEqual([item["source_provenance"]["repo_id"] for item in splits["holdout"]], ["d"])
        self.assertEqual([item["source_provenance"]["repo_id"] for item in splits["train"]], ["a", "b"])

    def test_build_rows_rejects_non_human_or_commit_drift(self):
        manifest_url = m.REALVULN_MANIFEST_URL
        payloads = {
            manifest_url: {"repo-a": {"authorship": "generated", "commit_sha": "commit"}},
        }
        def fetch(url: str) -> bytes:
            value = payloads[url]
            return value if isinstance(value, bytes) else json.dumps(value).encode()
        with self.assertRaises(m.AdapterDataError):
            m.build_rows(["repo-a"], fetcher=fetch)

    def test_audit_marks_derived_answers_non_eligible(self):
        row = {
            "chosen": "a", "rejected": "b", "prompt": "p",
            "source_provenance": {"repo_id": "a", "human_authored_case": True,
                                  "human_authored_answer": False, "eligible_for_anjoman": False},
        }
        report = m.audit_rows({"train": [row]})
        self.assertTrue(report["human_authored_cases"])
        self.assertFalse(report["human_authored_answers"])
        self.assertFalse(report["anjoman_eligible"])


    def test_explicit_split_plan_is_repository_and_owner_disjoint(self):
        def row(repo: str, owner: str, index: int) -> dict:
            return {
                "prompt": f"p{index}", "chosen": "c", "rejected": f"r{index}",
                "source_provenance": {
                    "repo_id": repo, "source_owner": owner,
                    "human_authored_case": True, "human_authored_answer": False,
                    "eligible_for_anjoman": False,
                },
            }
        repos = ["a", "b", "c", "d"]
        plan = {
            "train": ["a", "b"],
            "validation": ["c"],
            "holdout": ["d"],
        }
        rows = [
            row("a", "train-owner-a", 0),
            row("b", "train-owner-b", 1),
            row("c", "validation-owner", 2),
            row("d", "holdout-owner", 3),
        ]
        splits = m.split_rows(rows, repos, plan)
        self.assertEqual(len(splits["train"]), 2)
        self.assertEqual(len(splits["validation"]), 1)
        self.assertEqual(len(splits["holdout"]), 1)
        report = m.audit_rows(splits)
        self.assertTrue(report["source_owner_split_disjoint"])
        self.assertEqual(report["source_owner_split_overlaps"]["train_vs_holdout"], [])

    def test_explicit_split_plan_rejects_source_owner_overlap(self):
        rows = []
        for repo, owner, index in (
            ("a", "shared-owner", 0),
            ("b", "shared-owner", 1),
            ("c", "holdout-owner", 2),
        ):
            rows.append({
                "prompt": f"p{index}", "chosen": "c", "rejected": f"r{index}",
                "source_provenance": {"repo_id": repo, "source_owner": owner},
            })
        plan = {"train": ["a"], "validation": ["b"], "holdout": ["c"]}
        with self.assertRaises(m.AdapterDataError):
            m.split_rows(rows, ["a", "b", "c"], plan)

    def test_explicit_split_plan_requires_every_frozen_repo_to_produce_rows(self):
        rows = [{
            "prompt": "p0", "chosen": "c", "rejected": "r0",
            "source_provenance": {"repo_id": "a", "source_owner": "owner-a"},
        }, {
            "prompt": "p1", "chosen": "c", "rejected": "r1",
            "source_provenance": {"repo_id": "b", "source_owner": "owner-b"},
        }]
        plan = {"train": ["a"], "validation": ["b"], "holdout": ["c"]}
        with self.assertRaises(m.AdapterDataError):
            m.split_rows(rows, ["a", "b", "c"], plan)

    def test_build_rows_checks_frozen_ground_truth_hash_before_fetching_cases(self):
        payloads = {
            m.REALVULN_MANIFEST_URL: {
                "repos": {},
                "ground_truth_content_hash": "sha256:actual",
            },
        }
        def fetch(url: str) -> bytes:
            return json.dumps(payloads[url]).encode("utf-8")
        with self.assertRaises(m.AdapterDataError):
            m.build_rows(
                ["repo-a"],
                fetcher=fetch,
                expected_ground_truth_hash="sha256:expected",
            )



    def test_frozen_multicluster_protocol_has_owner_disjoint_splits(self):
        protocol_path = Path(__file__).resolve().parents[1] / "data" / "phase5e-expanded-source-disjoint-protocol.json"
        protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
        repositories = protocol["repositories"]
        owners = {source["id"]: source["owner"] for source in repositories}
        plan = protocol["split_plan"]
        self.assertEqual(len(repositories), 26)
        self.assertEqual(protocol["cohort_summary"]["distinct_source_owners"], 18)
        self.assertEqual(len(plan["train"]), 18)
        self.assertEqual(len(plan["validation"]), 4)
        self.assertEqual(len(plan["holdout"]), 4)
        self.assertEqual(set(plan["train"] + plan["validation"] + plan["holdout"]), set(owners))
        owner_sets = {
            name: {owners[repo] for repo in repo_ids}
            for name, repo_ids in plan.items()
        }
        self.assertFalse(owner_sets["train"] & owner_sets["validation"])
        self.assertFalse(owner_sets["train"] & owner_sets["holdout"])
        self.assertFalse(owner_sets["validation"] & owner_sets["holdout"])
        self.assertFalse(protocol["answer_provenance"]["human_authored_answers"])
        self.assertFalse(protocol["answer_provenance"]["eligible_for_anjoman"])
        self.assertFalse(protocol["answer_provenance"]["provider_responses"])



if __name__ == "__main__":
    unittest.main()
