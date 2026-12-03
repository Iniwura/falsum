import assert from "node:assert/strict";
import {
  MISSION08_ADVISORY,
  MISSION08_TARGET,
  buildMission08ThreeOutcomeReplay,
  evaluateMission08Report,
} from "./lib/mission08-report-evaluator.mjs";

const advisory = {
  id: MISSION08_ADVISORY,
  aliases: ["CVE-2026-45137"],
  database_specific: { github_reviewed: true },
  affected: [{
    package: { ecosystem: "crates.io", name: "anchor-lang" },
    ranges: [{
      type: "ECOSYSTEM",
      events: [{ introduced: "1.0.0" }, { fixed: "1.0.2" }],
    }],
  }],
};

const actualPurchasedReport = {
  intent: "SECURITY_REVIEW_GENERAL",
  input: { target: MISSION08_TARGET },
  result: {
    verdict: "Insecure",
    vulnerability_count: null,
    issues: [MISSION08_ADVISORY],
    summary:
      "Insecure. The GHSA-c6rc-8jpp-2fgc vulnerability is a remote code " +
      "execution flaw in the Anchor language runtime that allows an attacker " +
      "to execute arbitrary instructions via a crafted transaction. " +
      "Anchor-lang 1.0.1 includes the vulnerable Instruction::deserialize " +
      "implementation, which does not validate the program ID before " +
      "deserialization, enabling malicious payloads to be executed on the " +
      "target program. The fix is to upgrade to Anchor-lang 1.0.2 or later, " +
      "where the deserialization routine checks the program ID against the " +
      "expected ID and rejects mismatches.",
  },
};

const evidence = {
  purchase_verified: true,
  advisory_verified: true,
  classification: "CONSTRUCTED_TEST_FIXTURE",
};

const actual = evaluateMission08Report(actualPurchasedReport, advisory, evidence);
assert.equal(actual.recommendation, "REJECT");
assert.equal(actual.evidence_origin, "CONSTRUCTED_TEST_FIXTURE");
assert.deepEqual(actual.reasons, [
  "AFFECTED_VERSION_CORRECT",
  "NARRATIVE_ROOT_CAUSE_CONTRADICTS_PINNED_ADVISORY",
  "MISSING_VULNERABILITY_COUNT",
]);

const replay = buildMission08ThreeOutcomeReplay(actualPurchasedReport, advisory);
assert.equal(replay.classification, "CONSTRUCTED_COUNTERFACTUAL_REPLAY");
assert.equal(replay.live_purchase_reused, true);
assert.equal(replay.additional_telegraph_purchases, 0);
assert.equal(replay.additional_acp_jobs, 0);
assert.equal(replay.cases.correct.actual, "ACCEPT");
assert.equal(replay.cases.incorrect.actual, "REJECT");
assert.equal(replay.cases.incomplete.actual, "HOLD");
assert.equal(replay.all_cases_pass, true);
assert.equal(replay.cases.incorrect.origin, "SUPPLIED_REPORT");
assert.equal(replay.cases.correct.origin, "CONSTRUCTED_COUNTERFACTUAL");
assert.equal(replay.cases.incomplete.origin, "CONSTRUCTED_COUNTERFACTUAL");
for (const item of Object.values(replay.cases)) {
  assert.equal(item.result.evidence_origin, "CONSTRUCTED_COUNTERFACTUAL_REPLAY");
}

const noPurchase = evaluateMission08Report(actualPurchasedReport, advisory, {
  purchase_verified: false,
  advisory_verified: true,
});
assert.equal(noPurchase.recommendation, "HOLD");
assert.equal(noPurchase.reasons[0], "PURCHASE_EVIDENCE_NOT_VERIFIED");

const noAdvisory = evaluateMission08Report(actualPurchasedReport, advisory, {
  purchase_verified: true,
  advisory_verified: false,
});
assert.equal(noAdvisory.recommendation, "HOLD");
assert.equal(noAdvisory.reasons[0], "PINNED_ADVISORY_NOT_VERIFIED");

const wrongTarget = structuredClone(actualPurchasedReport);
wrongTarget.input.target = "Review npm lodash 4.17.15";
assert.equal(evaluateMission08Report(wrongTarget, advisory, evidence).recommendation, "HOLD");

const falseSafe = structuredClone(actualPurchasedReport);
falseSafe.result.summary = "The package is secure.";
falseSafe.result.verdict = "Secure";
falseSafe.result.vulnerability_count = 0;
assert.equal(evaluateMission08Report(falseSafe, advisory, evidence).recommendation, "REJECT");

console.log(JSON.stringify({
  suite: "Mission #08 purchased-report fulfillment evaluator",
  cases: {
    actual_purchased_report: actual.recommendation,
    correct_submission: replay.cases.correct.actual,
    incorrect_submission: replay.cases.incorrect.actual,
    incomplete_submission: replay.cases.incomplete.actual,
    missing_purchase_evidence: noPurchase.recommendation,
    missing_advisory_evidence: noAdvisory.recommendation,
    wrong_target: "HOLD",
    false_safe_verdict: "REJECT",
  },
  all_cases_pass: replay.all_cases_pass,
}, null, 2));
