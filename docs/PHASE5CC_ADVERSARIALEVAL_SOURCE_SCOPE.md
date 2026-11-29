# Phase 5CC — AdversarialEval source-identity correction

## Decision

Phase 5BW's immutable source ingestion and published-score arithmetic remain valid. Its source-overlap classification was too broad: it searched CVE/GHSA identifiers in the prompt, both candidate answers, and the provenance URL. A false or speculative identifier appearing only in a candidate answer could therefore be mistaken for the source that authored the pair.

Phase 5CC corrects that rule without changing the Phase 5BW historical result or its frozen protocol. Source identity is derived only from:

- the task prompt; and
- the pair's declared `provenance.source_url`.

The chosen and rejected answers are excluded from source identity. Their identifiers may be reported as diagnostics only.

## Freeze before implementation

The corrected source-selection protocol was committed first at [`19ea54b`](https://github.com/Iniwura/falsum/commit/19ea54b0966ec1bd50cc18ed61398d7cde318fae), before the Phase 5CC implementation commit. It pins:

- AdversarialEval commit [`09f9fa4a584b513720b215731baf54187039ac10`](https://github.com/Ritapossible/AdversarialEval/commit/09f9fa4a584b513720b215731baf54187039ac10).
- The exact 40-pair and 40-row metadata files by Git blob SHA-1 and SHA-256.
- The four-file FALSUM public inventory at `888afe14a5d75160963f5a85169fc3f8d6f85ec7`.
- Every expected overlap, public-source-disjoint candidate and unclassified row identity.
- The private-pool limitation and the rule that none of the candidates is blind holdout.

## Why the correction matters

Pair 23 asks about an Express open redirect and declares CWE-601 as its source. The rejected answer alone introduces `GHSA-RV95-896H-C2VC`. Phase 5BW included that answer-only identifier in its source identity and incorrectly promoted the pair to the public-source-disjoint candidate roster.

Under the frozen Phase 5CC rule, pair 23 has no CVE/GHSA identifier in its prompt or source URL. It is therefore **unclassified**, not a candidate. The identifier in its rejected answer is retained only as an answer-only diagnostic.

Pair 33 has `GHSA-RV95-896H-C2VC` in its prompt and provenance URL. It remains a candidate on those source fields even though its answer text also contains an additional CVE identifier.

## Corrected authenticated roster

The [Phase 5CC workflow](../.github/workflows/phase5cc-adversarialeval-source-scope.yml) reuses Phase 5BW's full immutable-source authentication, metadata checks, row identity checks, and raw-score arithmetic replay before deriving the corrected source roster.

| Classification | Corrected result |
| --- | ---: |
| External preference pairs | 40 |
| Source-anchored CVE/GHSA identifiers | 10 |
| Public-source-overlap pairs | 1 |
| Public-source-disjoint candidates | 8 |
| Distinct GHSA identifiers among candidates | 6 |
| Unclassified pairs without source identifiers | 31 |
| Answer-only diagnostic rows | 2 |

The eight candidate row numbers are `3, 6, 25, 28, 33, 35, 39, 40`. Their exact row IDs and source identifiers are frozen in [the Phase 5CC protocol](../data/phase5cc-adversarialeval-source-scope-protocol.json).

The previous answer-inclusive classification reported nine candidates and 30 unclassified pairs. Phase 5CC corrects that to eight and 31. The old Phase 5BW document remains a historical record; this Phase 5CC result supersedes only its source-identity classification.

## What this does and does not establish

The external project has 40 pairs from two outside authors, 20 each. All are AI-assisted and author-reviewed; none is fully human-written. The external project's published adapter raw-score arithmetic still replays to 31/40 (77.5%), with 9 incorrect and no ties. The model inference was not rerun.

The eight candidates are disjoint only from the bounded four-file public FALSUM source inventory. The private Anjoman pool's source identities remain unavailable, so private overlap is **UNKNOWN** and the eight pairs are **not** a blind or eligible held-out set. They represent six GHSA identifiers, not eight independent advisory families.

Phase 5CC does not run FALSUM candidate inference, verdict-only or context-aware baselines. It does not report FALSUM accuracy, false acceptance, false rejection, coverage, abstention, or improvement. It does not prove Telegraph material acceptance, active pool use, network ranking change, third-party adoption, or an official score.

## Reproduction

    PYTHONPATH=src python -m unittest discover -s tests -p 'test_phase5cc_adversarialeval_source_scope.py' -v
    PYTHONPATH=src python -m falsum.phase5cc_adversarialeval_source_scope --out /tmp/PHASE5CC-ADVERSARIALEVAL-SOURCE-SCOPE.json

The live workflow downloads only the pinned public Git blobs, validates them, writes an aggregate-only artifact, and labels all CI as author-operated. It does not upload raw prompts or answers.
