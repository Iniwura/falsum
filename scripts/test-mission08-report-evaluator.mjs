import assert from "node:assert/strict";
import {
  MISSION08_ADVISORY,
  MISSION08_ADVISORY_BLOB,
  MISSION08_ADVISORY_URL,
  MISSION08_FIXED_VERSION,
  MISSION08_ROOT_CAUSE,
  MISSION08_TARGET,
  buildMission08ThreeOutcomeReplay,
  evaluateMission08ProviderFulfillment,
  evaluateMission08Report,
  mission08ReplayMatchesJob,
} from "./lib/mission08-report-evaluator.mjs";

const MISSION08_BUYER = "0x811b2fc84d52683716973790f8470aadba44b9da";
const MISSION08_PROVIDER = "0x012501f623e8a45c0de5716d1228d2b61f1b3a0c";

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

const telegraphReport = {
  intent: "SECURITY_REVIEW_GENERAL",
  input: { target: MISSION08_TARGET },
  signal_hash: "0xc6001731a0bc4b02d9c65e1f61a7b71228f07d2eab3dfa1f15c63572e94d4ee6",
  cost_usd_total: 0.01,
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
      "expected ID and rejects mismatches. Additionally, enforce program ID " +
      "whitelisting in the client code and enable the anchor-lang security " +
      "hardening flags (--deny-warnings, --deny-unsafe). This patch removes " +
      "the deserialization flaw and prevents arbitrary code execution.",
  },
};

const requirement = {
  schema: "falsum.acp.live-signal.request.v1",
  offering: "verifySecurityReport",
  ecosystem: "crates.io",
  package: "anchor-lang",
  version: "1.0.1",
  advisory: MISSION08_ADVISORY,
  security_report: telegraphReport.result,
  telegraph_purchase: {
    receipt_hash: "0x6e7bd620a4289fcf8080f63aa788f45caf719ec1926d8496c92bba1c19831177",
    tx_hash: "0x3e452d79b21e116daf3612458cdd61ed756b23a3337db057201f798e01161611",
    signal_hash: "0xc6001731a0bc4b02d9c65e1f61a7b71228f07d2eab3dfa1f15c63572e94d4ee6",
    result_id: "44e27ae2-c49c-4e38-bfb8-9b6f02d4a1db",
    network: "eip155:84532",
    amount_uusdc: "10000",
    request_sha256: "27fec1e82b8a4aab3a930a0092f33f9e63d07e604474fe4526408ec57d750386",
    response_sha256: "917f9b2a39469bd52b45fa65e8f80cf5492489ea9d7f06d2ef8c2ba98056ed5a",
  },
  classification: "LIVE_SELF_CONTROLLED",
};

const providerDeliverable = {
  schema: "falsum.telegraph.live-signal-evaluation.v1",
  classification: "LIVE_SELF_CONTROLLED",
  decision: "REJECT",
  decision_scope: "single reviewed Anchor advisory; explicit known narrative contradiction, not general-purpose semantic evaluation",
  applicability: "APPLICABLE",
  reasons: [
    "AFFECTED_VERSION_CORRECT",
    "NARRATIVE_ROOT_CAUSE_CONTRADICTS_PINNED_ADVISORY",
    "MISSING_VULNERABILITY_COUNT",
  ],
  correct_root_cause: "Typed Program<System> account validation bypass; not an Instruction::deserialize bug.",
  fixed_version: MISSION08_FIXED_VERSION,
  original_vulnerability_count: null,
  source: MISSION08_ADVISORY_URL,
  source_git_blob: MISSION08_ADVISORY_BLOB,
  signal_endpoint_reported_verified: true,
  independent_keccak_recomputation: false,
  receipt_miner: "6121",
  response_miner: "9002",
  miner_id_mapping_verified: false,
  transfer_confirmed_by_rpc: true,
  receipt_hash: requirement.telegraph_purchase.receipt_hash,
  transaction_hash: requirement.telegraph_purchase.tx_hash,
  signal_hash: requirement.telegraph_purchase.signal_hash,
  result_id: requirement.telegraph_purchase.result_id,
  request_sha256: requirement.telegraph_purchase.request_sha256,
  response_sha256: requirement.telegraph_purchase.response_sha256,
  signal_sha256: "b0c41d9003eb7115fabd875ee40902abb0b81532e7276897c00d1a47a68cb91a",
  rpc_sha256: "2a8c37a7ed254f9112353e1b421690663dc70ec023c4449a9c12b9430ffe55ae",
  security_clearance: false,
  automatic_settlement_authorized: false,
  live_acp_job_verified: false,
};

const jobContext = {
  chain_id: 8453,
  job_id: "83120",
  buyer: MISSION08_BUYER,
  provider: MISSION08_PROVIDER,
  evaluator: MISSION08_BUYER,
};

const evidence = {
  purchase_verified: true,
  advisory_verified: true,
  classification: "CONSTRUCTED_TEST_FIXTURE",
  post_hoc: true,
  receipt_miner: "6121",
  response_miner: "9002",
  signal_sha256: providerDeliverable.signal_sha256,
  rpc_sha256: providerDeliverable.rpc_sha256,
};

const reportDecision = evaluateMission08Report(telegraphReport, advisory, evidence);
assert.equal(reportDecision.recommendation, "REJECT");
assert.deepEqual(reportDecision.reasons, [
  "AFFECTED_VERSION_CORRECT",
  "NARRATIVE_ROOT_CAUSE_CONTRADICTS_PINNED_ADVISORY",
  "MISSING_VULNERABILITY_COUNT",
]);

const corroboratedReport = structuredClone(telegraphReport);
corroboratedReport.result.verdict = "Insecure";
corroboratedReport.result.vulnerability_count = 1;
corroboratedReport.result.summary =
  `${MISSION08_ROOT_CAUSE}; fixed in 1.0.2.`;
assert.equal(
  evaluateMission08Report(corroboratedReport, advisory, evidence).recommendation,
  "ACCEPT",
);

const longerFixedVersion = structuredClone(corroboratedReport);
longerFixedVersion.result.summary = longerFixedVersion.result.summary.replace(
  "1.0.2.",
  "1.0.20.",
);
assert.equal(
  evaluateMission08Report(longerFixedVersion, advisory, evidence).recommendation,
  "HOLD",
);

const fulfillment = evaluateMission08ProviderFulfillment({
  jobContext,
  requirement,
  deliverable: providerDeliverable,
  telegraphReport,
  advisory,
  evidence,
});
assert.equal(fulfillment.recommendation, "ACCEPT");
assert.equal(fulfillment.underlying_report_recommendation, "REJECT");
assert.equal(fulfillment.job_context_matched, true);
assert.equal(fulfillment.acp_history_authenticated, false);
assert.equal(fulfillment.automatic_settlement_authorized, false);
assert.equal(fulfillment.security_clearance, false);
assert.equal(fulfillment.post_hoc_replay, true);
assert.equal(fulfillment.same_owner_self_controlled, true);

const externalJobContext = {
  chain_id: 8453,
  job_id: "90001",
  buyer: "0xaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  provider: "0xbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
  evaluator: "0xaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
};
const externalRequirement = { ...requirement, classification: "LIVE_EXTERNAL" };
const externalDeliverable = { ...providerDeliverable, classification: "LIVE_EXTERNAL" };
const externalEvidence = { ...evidence, post_hoc: false };
const externalFulfillment = evaluateMission08ProviderFulfillment({
  jobContext: externalJobContext,
  requirement: externalRequirement,
  deliverable: externalDeliverable,
  telegraphReport,
  advisory,
  evidence: externalEvidence,
});
assert.equal(externalFulfillment.recommendation, "ACCEPT");
assert.equal(externalFulfillment.same_owner_self_controlled, false);
assert.equal(externalFulfillment.post_hoc_replay, false);

const externalFalseAcceptance = structuredClone(externalDeliverable);
externalFalseAcceptance.decision = "ACCEPT";
const externalRejected = evaluateMission08ProviderFulfillment({
  jobContext: externalJobContext,
  requirement: externalRequirement,
  deliverable: externalFalseAcceptance,
  telegraphReport,
  advisory,
  evidence: externalEvidence,
});
assert.equal(externalRejected.recommendation, "REJECT");
assert.equal(externalRejected.post_hoc_replay, false);

const externalIncomplete = structuredClone(externalDeliverable);
delete externalIncomplete.response_sha256;
const externalHeld = evaluateMission08ProviderFulfillment({
  jobContext: externalJobContext,
  requirement: externalRequirement,
  deliverable: externalIncomplete,
  telegraphReport,
  advisory,
  evidence: externalEvidence,
});
assert.equal(externalHeld.recommendation, "HOLD");
assert.equal(externalHeld.post_hoc_replay, false);

const replay = buildMission08ThreeOutcomeReplay({
  jobContext,
  requirement,
  deliverable: providerDeliverable,
  telegraphReport,
  advisory,
  evidence,
});
assert.equal(replay.classification, "CONSTRUCTED_TEST_FIXTURE_WITH_COUNTERFACTUALS");
assert.equal(replay.actual_provider_fulfillment, "ACCEPT");
assert.equal(replay.underlying_telegraph_report_recommendation, "REJECT");
assert.equal(replay.additional_telegraph_purchases, 0);
assert.equal(replay.additional_acp_jobs, 0);
assert.equal(replay.cases.correct.actual, "ACCEPT");
assert.equal(replay.cases.incorrect.actual, "REJECT");
assert.equal(replay.cases.incomplete.actual, "HOLD");
assert.equal(replay.all_cases_pass, true);
assert.equal(replay.cases.correct.origin, "CONSTRUCTED_TEST_FIXTURE");
assert.equal(replay.cases.incorrect.origin, "CONSTRUCTED_COUNTERFACTUAL");
assert.equal(replay.cases.incomplete.origin, "CONSTRUCTED_COUNTERFACTUAL");
assert.equal(mission08ReplayMatchesJob(replay, "83120", 8453), true);
assert.equal(mission08ReplayMatchesJob(replay, "90001", 8453), false);
assert.equal(mission08ReplayMatchesJob(replay, "83120", 1), false);

const falseAcceptance = structuredClone(providerDeliverable);
falseAcceptance.decision = "ACCEPT";
assert.equal(evaluateMission08ProviderFulfillment({
  jobContext, requirement, deliverable: falseAcceptance, telegraphReport, advisory, evidence,
}).recommendation, "REJECT");

const falseRootCause = structuredClone(providerDeliverable);
falseRootCause.correct_root_cause = "Instruction::deserialize bug";
assert.equal(evaluateMission08ProviderFulfillment({
  jobContext, requirement, deliverable: falseRootCause, telegraphReport, advisory, evidence,
}).recommendation, "REJECT");

const incomplete = structuredClone(providerDeliverable);
delete incomplete.response_sha256;
assert.equal(evaluateMission08ProviderFulfillment({
  jobContext, requirement, deliverable: incomplete, telegraphReport, advisory, evidence,
}).recommendation, "HOLD");

const nullProvenanceDeliverable = {
  ...providerDeliverable,
  signal_sha256: null,
  rpc_sha256: null,
  receipt_miner: null,
  response_miner: null,
};
const nullProvenanceEvidence = {
  ...evidence,
  signal_sha256: null,
  rpc_sha256: null,
  receipt_miner: null,
  response_miner: null,
};
const nullProvenance = evaluateMission08ProviderFulfillment({
  jobContext, requirement, deliverable: nullProvenanceDeliverable,
  telegraphReport, advisory, evidence: nullProvenanceEvidence,
});
assert.equal(nullProvenance.recommendation, "HOLD");
assert.equal(nullProvenance.reasons[0], "PROVIDER_PROVENANCE_FIELDS_MISSING_OR_MALFORMED");

const malformedDigest = evaluateMission08ProviderFulfillment({
  jobContext, requirement,
  deliverable: { ...providerDeliverable, signal_sha256: "not-a-digest" },
  telegraphReport, advisory, evidence,
});
assert.equal(malformedDigest.recommendation, "HOLD");

const emptyMiner = evaluateMission08ProviderFulfillment({
  jobContext, requirement,
  deliverable: { ...providerDeliverable, receipt_miner: "   " },
  telegraphReport, advisory, evidence,
});
assert.equal(emptyMiner.recommendation, "HOLD");

const missingPurchase = evaluateMission08ProviderFulfillment({
  jobContext, requirement, deliverable: providerDeliverable, telegraphReport, advisory,
  evidence: { ...evidence, purchase_verified: false },
});
assert.equal(missingPurchase.recommendation, "HOLD");
assert.equal(missingPurchase.reasons[0], "PURCHASE_EVIDENCE_NOT_VERIFIED");

const missingAdvisory = evaluateMission08ProviderFulfillment({
  jobContext, requirement, deliverable: providerDeliverable, telegraphReport, advisory,
  evidence: { ...evidence, advisory_verified: false },
});
assert.equal(missingAdvisory.recommendation, "HOLD");
assert.equal(missingAdvisory.reasons[0], "PINNED_ADVISORY_NOT_VERIFIED");

const wrongBuyer = { ...jobContext, buyer: jobContext.provider };
assert.equal(evaluateMission08ProviderFulfillment({
  jobContext: wrongBuyer, requirement, deliverable: providerDeliverable, telegraphReport, advisory, evidence,
}).recommendation, "HOLD");

const wrongSignalBinding = structuredClone(requirement);
wrongSignalBinding.telegraph_purchase.signal_hash = "0x" + "0".repeat(64);
assert.equal(evaluateMission08ProviderFulfillment({
  jobContext, requirement: wrongSignalBinding, deliverable: providerDeliverable,
  telegraphReport, advisory, evidence,
}).recommendation, "HOLD");

const tamperedRequirement = structuredClone(requirement);
tamperedRequirement.telegraph_purchase.response_sha256 = "0".repeat(64);
assert.equal(evaluateMission08ProviderFulfillment({
  jobContext, requirement: tamperedRequirement, deliverable: providerDeliverable,
  telegraphReport, advisory, evidence,
}).recommendation, "HOLD");

console.log(JSON.stringify({
  suite: "Mission #08 independent ACP job-fulfillment evaluator",
  underlying_telegraph_report: reportDecision.recommendation,
  provider_job_fulfillment: fulfillment.recommendation,
  cases: {
    correct_provider_submission: replay.cases.correct.actual,
    incorrect_provider_submission: replay.cases.incorrect.actual,
    incomplete_provider_submission: replay.cases.incomplete.actual,
    missing_purchase_evidence: missingPurchase.recommendation,
    missing_advisory_evidence: missingAdvisory.recommendation,
    wrong_buyer_identity: "HOLD",
    tampered_purchase_binding: "HOLD",
  },
  all_cases_pass: replay.all_cases_pass,
}, null, 2));
