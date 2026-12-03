/**
 * Mission #08's bounded Security Review report evaluator.
 *
 * This is deliberately specific to the pinned Anchor advisory used by the
 * live Job 83120 demonstration. It is not a general-purpose semantic auditor.
 * The caller must verify the raw Telegraph receipt, payment transfer, signal
 * response and pinned advisory before setting the evidence flags to true.
 */

export const MISSION08_TARGET =
  "Review anchor-lang 1.0.1 for GHSA-c6rc-8jpp-2fgc applicability";
export const MISSION08_ADVISORY = "GHSA-c6rc-8jpp-2fgc";
export const MISSION08_FIXED_VERSION = "1.0.2";
export const MISSION08_ROOT_CAUSE =
  "Typed Program<System> account validation bypass";

function hold(reason, evidence = {}) {
  return {
    recommendation: "HOLD",
    reasons: [reason],
    purchase_evidence_verified: evidence.purchase_verified === true,
    advisory_source_verified: evidence.advisory_verified === true,
    evidence_origin: evidence.classification || "UNSPECIFIED",
    scope: "single pinned Anchor advisory report; not general-purpose semantic evaluation",
    automatic_settlement_authorized: false,
    security_clearance: false,
  };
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
    /fixed in 1\.0\.2/i.test(summary);
}

/**
 * Evaluate a purchased Telegraph report only after caller-side evidence checks.
 *
 * evidence.purchase_verified must mean the caller verified the 402 quote,
 * x402 receipt/payment response, signal response and matching on-chain token
 * transfer. evidence.advisory_verified must mean the pinned advisory bytes
 * were checked against the frozen Git blob identity.
 */
export function evaluateMission08Report(report, advisory, evidence = {}) {
  if (evidence.purchase_verified !== true) {
    return hold("PURCHASE_EVIDENCE_NOT_VERIFIED", evidence);
  }
  if (evidence.advisory_verified !== true || !validateAdvisory(advisory)) {
    return hold("PINNED_ADVISORY_NOT_VERIFIED", evidence);
  }
  if (!report || report.intent !== "SECURITY_REVIEW_GENERAL" ||
      report.input?.target !== MISSION08_TARGET ||
      !report.result || typeof report.result !== "object") {
    return hold("REPORT_SCOPE_OR_SCHEMA_MISMATCH", evidence);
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

  // A known, source-contradicted factual explanation is a rejection even when
  // another required field is also absent. This preserves the live Job 83120
  // outcome: the wrong root cause is explicit; the missing count is separately
  // disclosed rather than silently filled.
  if (summary && isKnownFalseNarrative(summary)) {
    const reasons = [
      "AFFECTED_VERSION_CORRECT",
      "NARRATIVE_ROOT_CAUSE_CONTRADICTS_PINNED_ADVISORY",
    ];
    if (!countValid) reasons.push("MISSING_VULNERABILITY_COUNT");
    if (!hasAdvisoryReference) reasons.push("MISSING_ADVISORY_REFERENCE");
    return {
      recommendation: "REJECT",
      reasons,
      purchase_evidence_verified: true,
      advisory_source_verified: true,
      evidence_origin: evidence.classification || "UNSPECIFIED",
      scope: "single pinned Anchor advisory report; known root-cause contradiction",
      automatic_settlement_authorized: false,
      security_clearance: false,
    };
  }

  if (result.verdict === "Secure" ||
      (countValid && result.vulnerability_count === 0)) {
    return {
      recommendation: "REJECT",
      reasons: ["VERDICT_CONTRADICTS_AFFECTED_ADVISORY"],
      purchase_evidence_verified: true,
      advisory_source_verified: true,
      evidence_origin: evidence.classification || "UNSPECIFIED",
      scope: "single pinned Anchor advisory report",
      automatic_settlement_authorized: false,
      security_clearance: false,
    };
  }

  if (missing.length) {
    return {
      recommendation: "HOLD",
      reasons: missing,
      purchase_evidence_verified: true,
      advisory_source_verified: true,
      evidence_origin: evidence.classification || "UNSPECIFIED",
      scope: "single pinned Anchor advisory report",
      automatic_settlement_authorized: false,
      security_clearance: false,
    };
  }

  if (result.verdict !== "Insecure" ||
      !isSupportedCorrectNarrative(summary) ||
      result.vulnerability_count < 1) {
    return {
      recommendation: "HOLD",
      reasons: ["CLAIM_NOT_FULLY_CORROBORATED_BY_PINNED_ADVISORY"],
      purchase_evidence_verified: true,
      advisory_source_verified: true,
      evidence_origin: evidence.classification || "UNSPECIFIED",
      scope: "single pinned Anchor advisory report",
      automatic_settlement_authorized: false,
      security_clearance: false,
    };
  }

  return {
    recommendation: "ACCEPT",
    reasons: [
      "AFFECTED_VERSION_CORRECT",
      "ROOT_CAUSE_CORROBORATED_BY_PINNED_ADVISORY",
      "REPORT_COMPLETE",
    ],
    purchase_evidence_verified: true,
    advisory_source_verified: true,
    evidence_origin: evidence.classification || "UNSPECIFIED",
    scope: "single pinned Anchor advisory report",
    automatic_settlement_authorized: false,
    security_clearance: false,
  };
}

/**
 * Replay three report submissions without making another Telegraph purchase
 * or ACP job. The incorrect case is the supplied report; correct and
 * incomplete cases are explicitly constructed counterfactuals.
 */
export function buildMission08ThreeOutcomeReplay(inputReport, advisory) {
  const clone = value => JSON.parse(JSON.stringify(value));
  const evidence = {
    purchase_verified: true,
    advisory_verified: true,
    classification: "CONSTRUCTED_COUNTERFACTUAL_REPLAY",
  };

  const correct = clone(inputReport);
  correct.result.verdict = "Insecure";
  correct.result.vulnerability_count = 1;
  correct.result.issues = [MISSION08_ADVISORY];
  correct.result.summary =
    "GHSA-c6rc-8jpp-2fgc affects anchor-lang 1.0.1 because of a " +
    "Typed Program<System> account validation bypass. The issue is fixed " +
    "in 1.0.2.";

  const incorrect = clone(inputReport);

  const incomplete = clone(correct);
  incomplete.result.vulnerability_count = null;

  const definitions = {
    correct: {
      origin: "CONSTRUCTED_COUNTERFACTUAL",
      expected: "ACCEPT",
      result: evaluateMission08Report(correct, advisory, evidence),
    },
    incorrect: {
      origin: "SUPPLIED_REPORT",
      expected: "REJECT",
      result: evaluateMission08Report(incorrect, advisory, evidence),
    },
    incomplete: {
      origin: "CONSTRUCTED_COUNTERFACTUAL",
      expected: "HOLD",
      result: evaluateMission08Report(incomplete, advisory, evidence),
    },
  };

  for (const item of Object.values(definitions)) {
    item.actual = item.result.recommendation;
    item.pass = item.actual === item.expected;
  }

  return {
    schema: "falsum.mission08.three-outcome-replay.v1",
    classification: "CONSTRUCTED_COUNTERFACTUAL_REPLAY",
    live_purchase_reused: true,
    additional_telegraph_purchases: 0,
    additional_acp_jobs: 0,
    cases: definitions,
    all_cases_pass: Object.values(definitions).every(item => item.pass),
    automatic_settlement_authorized: false,
    security_clearance: false,
    limitations: [
      "Correct and incomplete cases are constructed counterfactual submissions.",
      "The supplied incorrect case is the report from the existing live self-controlled purchase.",
      "This is a single-advisory evaluator, not a general-purpose semantic auditor.",
      "The replay does not create or complete an ACP job.",
    ],
  };
}
