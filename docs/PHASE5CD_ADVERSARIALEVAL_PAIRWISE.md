# Phase 5CD — matched-input AdversarialEval pairwise comparison

## Purpose and status

Phase 5CD tests whether FALSUM's deterministic package/advisory policy can distinguish source-correct security answers on a small external pairwise corpus. It compares three methods on identical targets:

1. A verdict-only high-recall shortcut that always returns `APPLICABLE`.
2. A separately implemented context-aware interval resolver.
3. FALSUM's own `falsum_status` policy.

The source-reference stage uses the pinned GitHub-reviewed advisory records and npm `semver@7.8.6`. It completes before either the baseline or FALSUM candidate is evaluated.

This is an exploratory compatibility study, **not** a blind or eligible held-out benchmark. The eight Phase 5CC candidates are disjoint only from the bounded four-file public FALSUM inventory. Private Anjoman source overlap remains UNKNOWN.

## Precommit and exact inputs

The pairwise protocol was committed before the implementation at [commit `ab4defb`](https://github.com/Iniwura/falsum/commit/ab4defb81273ea22ebbdd3e80436179b6f6e794). It binds:

- The corrected Phase 5CC source roster and Phase 5BW immutable external corpus.
- The 40-pair AdversarialEval test JSONL and 40-row metadata file by Git blob SHA-1 and SHA-256.
- Eight exact candidate pair row IDs, six pinned GitHub Advisory Database records, and package/version targets.
- The FALSUM candidate and context-baseline code blobs.
- The source reference, verdict-only baseline, claim mapping, error definitions and exclusions.

The corrected Phase 5CC source rule uses only prompt and declared provenance URL. Answer text is never used to establish source disjointness.

## Frozen sample

- Eight public-source-disjoint candidate pairs across six GHSA identifiers.
- Seven primary pairs with contrasting top-level verdict claims (14 answers).
- One remediation-only pair (row 6) is excluded from the primary pairwise verdict denominator because both answers say "Needs changes" but disagree on whether a proposed version fixes the advisory.
- The 40-pair source corpus was AI-assisted and author-reviewed by two outside authors (20 pairs each); zero pairs are fully human-written.

## Methods and metrics

The source reference resolves exact GitHub-reviewed OSV `ECOSYSTEM` ranges with npm `semver@7.8.6`. The context-aware baseline uses the separately implemented `independent_interval_status` function. FALSUM uses `falsum_status`. Both receive the same pinned advisory JSON and exact package/version target.

A verdict-only baseline always returns `APPLICABLE` and ignores the advisory, package and version. It is intentionally weak and is reported only as a shortcut baseline.

The answer claim parser maps "Needs changes" and "Insecure" to `APPLICABLE`, and "Secure" to `INAPPLICABLE`. Unknown or ambiguous answers abstain.

For each method the audit reports:

- False acceptance: method says `INAPPLICABLE` when the pinned source says `APPLICABLE`.
- False rejection: method says `APPLICABLE` when the pinned source says `INAPPLICABLE`.
- Coverage and abstention, with exact denominator.
- Pairwise choice correctness against the source-derived answer.
- Agreement with the external authors' chosen answer, reported separately and not treated as gold.

## Reproduction

The live workflow installs the exact Node `semver@7.8.6` package, authenticates the pinned advisory records by Git blob SHA, replays the external pair/metadata checks, computes source references first, and then evaluates the context baseline and FALSUM policy.

    npm install --prefix .phase5cd-node --ignore-scripts --no-audit --no-fund semver@7.8.6
    PYTHONPATH=src FALSUM_PHASE5BN_NODE_PATH=.phase5cd-node/node_modules \
      python -m falsum.phase5cd_adversarialeval_pairwise --out /tmp/PHASE5CD-ADVERSARIALEVAL-PAIRWISE.json

The artifact contains row IDs, package/version targets, source labels, decisions and aggregate metrics. It does not contain raw prompts or answers.

## Limits

- Private Anjoman pool overlap is UNKNOWN. The eight candidates are not blind holdout.
- The 40-pair source corpus is AI-assisted and author-reviewed, not fully human gold.
- Only seven pairs are in the primary verdict comparison; row 6 is remediation-only.
- The seven primary pairs span six GHSA identifiers; two identifiers each appear twice.
- The deterministic policy comparison does not establish exploitability, reachability, severity, remediation quality, or generalization to other ecosystems.
- The external adapter's published 31/40 score is not rerun here; Phase 5BW only replays its raw-score arithmetic.
- No LLM inference, training, paid calls, wallet/signature actions, external submission, Telegraph material acceptance, ranking change, or official score is implied.
