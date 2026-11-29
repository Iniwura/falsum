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

## 29 November audit gate — CSV semantics, source overlap and task alignment

The exact preflight found 1,298 final JSONL rows and 1,217 CSV rows. The follow-up audit resolves the format difference: all 1,217 CSV identities and body hashes match final.json, and the CSV tag matches tag_pre_qa exactly. The 81 JSON-only rows are 71 language and 10 bot records, which the pinned QA preprocessing script excludes. The CSV is therefore an exact pre-QA subset, not a post-QA label export. The CSV's pre-QA labels differ from final.json tag_post_qa on 344 rows; these are QA label changes, not source/body corruption.

The bounded source-overlap scan examined 4,021 Git objects, 1,499 UTF-8 text blobs and 540 commit messages reachable from pre-roster main commit 428b297f156268ca6247d154618873ca1e730449. It found one exact repository match: keycloak/keycloak, appearing in the frozen Phase5CO IronBee source roster for PR #37429. All 19 Härtel records from that repository are in validation and are excluded from any future candidate evaluation. The remaining roster has 1,279 rows: train 711, validation 261, holdout 307. This remains a bounded audit, not complete source-independence proof: issue/PR bodies, review comments, non-ancestor branches, archived artifacts, aliases, semantic overlap and private Anjoman material are outside scope.

### Task-alignment decision

The pinned paper and source implementation define a different task from primary Evaluators answer-quality measurement:

- The labels classify a natural-language code-review comment as discussing a potential security defect, not discussing one, or unclear.
- They do not provide provider answers, better/worse answer pairs, or per-answer correctness references.
- The published Härtel training script maps four comment-topic classes and sets split = 1.0, so its published checkpoint is trained on the complete labeled dataset and is excluded as a held-out baseline.
- FALSUM's primary SECURITY_REVIEW_GENERAL evaluator concerns whether a provider's security-review answer is supported and correct. The comment-topic labels do not directly adjudicate that question.

Therefore **no FALSUM candidate inference is authorized on this corpus for the primary same-intent response-quality benchmark**. It remains a useful, source-pinned auxiliary corpus for a separately specified comment-triage task only. This is a task-fit restriction, not a negative accuracy result.

### Reproduce the follow-up audit

~~~bash
PYTHONPATH=src python -m unittest discover -s tests -p 'test_phase5ct_hartel_audit.py' -v
PYTHONPATH=src python -m falsum.phase5ct_hartel_audit \
  --source-root /tmp/hartel-dataset \
  --roster /tmp/phase5ct-source-roster.json \
  --cutoff-sha 428b297f156268ca6247d154618873ca1e730449 \
  --out /tmp/phase5ct-audit.json
~~~

The hosted workflow publishes the metadata-only CSV diagnostic, matched repository identities and bounded Git-history scan. It does not upload raw review text, source code or diff hunks.

**Score impact: none.** Keep the fixed internal score at 79/100 pending a valid same-intent comparison or independently verified ecosystem impact. Official Evaluators scoring remains separate and unassigned.

The post-audit artifact records the exact label-transition matrix and the 19-row Keycloak exclusion. No candidate inference was performed. The dataset remains auxiliary because its labels classify review-comment topics rather than provider-answer correctness.
