# Phase 5CT — Härtel labeled security-review corpus

**Status:** exact MIT source commit and repository-disjoint split frozen; final data reconciliation and source-overlap audit pending. No candidate inference has run.

## Dataset and licensing

The EASE 2025 paper by Johannes Härtel studies natural-language code-review comments that discuss potential security defects. It reports 1,298 labeled review items, including 246 that discuss security defects. The paper describes a single human annotator (the author) and model-assisted quality assurance. This is an external human-authored review corpus, but not independent multi-expert AppSec gold.

The public MIT-licensed source repository is pinned to commit:

johanneshaertel/EASE_2025_active_learning_LLM
ccba5c6b67df1f51f4d7e7acbd0f43ed137526d4

The labeled files are small and pinned by Git blob SHA:
- data/final.json: JSONL, 1,720,376 bytes, blob 6ee7a33d343491475b5d01be9f8c779d56474457
- data/final.csv: CSV, 1,443,127 bytes, blob 3087bef17584c8da88ce7f9052268d5258dd42de
- data/preqa.json: JSONL, 671,984 bytes, blob bde1118d023a9cbbfbde7cfffd70340c7879a712

The full Figshare archive was successfully preflighted once: 1,087,114,415 bytes, SHA-256 605a44f00c9b6976ce2db1b07771b9f8d4d6b3a1f8fbfa420aaf4b185a3880d3, 1,838 ZIP entries and 1,804 data candidates. Its README identifies data/reviews.zip as a 6,922,420-review unlabeled corpus. The raw archive and its review rows were not extracted or uploaded. The small pinned GitHub mirror is used for the labeled subset, avoiding repeated 1.01 GB downloads.

The published Härtel model is excluded because the training script sets split=1.0 and trains on the full labeled set, which would make evaluation in-sample.

## Observed pre-QA data

The pinned pre-QA JSONL was parsed read-only:
- 1,420 records
- 517 repositories
- 1,420 unique review URLs
- zero duplicate review URLs
- labels: 281 yes, 747 no, 189 unclear, 122 broken, 10 bot, 71 language

These are pre-QA labels, not the final reference labels. The final source of truth is data/final.json and its tag_post_qa field. The paper-reported 1,298 / 246 counts must be reconciled against the pinned final files before any inference. The 1,052 complement is not assumed to be all negative; unclear, language, bot and other labels remain distinct.

## Frozen split and source identities

The protocol freezes a repository-only SHA-256 split. Every review from one repository stays in exactly one partition:
- 60% train
- 20% validation
- 20% holdout

The split uses only the normalized repository name, not labels or model scores. The source roster records repository, PR number, review-comment ID, public URL, pre/post-QA labels, repository split, iteration and a SHA-256 of the review body. It does not contain the raw review text.

The workflow verifies the exact upstream commit and Git blob IDs, reconciles final JSONL/CSV and the pre-QA URL subset, and uploads only the manifest and source roster. It does not fetch code context or run candidate inference.

## Planned matched-input evaluation

After the source roster is reviewed and overlaps with previous FALSUM corpora are excluded:
1. Verdict-only: the unchanged FALSUM scorer's answer-only ablation on the same review text, reported as a controlled ablation.
2. Context-aware: BM25 over the exact GitHub review-comment diff_hunk and the same review text.
3. FALSUM: the unchanged, hash-pinned ModernBERT adapter with the same review text and exact diff_hunk in the SECURITY_REVIEW_GENERAL prompt.

Thresholds are selected on the repository-disjoint validation partition only, maximizing balanced accuracy on yes/no labels and tie-breaking toward the higher threshold. The holdout remains untouched. Reports must include false acceptance, false rejection, precision, recall, coverage, abstention, exact sample sizes and per-repository results. The unclear/language/bot/broken labels are not silently converted to negative.

The next phase may fetch each original review comment's diff_hunk from the public GitHub API using read-only access. Missing/deleted comments become abstentions; raw review text and diff hunks are not uploaded as artifacts.

## Limitations

- One author performed the empirical labeling; Claude 3.5 Sonnet was used for quality assurance. This is not independent multi-expert AppSec gold.
- The dataset is public and may appear in model pretraining; no blind or contamination-free holdout claim.
- Source overlap against previous FALSUM corpora is pending; private Anjoman overlap remains UNKNOWN.
- No Telegraph ranking, material-use, or external adoption claim follows from this corpus.

**Score impact: none.** The conservative internal score remains 79/100. Official Evaluators scoring remains separate and unassigned.

## Next handoff

Run the pinned-source ingestion, inspect the final label distribution and CSV/JSON reconciliation, freeze the source-roster hash, audit repository overlap against all prior FALSUM corpora, and only then freeze the baseline/context extraction procedure and run candidate inference.
