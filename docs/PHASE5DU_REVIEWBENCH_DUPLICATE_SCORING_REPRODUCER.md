# Phase5DU — ReviewBench duplicate-scoring regression

**Status: reproduced against the pinned upstream scorer; proposed patch passes the local regression harness.** This is an evaluation-integrity finding, not a FALSUM accuracy benchmark.

## Why this matters

[ReviewBench issue #118](https://github.com/review-bench/ReviewBench/issues/118) reports that a candidate can repeat an already-matched finding and have the repeated finding classified as a new true positive. The maintainer acknowledged the issue and said a fix was planned. The issue remains open at the inspected upstream revision.

The pinned source is [review-bench/ReviewBench commit 86b8fd643e7bbcf41d1cdddd54cc450a420075d1](https://github.com/review-bench/ReviewBench/commit/86b8fd643e7bbcf41d1cdddd54cc450a420075d1), licensed MIT.

## Exact source path

The following source blobs were checked by Git object identity:

- scripts/lib/match-types.ts — 3ad110766e7f33aa20d6a6dbfb14d93da8525b58
- scripts/eval/scorer.ts — 4bddbfffcc5fc3a5b1eeda5074ea74f6c067bce4
- scripts/classifier/prompts.ts — 17c2226d10a094e3e4bfafa3226950f29a540505
- scripts/eval/eval.ts — f9ec7732ed7e253cb54bd276ccbfbbd15ac888c9

The path is:

1. resolveForScoring lets the first candidate claim a golden finding. A later candidate whose only matched golden is already claimed is placed in the unmatched set.
2. eval.ts explicitly sends those losing duplicate matches to the classifier alongside genuinely novel findings.
3. The classifier prompt says not to mark a repeated concern false positive because deduplication is handled separately at scoring time.
4. scorer.ts counts every unmatched true positive as a novel true positive and includes it in augmented precision and recall.

The scoring stage therefore has no duplicate state even though the matching stage knows the later candidate did not receive a unique golden match.

## Deterministic reproduction

The workflow imports and executes the actual pinned resolveForScoring and scorePR functions. It supplies matcher correspondences directly, so no LLM, paid call, network model request or external account action is involved.

Controlled inputs:

- Two golden security true positives.
- Candidate 0 matches golden 0.
- Candidate 1 is unmatched and classified false positive.
- Candidate 2 is an exact duplicate of candidate 0 and also maps to golden 0.
- The classifier labels candidate 2 true positive, consistent with the prompt's instruction to classify each finding on its own merit.

| Metric | Pinned upstream | Proposed patch |
|---|---:|---:|
| Raw candidate findings | 3 | 3 |
| Scored candidate findings | 3 | 2 |
| Duplicate candidates excluded | 0 | 1 |
| Unmatched true positives | 1 | 0 |
| Unmatched false positives | 1 | 1 |
| Novel true positives | 1 | 0 |
| Augmented precision | 0.667 | 0.500 |
| Augmented recall | 0.667 | 0.500 |

The duplicate raises both augmented metrics by 16.7 percentage points in this controlled example, despite adding no distinct issue. These values are a minimal scoring-path counterexample, not measured benchmark performance or security accuracy.

## Proposed upstream correction

The patch is stored at:

patches/phase5du-reviewbench-candidate-duplicate-dedup.patch

It makes resolveForScoring distinguish three outcomes:

- A candidate receives a unique golden match.
- A candidate is genuinely unmatched and remains eligible for classification.
- A candidate only maps to already-claimed golden findings and is recorded as a duplicate of the first candidate that claimed one.

eval.ts then excludes duplicates from unmatched classification and the scored candidate denominator. Per-finding output records duplicate status, the first credited candidate index and raw/scored/duplicate counts.

A candidate that overlaps an already-claimed golden but also matches a new unclaimed golden is retained and receives the new match. The regression tests cover this partial-overlap case and confirm that genuinely unmatched findings remain classifiable.

## Verification

The [Phase5DU GitHub Actions workflow](../.github/workflows/phase5du-reviewbench-duplicate-reproducer.yml) performs these steps on every relevant PR or main update:

1. Fetch the exact ReviewBench commit.
2. Verify original source blob identities.
3. Run the unpatched scorer reproduction.
4. Apply the proposed patch to the temporary upstream checkout.
5. Run the patched scorer reproduction.
6. Run the proposed upstream regression tests.
7. Upload baseline and patched aggregate JSON.

The proposed patch is not applied to ReviewBench main. It is only applied to the temporary CI checkout and retained here as a reviewable proposal.

## Limitations and permissions

- This is a synthetic minimal scorer-input counterexample. It is not a new security corpus, a blind holdout, a provider-response comparison or an accuracy estimate.
- The matcher correspondences are supplied. The model matcher is not invoked.
- The patch only catches duplicate candidates that the existing matcher maps exclusively to already-claimed golden findings. It does not solve semantic duplicates that the matcher fails to map to the same golden.
- The other issue #118 concerns, including PR-body bot-review leakage and network access to upstream PR comments, are not addressed by this patch.
- The connected ReviewBench permission is pull/read-only and push is false. No upstream PR or issue comment was submitted. The maintainer's existing acknowledgment is not adoption.
- No official Evaluators score or Telegraph network improvement is claimed.

## Score and next handoff

The fixed internal score remains **78/100**:

- Technical quality: 19/20
- Evaluation coverage/originality: 17/20
- Measured improvement: 13/20
- Evidence/reproducibility: 18/20
- Ecosystem impact/adoption: 11/20

No points are awarded for this controlled reproducer or author-run CI. The official Evaluators score remains unassigned.

Next: monitor the existing [ReviewBench issue #118](https://github.com/review-bench/ReviewBench/issues/118) without repeated outreach. If the maintainer publishes a fix, rerun this regression against that new upstream commit and confirm the defect is closed. If the maintainers request a patch, offer this exact proposal through an authorized channel. Do not claim upstream adoption before it occurs.
