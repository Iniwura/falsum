"""Mocked controls are not new source or paid-intelligence evidence."""
import json
import subprocess
import unittest
from unittest.mock import patch
from falsum import mission14_patch_triage as m
from falsum import phase5au_solana_anchor_evidence as anchor


def case(**changes):
    x = dict(ecosystem="crates.io", package="anchor-lang", reference=anchor.ADVISORY,
             installed_version="1.0.1", candidate_version="1.0.2")
    x.update(changes)
    return x


class Mission14Tests(unittest.TestCase):
    def setUp(self):
        self.audit = dict(original_git_sources_verified=3, original_test_definitions_verified=4,
                          source_bound_matches=12, sources=anchor.protocol()["sources"])

    def run_case(self, **changes):
        with patch.object(anchor, "audit", return_value=self.audit):
            return m.triage(case(**changes))

    def test_candidate_review_never_clearance(self):
        r = self.run_case()
        self.assertEqual(r["installed_action"], "BLOCK_AFFECTED_VERSION")
        self.assertEqual(r["candidate_action"], "REVIEW_PATCH_CANDIDATE")
        self.assertEqual(r["status"], "REVIEW_REQUIRED")
        for k in ("security_clearance", "automatic_remediation_authorized", "deployment_authorized",
                  "payout_authorized", "historical_purchase_replay_verified",
                  "runtime_reexecuted", "deployed_inventory_authenticated", "mission_complete"):
            self.assertIs(r[k], False)

    def test_insufficient_patch(self):
        self.assertEqual(self.run_case(candidate_version="1.0.1")["candidate_action"],
                         "BLOCK_INSUFFICIENT_PATCH")

    def test_fixed_installed_not_clearance(self):
        r = self.run_case(installed_version="1.0.2", candidate_version="1.0.3")
        self.assertEqual(r["status"], "HOLD")
        self.assertEqual(r["reason"], "NO_APPLICABLE_FINDING_FOR_PINNED_ADVISORY")

    def test_invalid_unknown_or_downgrade_does_not_fetch(self):
        for c in (case(package="anchor-spl"), case(ecosystem="npm"), case(reference="unknown"),
                  case(candidate_version="1.0.2-rc.1"), case(installed_version=None),
                  case(candidate_version="1.0.0"), case(candidate_version="^1.0.2"),
                  {**case(), "source_authenticated": True}):
            with patch.object(anchor, "audit") as audit:
                r = m.triage(c)
                self.assertEqual(r["status"], "HOLD")
                self.assertFalse(r["source_authenticated"])
                audit.assert_not_called()

    def test_tampered_source_holds(self):
        r = m.triage(case(), fetch=lambda _: b"tampered")
        self.assertEqual(r["reason"], "PINNED_SOURCE_UNAVAILABLE_OR_INVALID")
        self.assertFalse(r["source_authenticated"])

    def test_missing_source_holds(self):
        def missing(_):
            raise OSError("offline")
        self.assertFalse(m.triage(case(), fetch=missing)["source_authenticated"])

    def test_incomplete_source_report_holds(self):
        self.audit["original_git_sources_verified"] = 2
        self.assertEqual(self.run_case()["reason"], "PINNED_SOURCE_UNAVAILABLE_OR_INVALID")

    def test_historical_replay_scope_mismatch_does_not_invoke_node(self):
        with patch.object(m.subprocess, "run") as run:
            r = m.historical_support(self.run_case(installed_version="1.0.0"), "capture", "out")
            run.assert_not_called()
        self.assertEqual(r["telegraph_status"], "HOLD_HISTORICAL_SCOPE_MISMATCH")

    def test_historical_failure_preserves_independent_triage(self):
        with patch.object(m.subprocess, "run", side_effect=subprocess.CalledProcessError(2, "node")):
            r = m.historical_support(self.run_case(), "capture", "out")
        self.assertFalse(r["historical_purchase_replay_verified"])
        self.assertEqual(r["installed_action"], "BLOCK_AFFECTED_VERSION")

    def test_historical_projection_not_new_purchase(self):
        payload = {"schema":"falsum.mission10.cost-report.v1",
                   "status":"HISTORICAL_PURCHASE_REPLAY_VERIFIED",
                   "classification":"LIVE_SELF_CONTROLLED_HISTORICAL_REPLAY",
                   "intent":"SECURITY_REVIEW_GENERAL",
                   "target":"anchor-lang 1.0.1 / GHSA-c6rc-8jpp-2fgc",
                   "evidence":{"advisory_git_blob":m.BLOB,"historical_transfer_corroborated":True},
                   "purchase":{"receipt_hash":m.RECEIPT,"network":"eip155:84532",
                               "currency":"TEST_USDC","amount_micro":"10000","decision":"REJECT"},
                   "new_paid_request":False}
        with patch.object(m.subprocess, "run", return_value=subprocess.CompletedProcess(
                [], 0, stdout=json.dumps(payload).encode())) as run:
            r = m.historical_support(self.run_case(), "capture", "out")
            self.assertTrue(run.call_args.kwargs["check"])
        self.assertTrue(r["historical_purchase_replay_verified"])
        self.assertTrue(r["historical_purchase"]["same_purchase_as_mission10"])
        self.assertEqual(r["historical_purchase"]["additional_cost_micro"], "0")
        self.assertFalse(r["historical_purchase"]["candidate_version_review_purchased"])
        self.assertFalse(r["mission_complete"])
        payload["purchase"]["decision"] = "ACCEPT"
        with patch.object(m.subprocess, "run", return_value=subprocess.CompletedProcess(
                [], 0, stdout=json.dumps(payload).encode())):
            r = m.historical_support(self.run_case(), "capture", "out")
        self.assertFalse(r["historical_purchase_replay_verified"])


if __name__ == "__main__":
    unittest.main()
