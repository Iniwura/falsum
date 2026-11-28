# Phase 5CT — Härtel security-review dataset preflight

**Status:** frozen source and inclusion criteria; archive preflight pending. No candidate inference has run.

## Why this corpus

Johannes Härtel's EASE 2025 dataset is a directly relevant code-review security dataset. The paper reports 1,298 labeled review items, of which 246 discuss security defects. The dataset was built with active-learning and model-assisted labeling, so it is useful external evidence but must not be described as independent AppSec gold.

The Figshare record identifies the archive as MIT-licensed and displays a size of 1.01 GB:

- Dataset: https://figshare.com/articles/dataset/Improved_Labeling_of_Security_Defects_in_Code_Review_by_Active_Learning_with_LLMs/28303904
- DOI: https://doi.org/10.6084/m9.figshare.28303904
- Exact file ID: 54246065
- Paper: https://doi.org/10.1145/3756681.3756986

## Frozen inclusion criteria

The target cohort is the dataset's explicitly labeled review records only. The large unlabeled source corpus is excluded. Each included record must preserve the original review text, an explicit binary label, a repository identity, and a pull-request or commit identity. Duplicate records are keyed by repository, pull request or commit, and review-comment ID.

No candidate inference is allowed until the exact archive hash, schema, labeled counts, source identity roster, source-overlap audit, source-context availability, baseline definitions, and threshold policy are frozen.

The intended comparison is:
1. A verdict-only baseline on the same labeled review inputs.
2. A context-aware evidence-checking baseline using the same recoverable source context.
3. The unchanged FALSUM ModernBERT adapter, with no retraining or held-out threshold tuning.

The eventual report must include false acceptance, false rejection, precision, recall, coverage, abstention, exact sample sizes, and per-repository results. Any threshold calibration must be frozen using repository-disjoint training/validation partitions before held-out labels are opened.

## What this phase actually does

The GitHub Actions workflow downloads the exact Figshare file, hashes it, reads only the archive central directory and README, and uploads a metadata-only artifact. It does not extract review records, source code, or labels. The raw archive is deleted at the end of the job.

This preflight is intentionally bounded. It establishes archive identity and reveals the dataset's internal file layout. It does not establish source disjointness, candidate accuracy, or adoption.

## Limitations

- The paper describes active-learning and model-assisted labels; no independent AppSec adjudication of every record is claimed.
- Public corpus membership cannot prove absence from foundation-model pretraining.
- Exact source overlap with prior FALSUM corpora has not yet been audited.
- Private Anjoman overlap remains UNKNOWN.
- No Telegraph ranking or material-use claim follows from this external dataset.

**Score impact: none.** The conservative internal score remains 79/100. Official Evaluators scoring remains separate and unassigned.

## Next handoff

After the archive preflight, inspect the README and actual data schema. Reconcile the labeled/positive/negative counts, freeze exact source identities, audit and exclude prior-source overlaps, then pre-register the baseline and threshold procedure. Only then may the unchanged FALSUM adapter be evaluated.
