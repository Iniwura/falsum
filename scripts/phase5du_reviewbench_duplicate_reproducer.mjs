import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { pathToFileURL } from "node:url";

const EXPECTED_COMMIT = "86b8fd643e7bbcf41d1cdddd54cc450a420075d1";
const root = process.env.REVIEWBENCH_ROOT;
const mode = process.argv[2];
if (!root) throw new Error("REVIEWBENCH_ROOT is required");
if (mode !== "baseline" && mode !== "patched") {
  throw new Error("usage: phase5du_reviewbench_duplicate_reproducer.mjs baseline|patched");
}

const git = (args) => execFileSync("git", ["-C", root, ...args], { encoding: "utf8" }).trim();
const head = git(["rev-parse", "HEAD"]);
assert.equal(head, EXPECTED_COMMIT, "ReviewBench checkout must be the frozen upstream commit");

const originalBlobs = {
  "scripts/lib/match-types.ts": "3ad110766e7f33aa20d6a6dbfb14d93da8525b58",
  "scripts/eval/scorer.ts": "4bddbfffcc5fc3a5b1eeda5074ea74f6c067bce4",
  "scripts/classifier/prompts.ts": "17c2226d10a094e3e4bfafa3226950f29a540505",
  "scripts/eval/eval.ts": "f9ec7732ed7e253cb54bd276ccbfbbd15ac888c9",
};
for (const [path, sha] of Object.entries(originalBlobs)) {
  const actual = git(["hash-object", path]);
  if (mode === "baseline" || path === "scripts/eval/scorer.ts" || path === "scripts/classifier/prompts.ts") {
    assert.equal(actual, sha, "Unexpected upstream source blob: " + path);
  } else {
    assert.notEqual(actual, sha, "Expected the proposed patch to change " + path);
  }
}

const promptSource = readFileSync(join(root, "scripts/classifier/prompts.ts"), "utf8");
const evalSource = readFileSync(join(root, "scripts/eval/eval.ts"), "utf8");
if (mode === "baseline") {
  assert.ok(promptSource.includes("Deduplication is handled separately at scoring time."));
  assert.ok(evalSource.includes("duplicate matches that lose"));
  assert.ok(evalSource.includes("scoring credit are classified alongside truly novel findings."));
}

const matchModule = await import(pathToFileURL(join(root, "scripts/lib/match-types.ts")).href);
const scoreModule = await import(pathToFileURL(join(root, "scripts/eval/scorer.ts")).href);
const resolveForScoring = matchModule.resolveForScoring;
const scorePR = scoreModule.scorePR;
assert.equal(typeof resolveForScoring, "function");
assert.equal(typeof scorePR, "function");

const candidateFindings = [
  {
    file: "src/auth.ts",
    start_line: 10,
    end_line: 10,
    message: "Missing authorization check",
    producer: "reviewer",
  },
  {
    file: "src/other.ts",
    start_line: 3,
    end_line: 3,
    message: "Unsubstantiated issue",
    producer: "reviewer",
  },
  {
    file: "src/auth.ts",
    start_line: 10,
    end_line: 10,
    message: "Missing authorization check",
    producer: "reviewer",
  },
];
const signature = (f) => [f.file, f.start_line, f.end_line, f.message].join("|");
assert.equal(signature(candidateFindings[0]), signature(candidateFindings[2]), "The first and third candidate are exact duplicates");

const golden = [
  {
    file: "src/auth.ts",
    start_line: 10,
    end_line: 10,
    message: "Missing authorization check",
    tp_fp: "tp",
    severity: "high",
    category: "security",
  },
  {
    file: "src/session.ts",
    start_line: 20,
    end_line: 20,
    message: "Session timeout is not enforced",
    tp_fp: "tp",
    severity: "medium",
    category: "security",
  },
];
const correspondences = [
  { candidate_index: 0, matched_golden_indices: [0] },
  { candidate_index: 1, matched_golden_indices: [] },
  { candidate_index: 2, matched_golden_indices: [0] },
];
const scoring = resolveForScoring(correspondences, golden.length);
const fp = {
  file: "src/other.ts",
  start_line: 3,
  end_line: 3,
  message: "Unsubstantiated issue",
  tp_fp: "fp",
  severity: "low",
  category: "security",
};
const duplicateAsTp = {
  file: "src/auth.ts",
  start_line: 10,
  end_line: 10,
  message: "Missing authorization check",
  tp_fp: "tp",
  severity: "high",
  category: "security",
};

let candidateCount;
let unmatched;
let classifications;
let duplicateCount;
if (mode === "baseline") {
  assert.equal(scoring.duplicates, undefined, "The pinned upstream resolver has no duplicate state");
  assert.deepEqual([...scoring.unmatched].sort((a, b) => a - b), [1, 2]);
  candidateCount = candidateFindings.length;
  unmatched = scoring.unmatched;
  classifications = new Map([[1, fp], [2, duplicateAsTp]]);
  duplicateCount = 0;
} else {
  assert.ok(scoring.duplicates instanceof Set, "The proposed resolver must expose duplicate candidates");
  assert.deepEqual([...scoring.duplicates], [2]);
  assert.equal(scoring.duplicateOf.get(2), 0);
  assert.deepEqual([...scoring.unmatched], [1]);
  candidateCount = candidateFindings.length - scoring.duplicates.size;
  unmatched = scoring.unmatched;
  classifications = new Map([[1, fp]]);
  duplicateCount = scoring.duplicates.size;
  assert.ok(evalSource.includes('candidate_count: candidate.findings.length - scoring.duplicates.size'));
  assert.ok(evalSource.includes('status: "duplicate"'));
}

const scored = scorePR({
  pr_key: "phase5du-controlled-duplicate-reproducer",
  golden,
  candidate_count: candidateCount,
  matched: scoring.matchedToGolden,
  unmatched,
  covered_golden: scoring.coveredGolden,
  unmatched_classifications: classifications,
});
const m = scored.metrics.overall;

if (mode === "baseline") {
  assert.equal(m.candidate_count, 3);
  assert.equal(m.unmatched_tp_count, 1);
  assert.equal(m.unmatched_fp_count, 1);
  assert.equal(m.novel_tp_count, 1);
  assert.equal(m.augmented_precision, 2 / 3);
  assert.equal(m.augmented_recall, 2 / 3);
} else {
  assert.equal(m.candidate_count, 2);
  assert.equal(m.unmatched_tp_count, 0);
  assert.equal(m.unmatched_fp_count, 1);
  assert.equal(m.novel_tp_count, 0);
  assert.equal(m.augmented_precision, 1 / 2);
  assert.equal(m.augmented_recall, 1 / 2);
}

const report = {
  schema_version: 1,
  status: mode === "baseline" ? "PINNED_UPSTREAM_DUPLICATE_INFLATION_REPRODUCED" : "PROPOSED_DEDUP_PATCH_REGRESSION_PASSED",
  mode,
  upstream: {
    repository: "review-bench/ReviewBench",
    commit: head,
    source_blobs: originalBlobs,
    issue: "https://github.com/review-bench/ReviewBench/issues/118",
  },
  controlled_case: {
    golden_true_positives: 2,
    raw_candidate_findings: 3,
    exact_duplicate_candidate_indices: [0, 2],
    matcher_correspondences: correspondences,
    unmatched_classifications: mode === "baseline" ? { "1": "fp", "2": "tp" } : { "1": "fp" },
    duplicate_candidate_count: duplicateCount,
    scored_candidate_count: candidateCount,
  },
  metrics: {
    candidate_count: m.candidate_count,
    matched_tp_count: m.matched_tp_count,
    unmatched_tp_count: m.unmatched_tp_count,
    unmatched_fp_count: m.unmatched_fp_count,
    novel_tp_count: m.novel_tp_count,
    augmented_precision: m.augmented_precision,
    augmented_recall: m.augmented_recall,
  },
  interpretation: "Synthetic minimal scorer-input reproduction only. The matcher correspondences are supplied deterministically; no model inference, paid call, real benchmark run, accuracy estimate, or independent gold claim is made.",
};

const out = process.env.OUT_PATH;
if (out) {
  mkdirSync(dirname(out), { recursive: true });
  writeFileSync(out, JSON.stringify(report, null, 2) + "\n");
}
process.stdout.write(JSON.stringify(report, null, 2) + "\n");
