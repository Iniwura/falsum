# Phase 5CQ — IronBee local-context transfer experiment

**Status:** frozen protocol; candidate inference runs only in the dedicated GitHub Actions workflow.  
**Scope:** exploratory transfer measurement, not official evaluator accuracy or Telegraph acceptance.

## Why this experiment exists

Phase 5CO ingested seven MIT-licensed IronBee code-review tasks, seven published Claude Sonnet 5.5 low-tier response traces, eleven human-checked security-category reference comments and the published three-model judge panel. Phase 5CP independently reconstructed all seven candidate prompts from pinned source mirrors.

The original prompts are much larger than FALSUM's pinned 512-token ModernBERT scorer budget. This experiment therefore does **not** claim full-prompt replay. It freezes a separate, smaller task: score each candidate finding against the exact five-line local unified-diff window around its cited new-file line.

The local source excerpt, repository, PR title, file and line are supplied to FALSUM and the BM25 baseline. The candidate finding is identical across methods. The verdict-only baseline uses the same candidate finding but ignores source context.

## Frozen cohort and reference

- Dataset: ironbee-ai/code-review-benchmarks at d7300e86b568dad527f501f50510ab5bdbff3bb5.
- Seven PRs across five source repositories.
- Forty-six candidate findings.
- Eleven security-category gold comments.
- The published three-model panel accepts nine gold comments and leaves two unmatched.
- Those nine accepted gold comments map to eight unique candidate findings; one candidate finding covers two gold comments.
- The candidate's literal category == security projection has 5 true-positive candidate findings, 1 false-positive candidate finding, 3 false-negative candidate findings and 37 true negatives.
- The panel is an LLM reference, not independent human AppSec adjudication. The human-checked records supply category labels, not expert finding-by-finding truth.

A candidate finding is positive only if the pinned majority panel maps it to at least one security-category gold comment. Findings matched only to non-security gold comments are negative for this security-review task. The two security gold comments with no majority-matched candidate remain generator omissions; a scorer cannot recover them.

## Frozen methods

1. **Verdict-only:** score 1 when the candidate's literal category is security, otherwise 0.
2. **Context-aware BM25:** query is the candidate finding; document is the same local source context shown to FALSUM. BM25 uses k1=1.2, b=0.75, deterministic code-aware word/identifier tokenization and a fixed stopword list.
3. **FALSUM:** the quarantined ModernBERT LoRA reward scorer from the pinned research artifact. It receives the same compact local-context prompt and candidate answer.
4. **Answer-only ablation:** same FALSUM adapter and candidate answer, with an empty source prompt.

The published three-model panel supplies panel-relative labels. It is not counted as a fourth predictor.

The primary metric is within-PR positive-versus-negative pairwise concordance; ties count as 0.5. This avoids relying on cross-project score calibration. False-acceptance and false-rejection counts are deliberately not reported because no threshold was calibrated on an independent validation set. Token overflow or missing added-line evidence is an abstention; there is no silent truncation.

## Adapter provenance and quarantine

The adapter is retrieved at runtime from training run 41124535661, attempt 2, artifact 15283594558. Its local-file manifest is pinned in the protocol. It was trained on 52 synthetic, unreviewed pairs with zero human reviews. Its six-pair synthetic test result was 5/6 (0.8333), but the training provenance is unverified and the model is not network-eligible or authorized for submission.

The experiment never uploads or registers the adapter. Only aggregate scores, hashes, case identifiers and panel labels are written to the report artifact. Raw candidate bodies, source code and reconstructed prompts are not published.

## Reproduce

The dedicated workflow downloads the pinned quarantined adapter, checks its manifest, checks out the pinned Telegraph V2 kit, reconstructs the original seven prompts, fetches exact source-mirror PR patches and runs the frozen local-context experiment:

- Workflow: https://github.com/Iniwura/falsum/actions/workflows/phase5cq-ironbee-panel-relative-transfer.yml
- Protocol: data/phase5cq-ironbee-panel-relative-transfer-protocol.json
- Prior ingestion: Phase 5CO
- Exact prompt reconstruction: Phase 5CP

The generated report contains per-candidate scores and hashes, aggregate pairwise metrics, exact sample sizes, coverage and abstentions. It contains no raw source or response text.

## Interpretation limits

- This is a bounded source-disjoint transfer cohort, not a blind model-selection holdout. The Claude configuration was selected on the full 50-PR benchmark, including these seven PRs.
- The bounded source-history audit found no exact identity hits in its scanned scope, but it is not complete proof. Private Anjoman overlap remains unknown.
- The three-model panel is not independent human AppSec gold.
- The local context window is narrower than the full prompt seen by the original candidate model and published panel.
- BM25 is a lexical source-support baseline, not a semantic vulnerability detector.
- The reward model is research-only, trained on synthetic unreviewed data, and not network-eligible.
- Ranking metrics do not establish calibrated false-acceptance or false-rejection rates.
- No Telegraph pool ranking change, maintainer adoption or independent developer reproduction is inferred.

**No score increase is assigned by creating this harness.** The internal score changes only if the measured result and its limitations justify a conservative rubric change.
