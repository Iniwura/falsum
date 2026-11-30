#!/usr/bin/env node
import { readFileSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

const external = resolve(process.argv[2] ?? "external/pr-guard");
const output = resolve(process.argv[3] ?? "phase5eg-pr-guard-baseline.json");
const protocol = JSON.parse(readFileSync("data/phase5eg_pr_guard_routed_fixture_protocol.json", "utf8"));
const { judgeRouted } = await import(pathToFileURL(resolve(external, "src/runner.js")).href);
const results = [];

for (const spec of protocol.fixtures) {
  const capture = JSON.parse(readFileSync(resolve(external, spec.path), "utf8"));
  const target = capture.request?.params?.target;
  const vars = spec.check === "deps"
    ? { ecosystem: "npm", name: "lodash", version: "4.17.15", depsdev_system: "npm" }
    : { diff: target, review: target, files: ["src/users.js"] };
  const route = {
    intent: spec.request_intent,
    params: capture.request.params,
    normalizer: "security-review-format",
  };
  const judged = judgeRouted(
    { ok: capture.ok, status: capture.status, body: capture.body, costUsd: capture.costUsd },
    route,
    [{ minerId: String(spec.fallback.miner_id), normalizer: spec.fallback.normalizer }],
    vars,
  );
  if (judged.reject !== spec.expected_pr_guard_reject || judged.systematic !== true) {
    throw new Error(`${spec.name}: PR Guard route disposition drift: ${JSON.stringify(judged)}`);
  }
  results.push({ name: spec.name, reject: judged.reject, systematic: judged.systematic });
}

writeFileSync(output, JSON.stringify(results, null, 2) + "\n");
process.stdout.write(JSON.stringify(results) + "\n");
