#!/usr/bin/env node
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { execFileSync } from "node:child_process";
import { readFileSync, writeFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";

const [repoArg, mode, outPath] = process.argv.slice(2);
assert.ok(repoArg && ["before", "after"].includes(mode) && outPath, "usage: node phase5cs_pr_guard_compat.mjs <pr-guard-checkout> <before|after> <report.json>");
const repo = resolve(repoArg);
const workspace = process.cwd();
const protocol = JSON.parse(readFileSync(join(workspace, "data/phase5cs-pr-guard-protocol.json"), "utf8"));
assert.equal(execFileSync("git", ["rev-parse", "HEAD"], { cwd: repo, encoding: "utf8" }).trim(), protocol.source_commit);

function gitBlobSha(path) {
  const raw = readFileSync(join(repo, path));
  const header = Buffer.from("blob " + raw.length + "\0", "utf8");
  return createHash("sha1").update(Buffer.concat([header, raw])).digest("hex");
}
function fileSha256(path) {
  return createHash("sha256").update(readFileSync(path)).digest("hex");
}
function verifyBlob(path, expected, size) {
  const raw = readFileSync(join(repo, path));
  assert.equal(raw.length, size, path + ": byte size changed");
  assert.equal(gitBlobSha(path), expected, path + ": Git blob changed");
}
for (const [path, lock] of Object.entries(protocol.source_files)) {
  if (mode === "before" || !["src/normalize.js", "test/normalize.test.js"].includes(path)) {
    verifyBlob(path, lock.git_blob_sha, lock.size);
  }
}
if (mode === "after") {
  const normalizer = readFileSync(join(repo, "src/normalize.js"), "utf8");
  const tests = readFileSync(join(repo, "test/normalize.test.js"), "utf8");
  assert.match(normalizer, /result\.verdict === "uncertain" && findings\.length === 0/);
  assert.match(normalizer, /return \{ severity: "unknown", findings: \[\] \};/);
  assert.match(tests, /Verity: uncertain clean diff is unknown and CAUTION/);
}

function loadFixture(key) {
  const spec = protocol.fixtures[key];
  verifyBlob(spec.path, spec.git_blob_sha, spec.size);
  const fixture = JSON.parse(readFileSync(join(repo, spec.path), "utf8"));
  assert.equal(fixture.paid, true);
  assert.equal(fixture.ok, true);
  assert.equal(fixture.status, 200);
  assert.equal(typeof fixture.bodyText, "string");
  assert.deepStrictEqual(JSON.parse(fixture.bodyText), fixture.body, key + ": bodyText/body mismatch");
  return fixture;
}
const clean = loadFixture("verity_uncertain");
const sqli = loadFixture("verity_sqli");
const audit = loadFixture("codewire_smart_contract");

assert.equal(clean.request.payload.intent, "SECURITY_REVIEW");
assert.equal(clean.body.result.intent, "SECURITY_REVIEW");
assert.equal(clean.body.result.verdict, "uncertain");
assert.deepStrictEqual(clean.body.result.answer.findings, []);
assert.ok(clean.body.result.uncertainty.some(x => x.code === "static_security_review_only"));
assert.ok(clean.body.result.uncertainty.some(x => x.code === "dependency_scan_not_performed"));

const normalizerModule = await import(pathToFileURL(join(repo, "src/normalize.js")).href);
const policyModule = await import(pathToFileURL(join(repo, "src/policy.js")).href);
const normalize = normalizerModule.normalize;
const decide = policyModule.decide;
function decisionFor(normalized, target) {
  return decide([{
    check: "diff",
    target,
    status: "ok",
    calls: [],
    ...normalized,
    confirmed: false,
    disagreement: false,
  }]);
}

const cleanNormalized = normalize("verity-security", clean.body.result, { diff: clean.request.payload.input.code });
const cleanDecision = decisionFor(cleanNormalized, "src/routes/user.js");
if (mode === "before") {
  assert.deepStrictEqual(cleanNormalized, { severity: "none", findings: [] });
  assert.equal(cleanDecision.verdict, "SAFE");
} else {
  assert.deepStrictEqual(cleanNormalized, { severity: "unknown", findings: [] });
  assert.equal(cleanDecision.verdict, "CAUTION");
}

const sqliCode = sqli.request.payload.input.code;
const sqliLines = sqliCode.split("\n");
const sqliFindings = sqli.body.result.answer.findings;
assert.equal(sqliFindings.length, 2);
for (const finding of sqliFindings) {
  const evidence = sqli.body.result.evidence.find(item =>
    item.metadata?.line === finding.line && item.metadata?.rule_id === finding.rule_id
  );
  assert.ok(evidence, "missing exact evidence for " + finding.rule_id);
  assert.equal(sqliLines[finding.line - 1], evidence.excerpt, "line/evidence mismatch for " + finding.rule_id);
}
const sqliNormalized = normalize("verity-security", sqli.body.result, { diff: sqliCode });
assert.equal(sqliNormalized.severity, "critical");
assert.equal(sqliNormalized.findings.length, 2);
const sqliDecision = decisionFor(sqliNormalized, "src/users.js");
assert.equal(sqliDecision.verdict, "CAUTION");

assert.equal(audit.body.result.intent, "SMART_CONTRACT_AUDIT_GENERAL");
assert.equal(audit.receipt.intent, "SMART_CONTRACT_AUDIT_GENERAL");
assert.equal(audit.body.result.finding_attribution, "not_validated");
assert.equal(audit.body.result.source_verification.finding_validation, "not_performed");
assert.equal(audit.body.result.source_verification.status, "not_in_pinned_catalog");
assert.equal(audit.body.result.audit_input.source_preserved, true);
const auditNormalized = normalize("codewire-audit", audit.body.result);
assert.equal(auditNormalized.severity, "critical");
assert.ok(auditNormalized.findings.length >= 2);
const auditDecision = decisionFor(auditNormalized, "demo/contracts/Vault.sol");
assert.equal(auditDecision.verdict, "CAUTION");

const report = {
  status: "PHASE5CS_PR_GUARD_VERITY_UNCERTAIN_FAIL_CLOSED",
  mode,
  source_repository: protocol.source_repository,
  source_commit: protocol.source_commit,
  source_file_blob_shas: Object.fromEntries(Object.entries(protocol.source_files).map(([key, value]) => [key, value.git_blob_sha])),
  fixture_blob_shas: Object.fromEntries(Object.entries(protocol.fixtures).map(([key, value]) => [key, value.git_blob_sha])),
  clean_uncertain_fixture: {
    request_intent: clean.request.payload.intent,
    result_intent: clean.body.result.intent,
    receipt_intent: clean.receipt.intent,
    folder_name: "SECURITY_REVIEW_GENERAL",
    verdict: clean.body.result.verdict,
    findings: clean.body.result.answer.findings.length,
    uncertainty_codes: clean.body.result.uncertainty.map(x => x.code),
    normalized_severity: cleanNormalized.severity,
    policy_verdict: cleanDecision.verdict,
  },
  sqli_fixture: {
    request_intent: sqli.request.payload.intent,
    result_intent: sqli.body.result.intent,
    receipt_intent: sqli.receipt.intent,
    folder_name: "SECURITY_REVIEW_GENERAL",
    findings: sqliNormalized.findings.length,
    exact_line_evidence: true,
    normalized_severity: sqliNormalized.severity,
    policy_verdict: sqliDecision.verdict,
  },
  smart_contract_fixture: {
    request_endpoint: audit.request.endpoint,
    request_result_intent: audit.body.result.intent,
    receipt_intent: audit.receipt.intent,
    finding_attribution: audit.body.result.finding_attribution,
    source_verification: audit.body.result.source_verification.status,
    finding_validation: audit.body.result.source_verification.finding_validation,
    audit_input_sha256: audit.body.result.audit_input.sha256,
    source_preserved: audit.body.result.audit_input.source_preserved,
    normalized_severity: auditNormalized.severity,
    finding_count: auditNormalized.findings.length,
    policy_verdict: auditDecision.verdict,
  },
  patch: {
    applied: mode === "after",
    sha256: fileSha256(join(workspace, "patches/pr-guard-verity-uncertain-fail-closed.patch")),
  },
  limitations: {
    owner_run: true,
    independent_reproduction: false,
    upstream_write_access: false,
    upstream_pr_submitted: false,
    adoption_claimed: false,
    new_inference: false,
    payment_or_wallet_action: false,
  },
};
writeFileSync(outPath, JSON.stringify(report, null, 2) + "\n");
process.stdout.write(JSON.stringify(report) + "\n");
