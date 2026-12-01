import copy
import json
import unittest

from falsum import phase5au_solana_anchor_evidence as anchor
from falsum import phase5bb_acp_security_acceptance as gate
from falsum import phase5bd_acp_provider_prepare as provider
from falsum import phase5be_acp_provider_events as events
from falsum.phase5aj_cross_app_evidence import source_bytes


class ProviderEventTests(unittest.TestCase):
    wallet = "0x" + "9" * 40
    buyer = "0x" + "1" * 40

    @classmethod
    def setUpClass(cls):
        cls.raw = source_bytes(next(s for s in anchor.protocol()["sources"]
                                   if s["key"] == "reviewed_advisory"))

    def bundle(self, claim="APPLICABLE", custody=True):
        report_job = dict(schema=gate.SCHEMA, chain_id=84532, job_id="12",
                          intent="SECURITY_REVIEW_GENERAL",
                          target=dict(ecosystem="crates.io", package="anchor-lang",
                                      version="1.0.1", reference=anchor.ADVISORY))
        affected = claim == "APPLICABLE"
        response = dict(claim=claim, verdict="Insecure" if affected else "Secure",
                        vulnerability_count=int(affected),
                        issues=["Scoped advisory"] if affected else [],
                        summary="Scoped applicability claim.")
        report = dict(schema=gate.SCHEMA, chain_id=84532, job_id="12",
                      target=copy.deepcopy(report_job["target"]), claim=claim,
                      response=response, receipt_hash="0x" + "2" * 64)
        trusted = (dict(status="CALLER_VERIFIED", job_digest=gate.digest(report_job),
                        response_digest=gate.digest(response),
                        receipt_hash=report["receipt_hash"],
                        intent=report_job["intent"]) if custody else None)
        requirement = dict(schema=provider.REQUEST_SCHEMA, offering=provider.OFFERING,
                            report_job=report_job, report=report)
        history_entries = [
            {"kind": "system", "event": {"type": "job.created", "client": self.buyer,
                                               "provider": self.wallet, "evaluator": self.buyer}},
            {"kind": "message", "from": self.buyer, "contentType": "requirement",
             "content": json.dumps(requirement)},
            {"kind": "system", "event": {"type": "budget.set", "amount": 0.01}},
            {"kind": "system", "event": {"type": "job.funded", "client": self.buyer,
                                               "amount": 0.01}},
        ]
        history = {"protocol": "v2", "status": "funded", "chainId": 84532,
                   "jobId": "42", "entryCount": len(history_entries),
                   "entries": history_entries}
        def envelope(entry, status, tools):
            return {"jobId": "42", "chainId": 84532, "status": status,
                    "roles": ["provider"], "availableTools": tools,
                    "entry": entry}
        raw_events = [
            envelope({"kind": "system", "onChainJobId": "42", "chainId": 84532,
                      "event": {"type": "job.created", "jobId": "42",
                                 "client": self.buyer, "provider": self.wallet,
                                 "evaluator": self.buyer}},
                     "open", []),
            envelope({"kind": "message", "onChainJobId": "42", "chainId": 84532,
                      "from": self.buyer, "contentType": "requirement",
                      "content": json.dumps(requirement)}, "open", ["setBudget"]),
            envelope({"kind": "system", "onChainJobId": "42", "chainId": 84532,
                      "event": {"type": "budget.set", "jobId": "42", "amount": 0.01}},
                     "budget_set", []),
            envelope({"kind": "system", "onChainJobId": "42", "chainId": 84532,
                      "event": {"type": "job.funded", "jobId": "42",
                                 "client": self.buyer, "amount": 0.01}},
                     "funded", ["submit"]),
        ]
        return raw_events, history, trusted

    def execute(self, claim="APPLICABLE", custody=True):
        raw_events, history, trusted = self.bundle(claim, custody)
        return events.plan_events(
            raw_events,
            provider_wallet=self.wallet,
            histories={(84532, "42"): history},
            custodies={(84532, "42"): trusted},
            advisory_bytes=self.raw,
        )

    def test_accept_reject_hold(self):
        self.assertEqual(self.execute()[1]["action"], "READY_FOR_BUDGET")
        self.assertEqual(self.execute()[3]["action"], "READY_TO_SUBMIT")
        self.assertEqual(self.execute()[3]["recommendation"], "ACCEPT")
        self.assertEqual(self.execute("INAPPLICABLE")[3]["recommendation"], "REJECT")
        self.assertEqual(self.execute(custody=False)[3]["recommendation"], "HOLD")


    def test_requirement_must_follow_job_created(self):
        raw_events, history, trusted = self.bundle()
        raw_events[0], raw_events[1] = raw_events[1], raw_events[0]
        plans = events.plan_events(raw_events, provider_wallet=self.wallet,
                                   histories={(84532, "42"): history},
                                   custodies={(84532, "42"): trusted},
                                   advisory_bytes=self.raw)
        self.assertEqual(plans[0]["reason"], "REQUIREMENT_BEFORE_JOB_CREATED")
        self.assertEqual(plans[1]["action"], "WAIT_FOR_REQUIREMENT")

    def test_job_created_binds_provider_buyer_and_evaluator(self):
        raw_events, history, trusted = self.bundle()
        raw_events[0]["entry"]["event"]["provider"] = "0x" + "8" * 40
        plans = events.plan_events(raw_events, provider_wallet=self.wallet,
                                   histories={(84532, "42"): history},
                                   custodies={(84532, "42"): trusted},
                                   advisory_bytes=self.raw)
        self.assertEqual(plans[0]["reason"], "PROVIDER_IDENTITY_MISMATCH")

        raw_events, history, trusted = self.bundle()
        raw_events[0]["entry"]["event"]["client"] = "not-an-address"
        plans = events.plan_events(raw_events, provider_wallet=self.wallet,
                                   histories={(84532, "42"): history},
                                   custodies={(84532, "42"): trusted},
                                   advisory_bytes=self.raw)
        self.assertTrue(plans[0]["reason"].startswith("INVALID_JOB_PARTICIPANT:"))

        raw_events, history, trusted = self.bundle()
        raw_events[0]["entry"]["event"]["evaluator"] = "not-an-address"
        plans = events.plan_events(raw_events, provider_wallet=self.wallet,
                                   histories={(84532, "42"): history},
                                   custodies={(84532, "42"): trusted},
                                   advisory_bytes=self.raw)
        self.assertTrue(plans[0]["reason"].startswith("INVALID_JOB_PARTICIPANT:"))

        raw_events, history, trusted = self.bundle()
        raw_events[0]["entry"]["event"]["client"] = "0x" + "0" * 40
        plans = events.plan_events(raw_events, provider_wallet=self.wallet,
                                   histories={(84532, "42"): history},
                                   custodies={(84532, "42"): trusted},
                                   advisory_bytes=self.raw)
        self.assertTrue(plans[0]["reason"].startswith("INVALID_JOB_PARTICIPANT:"))

    def test_budget_and_funding_amounts_must_match(self):
        raw_events, history, trusted = self.bundle()
        raw_events[2]["entry"]["event"]["amount"] = 0.02
        plans = events.plan_events(raw_events, provider_wallet=self.wallet,
                                   histories={(84532, "42"): history},
                                   custodies={(84532, "42"): trusted},
                                   advisory_bytes=self.raw)
        self.assertEqual(plans[2]["reason"], "BUDGET_AMOUNT_OUTSIDE_APPROVED_CAP")

        raw_events, history, trusted = self.bundle()
        raw_events[3]["entry"]["event"]["amount"] = 0.02
        plans = events.plan_events(raw_events, provider_wallet=self.wallet,
                                   histories={(84532, "42"): history},
                                   custodies={(84532, "42"): trusted},
                                   advisory_bytes=self.raw)
        self.assertEqual(plans[3]["reason"], "FUNDED_AMOUNT_OUTSIDE_APPROVED_CAP")

        raw_events, history, trusted = self.bundle()
        raw_events[2]["entry"]["event"]["amount"] = 0.01
        raw_events[3]["entry"]["event"]["amount"] = 0.02
        plans = events.plan_events(raw_events, provider_wallet=self.wallet,
                                   histories={(84532, "42"): history},
                                   custodies={(84532, "42"): trusted},
                                   advisory_bytes=self.raw)
        self.assertEqual(plans[3]["reason"], "FUNDED_AMOUNT_OUTSIDE_APPROVED_CAP")

        raw_events, history, trusted = self.bundle()
        raw_events[3]["entry"]["event"]["client"] = "0x" + "8" * 40
        plans = events.plan_events(raw_events, provider_wallet=self.wallet,
                                   histories={(84532, "42"): history},
                                   custodies={(84532, "42"): trusted},
                                   advisory_bytes=self.raw)
        self.assertEqual(plans[3]["reason"], "FUNDED_BUYER_MISMATCH")

        raw_events, history, trusted = self.bundle()
        raw_events[2]["entry"]["event"]["amount"] = 0
        plans = events.plan_events(raw_events, provider_wallet=self.wallet,
                                   histories={(84532, "42"): history},
                                   custodies={(84532, "42"): trusted},
                                   advisory_bytes=self.raw)
        self.assertEqual(plans[2]["reason"], "BUDGET_AMOUNT_INVALID")

    def test_nested_event_identity_must_match_session_envelope(self):
        raw_events, history, trusted = self.bundle()
        raw_events[0]["entry"]["chainId"] = 1
        plans = events.plan_events(raw_events, provider_wallet=self.wallet,
                                   histories={(84532, "42"): history},
                                   custodies={(84532, "42"): trusted},
                                   advisory_bytes=self.raw)
        self.assertTrue(plans[0]["reason"].startswith(
            "INVALID_EVENT:entry chain id mismatch"))

        raw_events, history, trusted = self.bundle()
        raw_events[0]["entry"]["onChainJobId"] = "43"
        plans = events.plan_events(raw_events, provider_wallet=self.wallet,
                                   histories={(84532, "42"): history},
                                   custodies={(84532, "42"): trusted},
                                   advisory_bytes=self.raw)
        self.assertTrue(plans[0]["reason"].startswith(
            "INVALID_EVENT:entry job id mismatch"))

        raw_events, history, trusted = self.bundle()
        del raw_events[0]["entry"]["chainId"]
        plans = events.plan_events(raw_events, provider_wallet=self.wallet,
                                   histories={(84532, "42"): history},
                                   custodies={(84532, "42"): trusted},
                                   advisory_bytes=self.raw)
        self.assertTrue(plans[0]["reason"].startswith(
            "INVALID_EVENT:entry chain id mismatch"))

        raw_events, history, trusted = self.bundle()
        del raw_events[0]["entry"]["onChainJobId"]
        plans = events.plan_events(raw_events, provider_wallet=self.wallet,
                                   histories={(84532, "42"): history},
                                   custodies={(84532, "42"): trusted},
                                   advisory_bytes=self.raw)
        self.assertTrue(plans[0]["reason"].startswith(
            "INVALID_EVENT:entry job id mismatch"))

        raw_events, history, trusted = self.bundle()
        del raw_events[0]["entry"]["event"]["jobId"]
        plans = events.plan_events(raw_events, provider_wallet=self.wallet,
                                   histories={(84532, "42"): history},
                                   custodies={(84532, "42"): trusted},
                                   advisory_bytes=self.raw)
        self.assertTrue(plans[0]["reason"].startswith(
            "INVALID_EVENT:event job id mismatch"))

    def test_buyer_must_be_distinct_from_provider(self):
        raw_events, history, trusted = self.bundle()
        raw_events[0]["entry"]["event"]["client"] = self.wallet
        plans = events.plan_events(raw_events, provider_wallet=self.wallet,
                                   histories={(84532, "42"): history},
                                   custodies={(84532, "42"): trusted},
                                   advisory_bytes=self.raw)
        self.assertEqual(plans[0]["reason"],
                         "BUYER_AND_PROVIDER_MUST_BE_DISTINCT")

        raw_events, history, trusted = self.bundle()
        raw_events[0]["entry"]["event"]["evaluator"] = self.wallet
        plans = events.plan_events(raw_events, provider_wallet=self.wallet,
                                   histories={(84532, "42"): history},
                                   custodies={(84532, "42"): trusted},
                                   advisory_bytes=self.raw)
        self.assertEqual(plans[0]["reason"],
                         "EVALUATOR_AND_PROVIDER_MUST_BE_DISTINCT")

    def test_set_budget_tool_must_be_authorized(self):
        raw_events, history, trusted = self.bundle()
        raw_events[1]["availableTools"] = []
        plans = events.plan_events(raw_events, provider_wallet=self.wallet,
                                   histories={(84532, "42"): history},
                                   custodies={(84532, "42"): trusted},
                                   advisory_bytes=self.raw)
        self.assertEqual(plans[1]["reason"],
                         "SET_BUDGET_TOOL_NOT_AUTHORIZED_BY_EVENT")

    def test_session_status_must_match_event_lifecycle(self):
        raw_events, history, trusted = self.bundle()
        raw_events[2]["status"] = "funded"
        plans = events.plan_events(raw_events, provider_wallet=self.wallet,
                                   histories={(84532, "42"): history},
                                   custodies={(84532, "42"): trusted},
                                   advisory_bytes=self.raw)
        self.assertTrue(plans[2]["reason"].startswith(
            "INVALID_EVENT:session status mismatch for budget.set"))

        raw_events, history, trusted = self.bundle()
        raw_events[1]["status"] = "funded"
        plans = events.plan_events(raw_events, provider_wallet=self.wallet,
                                   histories={(84532, "42"): history},
                                   custodies={(84532, "42"): trusted},
                                   advisory_bytes=self.raw)
        self.assertTrue(plans[1]["reason"].startswith(
            "INVALID_EVENT:requirement message outside open job status"))

    def test_legacy_event_envelopes_are_rejected(self):
        raw_events, history, trusted = self.bundle()
        raw_events[0]["legacy"] = True
        plans = events.plan_events(raw_events, provider_wallet=self.wallet,
                                   histories={(84532, "42"): history},
                                   custodies={(84532, "42"): trusted},
                                   advisory_bytes=self.raw)
        self.assertTrue(plans[0]["reason"].startswith(
            "INVALID_EVENT:legacy event envelopes are unsupported"))

    def test_non_provider_message_role_is_held(self):
        raw_events, history, trusted = self.bundle()
        raw_events[1]["roles"] = ["client"]
        plans = events.plan_events(raw_events, provider_wallet=self.wallet,
                                   histories={(84532, "42"): history},
                                   custodies={(84532, "42"): trusted},
                                   advisory_bytes=self.raw)
        self.assertEqual(plans[1]["reason"], "PROVIDER_ROLE_NOT_PRESENT")

    def test_terminal_and_submission_order_is_enforced(self):
        raw_events, history, trusted = self.bundle()
        submitted = {"jobId": "42", "chainId": 84532, "status": "submitted",
                     "roles": ["provider"], "availableTools": [],
                     "entry": {"kind": "system", "onChainJobId": "42", "chainId": 84532,
                               "event": {"type": "job.submitted", "jobId": "42",
                                         "provider": self.wallet}}}
        completed = {"jobId": "42", "chainId": 84532, "status": "completed",
                     "roles": ["provider"], "availableTools": [],
                     "entry": {"kind": "system", "onChainJobId": "42", "chainId": 84532,
                               "event": {"type": "job.completed", "jobId": "42",
                                         "evaluator": self.buyer}}}
        expired = {"jobId": "42", "chainId": 84532, "status": "expired",
                   "roles": ["provider"], "availableTools": [],
                   "entry": {"kind": "system", "onChainJobId": "42", "chainId": 84532,
                             "event": {"type": "job.expired", "jobId": "42"}}}
        plans = events.plan_events(raw_events + [submitted, completed, expired],
                                   provider_wallet=self.wallet,
                                   histories={(84532, "42"): history},
                                   custodies={(84532, "42"): trusted},
                                   advisory_bytes=self.raw)
        self.assertEqual(plans[4]["action"], "WAIT_FOR_OUTCOME")
        self.assertEqual(plans[5]["action"], "CLOSE")
        self.assertEqual(plans[6]["reason"], "EVENT_AFTER_TERMINAL")

        raw_events, history, trusted = self.bundle()
        plans = events.plan_events(raw_events + [completed],
                                   provider_wallet=self.wallet,
                                   histories={(84532, "42"): history},
                                   custodies={(84532, "42"): trusted},
                                   advisory_bytes=self.raw)
        self.assertEqual(plans[-1]["reason"], "COMPLETED_BEFORE_SUBMISSION")

    def test_submission_requires_successful_preparation(self):
        raw_events, history, trusted = self.bundle()
        submitted = {"jobId": "42", "chainId": 84532, "status": "submitted",
                     "roles": ["provider"], "availableTools": [],
                     "entry": {"kind": "system", "onChainJobId": "42", "chainId": 84532,
                               "event": {"type": "job.submitted", "jobId": "42",
                                         "provider": self.wallet}}}
        plans = events.plan_events(raw_events + [submitted],
                                   provider_wallet=self.wallet,
                                   histories={},
                                   custodies={(84532, "42"): trusted},
                                   advisory_bytes=self.raw)
        self.assertEqual(plans[3]["reason"], "AUTHENTICATED_HISTORY_REQUIRED")
        self.assertEqual(plans[4]["reason"], "SUBMITTED_BEFORE_PREPARATION")

    def test_designated_evaluator_can_reject(self):
        raw_events, history, trusted = self.bundle()
        evaluator = "0x" + "3" * 40
        raw_events[0]["entry"]["event"]["evaluator"] = evaluator
        history["entries"][0]["event"]["evaluator"] = evaluator
        submitted = {"jobId": "42", "chainId": 84532, "status": "submitted",
                     "roles": ["provider"], "availableTools": [],
                     "entry": {"kind": "system", "onChainJobId": "42", "chainId": 84532,
                               "event": {"type": "job.submitted", "jobId": "42",
                                         "provider": self.wallet}}}
        rejected = {"jobId": "42", "chainId": 84532, "status": "rejected",
                    "roles": ["provider"], "availableTools": [],
                    "entry": {"kind": "system", "onChainJobId": "42", "chainId": 84532,
                              "event": {"type": "job.rejected", "jobId": "42",
                                        "rejector": evaluator}}}
        plans = events.plan_events(raw_events + [submitted, rejected],
                                   provider_wallet=self.wallet,
                                   histories={(84532, "42"): history},
                                   custodies={(84532, "42"): trusted},
                                   advisory_bytes=self.raw)
        self.assertEqual(plans[4]["action"], "WAIT_FOR_OUTCOME")
        self.assertEqual(plans[5]["action"], "CLOSE")

    def test_no_mutation_is_executed(self):
        for plan in self.execute():
            self.assertFalse(plan["mutation_executed"])

    def test_safety_controls(self):
        raw_events, history, trusted = self.bundle()
        raw_events[1]["entry"]["content"] = "{}"
        plans = events.plan_events(raw_events, provider_wallet=self.wallet,
                                   histories={(84532, "42"): history},
                                   custodies={(84532, "42"): trusted},
                                   advisory_bytes=self.raw)
        self.assertEqual(plans[1]["action"], "HOLD")
        raw_events, history, trusted = self.bundle()
        raw_events[3]["availableTools"] = []
        plans = events.plan_events(raw_events, provider_wallet=self.wallet,
                                   histories={(84532, "42"): history},
                                   custodies={(84532, "42"): trusted},
                                   advisory_bytes=self.raw)
        self.assertEqual(plans[3]["reason"], "SUBMIT_TOOL_NOT_AUTHORIZED_BY_EVENT")


if __name__ == "__main__":
    unittest.main()
