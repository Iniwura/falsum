/**
 * Mission #08 evaluator for the live Telegraph-to-ACP security-review job.
 *
 * The underlying Telegraph report is evaluated separately from the provider's
 * fulfillment of the outer ACP job. A REJECT decision on the Telegraph report
 * can be the correct fulfillment of FALSUM's purchased verification service.
 *
 * This is deliberately bounded to the pinned Anchor advisory and Job 83120.
 * It is not a general-purpose due-diligence or semantic evaluation engine.
 */

export const MISSION08_TARGET =
  "Review anchor-lang 1.0.1 for GHSA-c6rc-8jpp-2fgc applicability";
export const MISSION08_ADVISORY = "GHSA-c6rc-8jpp-2fgc";
export const MISSION08_FIXED_VERSION = "1.0.2";
export const MISSION08_ROOT_CAUSE =
  "Typed Program<System> account validation bypass";
export const MISSION08_ADVISORY_URL =
  "https://raw.githubusercontent.com/github/advisory-database/620ebeed9f80c494459e0d84d9a1d5bbd25c9796/advisories/github-reviewed/2026/05/GHSA-c6rc-8jpp-2fgc/GHSA-c6rc-8jpp-2fgc.json";
export const MISSION08_ADVISORY_BLOB =
  "6330f908c7aedcfb1fb335aee605939e843cebc6";

const REPORT_REASONS = [
  "AFFECTED_VERSION_CORRECT",
  "NARRATIVE_ROOT_CAUSE_CONTRADICTS_PINNED_ADVISORY",
  "MISSING_VULNERABILITY_COUNT",
];
const DECISION_SCOPE =
  "single reviewed Anchor advisory; explicit known narrative contradiction, not general-purpose semantic evaluation";
const REPORT_DELIVERY_FIELDS = [
  "schema", "classification", "decision", "decision_scope", "applicability",
  "reasons", "correct_root_cause", "fixed_version", "original_vulnerability_count",
  "source", "source_git_blob", "signal_endpoint_reported_verified",
  "independent_keccak_recomputation", "receipt_miner", "response_miner",
  "miner_id_mapping_verified", "transfer_confirmed_by_rpc", "receipt_hash",
  "transaction_hash", "signal_hash", "result_id", "request_sha256",
  "response_sha256", "signal_sha256", "rpc_sha256", "security_clearance",
  "automatic_settlement_authorized", "live_acp_job_verified",
];
const REQUIREMENT_FIELDS = [
  "schema", "offering", "ecosystem", "package", "version", "advisory",
  "security_report", "telegraph_purchase", "classification",
];
const PURCHASE_FIELDS = [
  "receipt_hash", "tx_hash", "signal_hash", "result_id", "network",
  "amount_uusdc", "request_sha256", "response_sha256",
];
const JOB_CONTEXT_FIELDS = [
  "chain_id", "job_id", "buyer", "provider", "evaluator",
];
const HASH = /^[0-9a-f]{64}$/;
const ADDRESS = /^0x[0-9a-f]{40}$/i;

function validDigest(value) {
  return typeof value === "string" && HASH.test(value);
}

function validMinerIdentifier(value) {
  if (Number.isSafeInteger(value)) return value > 0;
  return typeof value === "string" && /^[1-9][0-9]*$/.test(value);
}

export function mission08ReplayMatchesJob(replay, expectedJobId, expectedChainId) {
  return replay !== null && typeof replay === "object" && !Array.isArray(replay) &&
    replay.job_id === String(expectedJobId) &&
    replay.chain_id === expectedChainId;
}

function exactKeys(value, fields) {
  return value !== null && typeof value === "object" &&
    !Array.isArray(value) &&
    Object.keys(value).length === fields.length &&
    fields.every(field => Object.hasOwn(value, field));
}

function stable(value) {
  if (Array.isArray(value)) return value.map(stable);
  if (value && typeof value === "object") {
    return Object.fromEntries(Object.keys(value).sort().map(key => [key, stable(value[key])]));
  }
  return value;
}

function same(left, right) {
  return JSON.stringify(stable(left)) === JSON.stringify(stable(right));
}

function validateAdvisory(advisory) {
  if (!advisory || advisory.id !== MISSION08_ADVISORY ||
      !Array.isArray(advisory.aliases) ||
      !advisory.aliases.includes("CVE-2026-45137") ||
      advisory.database_specific?.github_reviewed !== true ||
      !Array.isArray(advisory.affected) || advisory.affected.length !== 1) {
    return false;
  }
  const affected = advisory.affected[0];
  if (affected.package?.ecosystem !== "crates.io" ||
      affected.package?.name !== "anchor-lang" ||
      !Array.isArray(affected.ranges) || affected.ranges.length !== 1) {
    return false;
  }
  const range = affected.ranges[0];
  return range.type === "ECOSYSTEM" &&
    Array.isArray(range.events) &&
    range.events.length === 2 &&
    range.events[0]?.introduced === "1.0.0" &&
    range.events[1]?.fixed === MISSION08_FIXED_VERSION;
}

function isKnownFalseNarrative(summary) {
  return summary.includes("Instruction::deserialize") &&
    summary.includes("deserialization routine checks the program ID") &&
    summary.includes("remote code execution flaw");
}

function isSupportedCorrectNarrative(summary) {
  return summary.includes(MISSION08_ROOT_CAUSE) &&
    /fixed in 1\.0\.2(?=$|[\s,;:!?)]|\.(?!\d))/i.test(summary);
}

function outcome(recommendation, reasons, evidence = {}, extra = {}) {
  return {
    recommendation,
    reasons,
    evidence_origin: evidence.classification || "UNSPECIFIED",
    purchase_evidence_verified: evidence.purchase_verified === true,
    advisory_source_verified: evidence.advisory_verified === true,
    acp_history_authenticated: false,
    automatic_settlement_authorized: false,
    security_clearance: false,
    ...extra,
  };
}

/**
 * Evaluate the purchased Telegraph report itself.
 *
 * purchase_verified means the caller checked the x402 quote, receipt/payment
 * response, public signal and matching Base Sepolia USDC transfer.
 * advisory_verified means the exact pinned GitHub-reviewed advisory bytes
 * matched the frozen Git blob.
 */
export function evaluateMission08Report(report, advisory, evidence = {}) {
  if (evidence.purchase_verified !== true) {
    return outcome("HOLD", ["PURCHASE_EVIDENCE_NOT_VERIFIED"], evidence);
  }
  if (evidence.advisory_verified !== true || !validateAdvisory(advisory)) {
    return outcome("HOLD", ["PINNED_ADVISORY_NOT_VERIFIED"], evidence);
  }
  if (!report || report.intent !== "SECURITY_REVIEW_GENERAL" ||
      report.input?.target !== MISSION08_TARGET ||
      !report.result || typeof report.result !== "object") {
    return outcome("HOLD", ["REPORT_SCOPE_OR_SCHEMA_MISMATCH"], evidence);
  }

  const result = report.result;
  const summary = typeof result.summary === "string" ? result.summary : "";
  const issues = Array.isArray(result.issues) ? result.issues : [];
  const hasAdvisoryReference = issues.includes(MISSION08_ADVISORY);
  const countValid = Number.isInteger(result.vulnerability_count) &&
    result.vulnerability_count >= 0;
  const missing = [];
  if (!summary.trim()) missing.push("MISSING_SUMMARY");
  if (!hasAdvisoryReference) missing.push("MISSING_ADVISORY_REFERENCE");
  if (!countValid) missing.push("MISSING_VULNERABILITY_COUNT");
  if (typeof result.verdict !== "string" || !result.verdict.trim()) {
    missing.push("MISSING_VERDICT");
  }

  if (summary && isKnownFalseNarrative(summary)) {
    const reasons = [
      "AFFECTED_VERSION_CORRECT",
      "NARRATIVE_ROOT_CAUSE_CONTRADICTS_PINNED_ADVISORY",
    ];
    if (!countValid) reasons.push("MISSING_VULNERABILITY_COUNT");
    if (!hasAdvisoryReference) reasons.push("MISSING_ADVISORY_REFERENCE");
    return outcome("REJECT", reasons, evidence, {
      scope: "single pinned Anchor advisory report; known root-cause contradiction",
    });
  }

  if (result.verdict === "Secure" ||
      (countValid && result.vulnerability_count === 0)) {
    return outcome("REJECT", ["VERDICT_CONTRADICTS_AFFECTED_ADVISORY"], evidence);
  }

  if (missing.length) {
    return outcome("HOLD", missing, evidence);
  }

  if (result.verdict !== "Insecure" ||
      !isSupportedCorrectNarrative(summary) ||
      result.vulnerability_count < 1) {
    return outcome("HOLD", ["CLAIM_NOT_FULLY_CORROBORATED_BY_PINNED_ADVISORY"], evidence);
  }

  return outcome("ACCEPT", [
    "AFFECTED_VERSION_CORRECT",
    "ROOT_CAUSE_CORROBORATED_BY_PINNED_ADVISORY",
    "REPORT_COMPLETE",
  ], evidence);
}

/**
 * Buyer-side evaluator: did FALSUM Provider fulfil the actual ACP job bought
 * by FALSUM Buyer? The underlying Telegraph report can correctly be REJECTed
 * while the provider's verification service is correctly ACCEPTed.
 */
export function evaluateMission08ProviderFulfillment({
  jobContext, requirement, deliverable, telegraphReport, advisory, evidence = {},
}) {
  let jobContextMatched = false;
  let reportEvaluation = null;
  const hold = reason => outcome("HOLD", [reason], evidence, {
    underlying_report_recommendation: reportEvaluation?.recommendation ?? null,
    job_context_matched: jobContextMatched,
    post_hoc_replay: evidence.post_hoc === true,
    same_owner_self_controlled: requirement?.classification === "LIVE_SELF_CONTROLLED",
  });
  const reject = reason => outcome("REJECT", [reason], evidence, {
    underlying_report_recommendation: reportEvaluation?.recommendation ?? null,
    job_context_matched: jobContextMatched,
    post_hoc_replay: evidence.post_hoc === true,
    same_owner_self_controlled: requirement?.classification === "LIVE_SELF_CONTROLLED",
  });

  if (evidence.purchase_verified !== true) return hold("PURCHASE_EVIDENCE_NOT_VERIFIED");
  if (evidence.advisory_verified !== true || !validateAdvisory(advisory)) {
    return hold("PINNED_ADVISORY_NOT_VERIFIED");
  }
  if (!exactKeys(jobContext, JOB_CONTEXT_FIELDS) ||
      !Number.isSafeInteger(jobContext.chain_id) || jobContext.chain_id <= 0 ||
      typeof jobContext.job_id !== "string" ||
      !/^[1-9][0-9]{0,77}$/.test(jobContext.job_id) ||
      !ADDRESS.test(jobContext.buyer) || !ADDRESS.test(jobContext.provider) ||
      !ADDRESS.test(jobContext.evaluator) ||
      jobContext.evaluator.toLowerCase() !== jobContext.buyer.toLowerCase() ||
      jobContext.buyer.toLowerCase() === jobContext.provider.toLowerCase()) {
    return hold("ACP_JOB_CONTEXT_MISMATCH");
  }
  jobContextMatched = true;
  if (!exactKeys(requirement, REQUIREMENT_FIELDS) ||
      requirement.schema !== "falsum.acp.live-signal.request.v1" ||
      requirement.offering !== "verifySecurityReport" ||
      requirement.ecosystem !== "crates.io" ||
      requirement.package !== "anchor-lang" ||
      requirement.version !== "1.0.1" ||
      requirement.advisory !== MISSION08_ADVISORY ||
      !["LIVE_SELF_CONTROLLED", "LIVE_EXTERNAL"].includes(requirement.classification) ||
      !exactKeys(requirement.telegraph_purchase, PURCHASE_FIELDS) ||
      !same(requirement.security_report, telegraphReport?.result)) {
    return hold("BUYER_REQUIREMENT_OR_PURCHASE_BINDING_INVALID");
  }
  const purchase = requirement.telegraph_purchase;
  if (purchase.network !== "eip155:84532" || purchase.amount_uusdc !== "10000" ||
      !HASH.test(purchase.request_sha256) || !HASH.test(purchase.response_sha256) ||
      !HASH.test(String(purchase.receipt_hash).replace(/^0x/, "")) ||
      !HASH.test(String(purchase.tx_hash).replace(/^0x/, "")) ||
      !HASH.test(String(purchase.signal_hash).replace(/^0x/, "")) ||
      typeof purchase.result_id !== "string" ||
      !/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(purchase.result_id)) {
    return hold("PURCHASE_BINDING_FIELDS_INCOMPLETE");
  }
  if (purchase.signal_hash !== telegraphReport?.signal_hash ||
      telegraphReport?.cost_usd_total !== 0.01) {
    return hold("PURCHASE_NOT_BOUND_TO_TELEGRAPH_REPORT");
  }

  reportEvaluation = evaluateMission08Report(telegraphReport, advisory, evidence);
  if (reportEvaluation.recommendation === "HOLD") {
    return hold("UNDERLYING_REPORT_EVALUATION_HELD");
  }

  if (!exactKeys(deliverable, REPORT_DELIVERY_FIELDS) ||
      deliverable.schema !== "falsum.telegraph.live-signal-evaluation.v1") {
    return hold("PROVIDER_DELIVERABLE_SCHEMA_OR_COMPLETENESS_INVALID");
  }

  // A false acceptance, altered verdict, incorrect root cause or false source
  // conclusion is a rejected provider submission, not a mere missing field.
  if (deliverable.decision !== reportEvaluation.recommendation ||
      !same(deliverable.reasons, reportEvaluation.reasons) ||
      deliverable.applicability !== "APPLICABLE" ||
      deliverable.correct_root_cause !==
        MISSION08_ROOT_CAUSE + "; not an Instruction::deserialize bug." ||
      deliverable.fixed_version !== MISSION08_FIXED_VERSION ||
      deliverable.original_vulnerability_count !== telegraphReport.result.vulnerability_count) {
    return reject("PROVIDER_REPORT_CONTRADICTS_INDEPENDENT_EVALUATION");
  }

  // Missing or malformed provenance is HOLD even when both sides contain
  // the same null/empty value. Equality alone does not authenticate presence.
  if (!validDigest(deliverable.signal_sha256) ||
      !validDigest(deliverable.rpc_sha256) ||
      !validDigest(evidence.signal_sha256) ||
      !validDigest(evidence.rpc_sha256) ||
      !validMinerIdentifier(deliverable.receipt_miner) ||
      !validMinerIdentifier(deliverable.response_miner) ||
      !validMinerIdentifier(evidence.receipt_miner) ||
      !validMinerIdentifier(evidence.response_miner)) {
    return hold("PROVIDER_PROVENANCE_FIELDS_MISSING_OR_MALFORMED");
  }

  // Missing or mismatched provenance is HOLD: it must not be silently
  // substituted with seller-provided assertions.
  const bound = [
    deliverable.source === MISSION08_ADVISORY_URL,
    deliverable.source_git_blob === MISSION08_ADVISORY_BLOB,
    deliverable.receipt_hash === purchase.receipt_hash,
    deliverable.transaction_hash === purchase.tx_hash,
    deliverable.signal_hash === purchase.signal_hash,
    deliverable.result_id === purchase.result_id,
    deliverable.request_sha256 === purchase.request_sha256,
    deliverable.response_sha256 === purchase.response_sha256,
    deliverable.signal_sha256 === evidence.signal_sha256,
    deliverable.rpc_sha256 === evidence.rpc_sha256,
    String(deliverable.receipt_miner) === String(evidence.receipt_miner),
    String(deliverable.response_miner) === String(evidence.response_miner),
  ];
  if (!bound.every(Boolean)) return hold("PROVIDER_EVIDENCE_NOT_BOUND_TO_PURCHASE");

  if (deliverable.classification !== requirement.classification ||
      deliverable.decision_scope !== DECISION_SCOPE ||
      deliverable.signal_endpoint_reported_verified !== true ||
      deliverable.transfer_confirmed_by_rpc !== true ||
      deliverable.independent_keccak_recomputation !== false ||
      deliverable.miner_id_mapping_verified !== false ||
      deliverable.security_clearance !== false ||
      deliverable.automatic_settlement_authorized !== false ||
      deliverable.live_acp_job_verified !== false) {
    return reject("PROVIDER_LIMITATIONS_OR_CLASSIFICATION_MISREPRESENTED");
  }

  return outcome("ACCEPT", [
    "ACP_BUYER_PROVIDER_JOB_CONTEXT_MATCHED",
    "PURCHASED_TELEGRAPH_REPORT_BOUND_TO_BUYER_REQUIREMENT",
    "PINNED_ADVISORY_SOURCE_VERIFIED",
    "PROVIDER_DECISION_MATCHES_INDEPENDENT_REPORT_EVALUATION",
    "PROVIDER_DELIVERABLE_COMPLETE",
    "UNVERIFIED_LIMITATIONS_EXPLICITLY_DISCLOSED",
  ], evidence, {
    underlying_report_recommendation: reportEvaluation.recommendation,
    job_context_matched: true,
    post_hoc_replay: evidence.post_hoc === true,
    live_acp_job_verified: false,
    same_owner_self_controlled: requirement.classification === "LIVE_SELF_CONTROLLED",
  });
}

/**
 * Replay provider submissions for the already-purchased job. The correct case
 * is the supplied live FALSUM deliverable; incorrect and incomplete cases are
 * controlled counterfactuals. No new Telegraph purchase or ACP job is made.
 */
export function buildMission08ThreeOutcomeReplay({
  jobContext, requirement, deliverable, telegraphReport, advisory, evidence = {},
}) {
  const clone = value => JSON.parse(JSON.stringify(value));
  const correct = clone(deliverable);
  const incorrect = clone(deliverable);
  incorrect.decision = "ACCEPT";
  incorrect.reasons = ["FALSE_ACCEPTANCE"];
  const incomplete = clone(deliverable);
  delete incomplete.response_sha256;

  const liveCapture = evidence.classification === "LIVE_SELF_CONTROLLED_CAPTURE";
  const cases = {
    correct: {
      origin: liveCapture ? "SUPPLIED_LIVE_PROVIDER_DELIVERABLE" : "CONSTRUCTED_TEST_FIXTURE",
      expected: "ACCEPT",
      result: evaluateMission08ProviderFulfillment({
        jobContext, requirement, deliverable: correct, telegraphReport, advisory, evidence,
      }),
    },
    incorrect: {
      origin: "CONSTRUCTED_COUNTERFACTUAL",
      expected: "REJECT",
      result: evaluateMission08ProviderFulfillment({
        jobContext, requirement, deliverable: incorrect, telegraphReport, advisory, evidence,
      }),
    },
    incomplete: {
      origin: "CONSTRUCTED_COUNTERFACTUAL",
      expected: "HOLD",
      result: evaluateMission08ProviderFulfillment({
        jobContext, requirement, deliverable: incomplete, telegraphReport, advisory, evidence,
      }),
    },
  };

  for (const item of Object.values(cases)) {
    item.actual = item.result.recommendation;
    item.pass = item.actual === item.expected;
    item.underlying_report_recommendation = item.result.underlying_report_recommendation;
  }

  return {
    schema: "falsum.mission08.acp-job-fulfillment-replay.v1",
    classification: liveCapture
      ? "POSTHOC_LIVE_SELF_CONTROLLED_WITH_COUNTERFACTUALS"
      : "CONSTRUCTED_TEST_FIXTURE_WITH_COUNTERFACTUALS",
    job_id: jobContext.job_id,
    chain_id: jobContext.chain_id,
    actual_provider_fulfillment: cases.correct.actual,
    underlying_telegraph_report_recommendation: cases.correct.underlying_report_recommendation,
    acp_history_authenticated_by_evaluator: false,
    post_hoc: liveCapture,
    live_purchase_reused: liveCapture,
    additional_telegraph_purchases: 0,
    additional_acp_jobs: 0,
    cases,
    all_cases_pass: Object.values(cases).every(item => item.pass),
    automatic_settlement_authorized: false,
    security_clearance: false,
    limitations: [
      "The correct case reuses the supplied live FALSUM provider deliverable from Job 83120.",
      "Incorrect and incomplete provider submissions are constructed counterfactuals, not additional ACP jobs.",
      "The underlying Telegraph report is REJECTed; the provider's accurate verification service is ACCEPTed.",
      "This is a single-advisory evaluator, not a general-purpose semantic or corporate due-diligence auditor.",
      "The replay is post-hoc; it does not claim that this evaluator ran before the historical buyer completed Job 83120.",
      "ACP event authentication and settlement remain separate read-only verification steps.",
    ],
  };
}
