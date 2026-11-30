// Authenticate and execute the original OpenClaw shared frontmatter parser.
// No full OpenClaw runtime, skill discovery, paid calls, or scheduler.
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { execFileSync, spawnSync } from "node:child_process";
import { createRequire } from "node:module";
import { mkdtempSync, readFileSync, realpathSync, rmSync, lstatSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const contract = JSON.parse(readFileSync(join(root, "data/openclaw-frontmatter-contract.json"), "utf8"));
const [checkoutArg, depsArg] = process.argv.slice(2);
assert.ok(checkoutArg && depsArg, "usage: node script <upstream checkout> <dependency directory>");
const checkout = realpathSync(checkoutArg);
const deps = realpathSync(depsArg);
const sha256 = (raw) => createHash("sha256").update(raw).digest("hex");
const blobId = (raw) => createHash("sha1").update("blob " + raw.length + "\0").update(raw).digest("hex");
const head = execFileSync("git", ["-C", checkout, "rev-parse", "HEAD"], {encoding:"utf8"}).trim();
assert.equal(head, contract.upstream_commit);
for (const [relative, hash] of Object.entries(contract.files)) {
  const file = join(checkout, relative);
  assert.ok(lstatSync(file).isFile() && !lstatSync(file).isSymbolicLink());
  assert.equal(blobId(readFileSync(file)), hash, "upstream source mismatch: " + relative);
}
const require = createRequire(import.meta.url);
const esbuild = require(join(deps, "node_modules/esbuild"));
for (const [pkg, version] of Object.entries(contract.dependencies)) {
  assert.equal(JSON.parse(readFileSync(join(deps, "node_modules", pkg, "package.json"), "utf8")).version, version);
}
const isolated = mkdtempSync(join(tmpdir(), "falsum-openclaw-parser-"));
try {
  const bundle = join(isolated, "parser.cjs");
  await esbuild.build({
    entryPoints: [join(checkout, "packages/markdown-core/src/frontmatter.ts")],
    alias: {"@openclaw/normalization-core/record-coerce": join(checkout, "packages/normalization-core/src/record-coerce.ts")},
    nodePaths: [join(deps, "node_modules")],
    platform: "node", format: "cjs", bundle: true, outfile: bundle,
    logLevel: "silent",
  });
  const {parseFrontmatterBlockResult, extractMarkdownBody} = require(bundle);
  const rawSkill = readFileSync(join(root, contract.skill));
  const parsed = parseFrontmatterBlockResult(rawSkill.toString("utf8"));
  assert.deepEqual(parsed.issues, []);
  assert.equal(parsed.frontmatter.name, contract.expected_name);
  assert.ok(parsed.frontmatter.description.trim());
  assert.match(extractMarkdownBody(rawSkill.toString("utf8")), /falsum\.agent_evidence_heartbeat/);
  assert.equal(parseFrontmatterBlockResult("---\nname: incomplete\n").issues[0].code, "UNTERMINATED_FRONTMATTER");
  assert.equal(parseFrontmatterBlockResult("---\nname: missing-description\n---\n").frontmatter.description, undefined);
  const packet = {
    intent:"SECURITY_REVIEW_GENERAL",
    target:{ecosystem:"npm",package:"axios",version:"1.5.0"},
    references:["GHSA-wf5p-g6vw-rhxx"],
    response:{verdict:"Secure",vulnerability_count:0,issues:[],summary:"Constructed local integration test, not provider evidence."}
  };
  const decisions = [];
  for (const expected of contract.expected_decisions) {
    if (expected === "REVIEW_REQUIRED") packet.references = ["GHSA-unknown-unknown-unknown"];
    const raw = Buffer.from(JSON.stringify(packet));
    const digest = expected === "INVALID_INPUT" ? "0".repeat(64) : sha256(raw);
    const run = spawnSync("python", ["-m","falsum.agent_evidence_heartbeat","--expected-sha256",digest], {
      cwd:root, input:raw, encoding:"utf8", timeout:20000, maxBuffer:65536,
      env:{PATH:process.env.PATH, HOME:isolated, PYTHONPATH:join(root,"src"), PYTHONDONTWRITEBYTECODE:"1"}
    });
    assert.ifError(run.error);
    assert.equal(run.status, expected === "INVALID_INPUT" ? 2 : 0);
    const report = JSON.parse(run.stdout);
    assert.equal(report.decision, expected);
    for (const key of ["security_clearance","automated_action_allowed","receipt_verified","freshness_verified","independent_adoption"]) {
      assert.equal(report[key], false);
    }
    decisions.push(expected);
  }
  console.log(JSON.stringify({status:"PASS",scope:contract.scope,upstream_commit:head,
    skill_sha256:sha256(rawSkill),parsed:true,negative_controls:contract.negative_controls,
    decisions,full_runtime:false,skill_discovery_verified:false,external_adoption:false,mission_completed:false}));
} finally {
  rmSync(isolated,{recursive:true,force:true});
}
