import hashlib
import json
from collections import Counter
from pathlib import Path
from urllib.parse import quote
import unittest

ROOT = Path(__file__).resolve().parents[1]
TRIAGE = ROOT / "data/phase5ea-resq-owner-static-triage-2026-11-30.json"


def canonical_sha256(value):
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


class ResQOwnerStaticTriageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(TRIAGE.read_text(encoding="utf-8"))

    def reconstruct_original_queue(self):
        rows = []
        for item in self.data["decisions"]:
            path, line = item["path"], item["line"]
            rows.append({
                "finding_id": item["finding_id"],
                "source_url": f"https://github.com/{self.data['source_repo']}/blob/{self.data['source_commit']}/{quote(path, safe='/')}#L{line}",
                "source_blob": item["source_blob"],
                "path": path,
                "line": line,
                "rule": item["rule"],
                "review_status": "UNREVIEWED",
            })
        return sorted(rows, key=lambda row: row["finding_id"])

    def test_original_queue_identity_and_digest_are_preserved(self):
        queue = self.reconstruct_original_queue()
        self.assertEqual(len(queue), 39)
        self.assertEqual(canonical_sha256(queue), self.data["queue_sha256"])
        self.assertEqual(self.data["source_commit"], "76ac2d3765b7d5defa403c1b141e898782b4c923")
        self.assertEqual(self.data["scanner_commit"], "98df9dda6f5c1572c0cb785b3e2048b6a1be52da")

    def test_every_finding_has_one_nonempty_evidence_backed_decision(self):
        decisions = self.data["decisions"]
        ids = [item["finding_id"] for item in decisions]
        self.assertEqual(len(ids), 39)
        self.assertEqual(len(set(ids)), 39)
        for item in decisions:
            self.assertIn(item["decision"], {"supported", "contradicted", "insufficient_evidence"})
            self.assertTrue(item["rationale"].strip())
            self.assertTrue(item["source_evidence"].strip())
            self.assertEqual(len(item["source_blob"]), 40)
            self.assertGreater(item["line"], 0)

    def test_decision_accounting_is_explicit_and_conservative(self):
        counts = Counter(item["decision"] for item in self.data["decisions"])
        self.assertEqual(counts["contradicted"], 35)
        self.assertEqual(counts["insufficient_evidence"], 4)
        self.assertEqual(counts["supported"], 0)
        self.assertEqual(self.data["decision_counts"], dict(counts))

    def test_no_independence_or_security_clearance_is_claimed(self):
        self.assertFalse(self.data["reviewer_identity_verified"])
        self.assertFalse(self.data["reviewer_independence_verified"])
        self.assertFalse(self.data["security_clearance"])
        self.assertFalse(self.data["accuracy_claimed"])

    def test_clock_runtime_context_keeps_four_cases_unresolved(self):
        context = self.data["clock_sysvar_runtime_context"]
        self.assertEqual(context["pinned_dependency_versions"], {
            "solana_program": "4.1.0", "solana_runtime": "3.1.10"
        })
        self.assertIn("does not establish a universal absolute i64 bound", context["conclusion"])
        self.assertIn("checked_add/checked_sub", context["conclusion"])

    def test_submission_accounting_is_complete_but_not_independent(self):
        result = self.data["validator_accounting"]
        self.assertTrue(result["complete"])
        self.assertEqual(result["missing"], 0)
        self.assertEqual(result["counts"], {"contradicted": 35, "insufficient_evidence": 4})
        self.assertFalse(result["reviewer_identity_verified"])
        self.assertFalse(result["reviewer_independence_verified"])
        self.assertFalse(result["security_clearance"])
        self.assertFalse(result["accuracy_claimed"])

    def test_unflagged_source_scope_and_existing_config_cross_reference_are_preserved(self):
        scope = self.data["unflagged_source_scope_review"]
        self.assertEqual(len(scope["files"]), 6)
        self.assertIn("No additional security issue identified", scope["result"])
        self.assertTrue(any("not a representative negative sample" in x for x in scope["limitations"]))
        related = self.data["related_existing_configuration_evidence"]
        self.assertEqual(related["classification"], "PREVIOUSLY_DOCUMENTED_CONFIGURATION_MISMATCH_CORROBORATED_NOT_NEW")
        self.assertEqual(related["anchor_id_decoded_bytes"], 33)
        self.assertEqual(related["declared_id_decoded_bytes"], 32)
        self.assertIn("not a new finding", related["note"])

    def test_four_clock_arithmetic_cases_remain_unresolved(self):
        unresolved = [x for x in self.data["decisions"] if x["decision"] == "insufficient_evidence"]
        anchors = {(x["path"], x["line"]) for x in unresolved}
        self.assertEqual(anchors, {
            ("resq-airspace/src/instructions/record_crossing.rs", 89),
            ("resq-airspace/src/instructions/record_crossing.rs", 93),
            ("resq-delivery/src/instructions/record_delivery.rs", 76),
            ("resq-delivery/src/instructions/record_delivery.rs", 80),
        })


if __name__ == "__main__":
    unittest.main()
