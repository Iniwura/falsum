#!/usr/bin/env node
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFileSync, writeFileSync } from "node:fs";
import { resolve, sep } from "node:path";
import { pathToFileURL } from "node:url";

const root = resolve(process.argv[2] ?? "external/pr-guard");
const output = resolve(process.argv[3] ?? "phase5eg-pr-guard-pipeline.json");
const protocol = JSON.parse(readFileSync("data/phase5eg_pr_guard_routed_fixture_protocol.json", "utf8"));
const externalHead = readFileSync(resolve(root, ".git/HEAD"), "utf8").trim();
const head = (await import("node:child_process")).execFileSync(
  "git", ["-C", root, "rev-parse", "HEAD"], { encoding: "utf8" }
).trim();
assert.equal(head, protocol.external_app.commit, "pinned PR Guard commit drift");

const [{ runCheck }, { decide }] = await Promise.all([
  import(pathToFileURL(resolve(root, "src/runner.js")).href),
  import(pathToFileURL(resolve(root, "src/policy.js")).href),
]);
const miners = JSON.parse(readFileSync(resolve(root, "config/miners.json"), "utf8"));

function blobSha1(raw) {
  return createHash("sha1").update(Buffer.concat([
    Buffer.from(`blob ${raw.length}\0`),
    raw,
  ])).digest("hex");
}

function readPinnedFixture(spec) {
  const path = resolve(root, spec.path);
  assert.ok(path.startsWith(root + sep), "fixture path escaped pinned repository");
  const raw = readFileSync(path);
  const sha = blobSha1(raw);
  assert.equal(sha, spec.git_blob_sha1, `${spec.path}: Git blob identity drift`);
  return JSON.parse(raw.toString("utf8"));
}

function runtimeResponse(capture) {
  return {
    ok: capture.ok,
    status: capture.status,
    costUsd: capture.costUsd,
    body: capture.body,
    receipt: capture.receipt,
    reason: capture.reason,
  };
}

function eligibleEntries(check, vars) {
  return (miners[check] ?? []).filter((entry) =>
    entry.enabled !== false &&
    (!entry.ecosystems || entry.ecosystems.includes(vars.ecosystem)) &&
    (!entry.files || (vars.files ?? []).some((file) => new RegExp(entry.files, "i").test(file)))
  );
}

const report = {
  schema: "falsum.phase5eg.pr_guard_pipeline_replay.v1",
  external_repo: protocol.external_app.repository,
  external_commit: head,
  retrospective: true,
  benchmark_eligible: false,
  cases: [],
  claims: {
    human_gold: false,
    independent_reproduction: false,
    adoption: false,
    ranking_use: false,
    live_inference: false,
    live_payment: false,
    security_clearance_from_raw_route: false,
  },
};

for (const spec of protocol.fixtures) {
  const routed = readPinnedFixture(spec);
  const fallback = readPinnedFixture(spec.fallback);
  const target = routed.request?.params?.target;
  assert.equal(routed.request?.intent, spec.request_intent);
  assert.equal(routed.body?.miner_id, spec.miner_id);
  assert.equal(routed.body?.result_shape, spec.result_shape);
  assert.ok(Array.isArray(routed.body?.result));
  assert.equal(routed.body.result.length, spec.advisory_count);

  let vars;
  if (spec.check === "deps") {
    const expected = spec.fallback.expected_payload;
    assert.deepEqual(fallback.request?.payload, expected);
    vars = {
      ecosystem: "npm",
      name: expected.pkg,
      version: expected.ver,
      depsdev_system: "npm",
    };
  } else if (spec.check === "diff") {
    assert.equal(typeof target, "string");
    assert.equal(target.length, spec.target_length);
    assert.equal(fallback.request?.payload?.[spec.fallback.expected_payload_target_field.split(".")[0]]?.[spec.fallback.expected_payload_target_field.split(".")[1]], target);
    vars = { diff: target, review: target, files: ["src/users.js"] };
  } else {
    throw new Error(`unsupported frozen check: ${spec.check}`);
  }

  const entries = eligibleEntries(spec.check, vars);
  const entry = entries[0];
  assert.ok(entry, `${spec.name}: no eligible pinned fallback entry`);
  assert.equal(String(entry.minerId), String(spec.fallback.miner_id));
  assert.equal(entry.normalizer, spec.fallback.normalizer);

  const route = {
    intent: spec.request_intent,
    params: routed.request.params,
    normalizer: "security-review-format",
  };
  const job = {
    check: spec.check,
    intent: spec.request_intent,
    target: spec.job_target,
    vars,
    route,
  };
  const sent = [];
  const tg = {
    ask: async (body) => {
      sent.push({ via: "routed", body });
      assert.deepEqual(body, { intent: route.intent, params: route.params });
      return runtimeResponse(routed);
    },
    askMiner: async (minerId, request) => {
      sent.push({ via: "direct", minerId: String(minerId), request });
      assert.equal(String(minerId), String(spec.fallback.miner_id));
      assert.equal(request.method, fallback.request.method);
      assert.equal(request.endpoint, fallback.request.endpoint);
      assert.deepEqual(request.payload, fallback.request.payload);
      return runtimeResponse(fallback);
    },
  };

  const routing = { mode: "auto", health: {} };
  const outcome = await runCheck({
    tg,
    miners,
    job,
    deadline: Date.now() + 60_000,
    routing,
  });
  const appVerdict = decide([outcome]).verdict;
  const expected = spec.fallback.expected_outcome;

  assert.deepEqual(sent.map((call) => call.via), ["routed", "direct"]);
  assert.deepEqual(outcome.calls.map((call) => [String(call.minerId), call.via]), [
    [String(spec.miner_id), "routed"],
    [String(spec.fallback.miner_id), "direct"],
  ]);
  assert.equal(routing.health[spec.request_intent], false);
  assert.equal(outcome.status, expected.status);
  assert.equal(outcome.severity, expected.severity);
  assert.equal(outcome.confirmed, expected.confirmed);
  assert.equal(outcome.disagreement, expected.disagreement);
  assert.equal(outcome.findings.length, expected.finding_count);
  assert.equal(appVerdict, expected.app_verdict);

  report.cases.push({
    name: spec.name,
    target_kind: spec.target_kind,
    routed_fixture_git_blob_sha1: spec.git_blob_sha1,
    fallback_fixture_git_blob_sha1: spec.fallback.git_blob_sha1,
    routed: {
      miner_id: spec.miner_id,
      result_shape: spec.result_shape,
      disposition: "REJECTED",
      reason: spec.expected_pr_guard_reject,
    },
    fallback: {
      miner_id: spec.fallback.miner_id,
      normalizer: spec.fallback.normalizer,
      status: outcome.status,
      severity: outcome.severity,
      confirmed: outcome.confirmed,
      disagreement: outcome.disagreement,
      finding_count: outcome.findings.length,
    },
    call_order: ["routed", "direct-fallback"],
    app_verdict: appVerdict,
    routing_disabled_for_intent_after_rejection: routing.health[spec.request_intent] === false,
  });
}

report.summary = {
  case_count: report.cases.length,
  routed_rejections: report.cases.filter((item) => item.routed.disposition === "REJECTED").length,
  direct_fallback_successes: report.cases.filter((item) => item.fallback.status === "ok").length,
  confirmed_app_blocks: report.cases.filter((item) => item.app_verdict === "BLOCK").length,
  held_out_accuracy: null,
};
assert.equal(report.summary.case_count, 2);
assert.equal(report.summary.routed_rejections, 2);
assert.equal(report.summary.direct_fallback_successes, 2);
assert.equal(report.summary.confirmed_app_blocks, 2);

writeFileSync(output, JSON.stringify(report, null, 2) + "\n");
process.stdout.write(JSON.stringify(report.summary) + "\n");
