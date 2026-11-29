# Phase5DQ — VulnRank CVSS parsed-projection replay

Date: 29 November 2026

## Result

The pinned VulnRank implementation was replayed against the sanitized parsed CVSS v3.1 projection retained from Phase5DG.

- Cohort: 15 cases, reused from Phase5DG; this is not a new blind holdout.
- NVD-primary metric present: 5/15.
- No NVD-primary metric: 10/15.
- Strict NVD-primary field-conformant: 5/5.
- Secondary/CNA score emitted in the manifest field declared as NVD-primary: 10/10 no-primary cases.
- Numeric score invariant across every permutation of each retained metric list: 15/15.
- Source/type identity ambiguous under permutation: 1/15.

The observed decision is `PROVISIONAL_SECONDARY_VALUES_IN_PRIMARY_DECLARED_FIELD_ON_10_OF_15_CASES`.

This is a field-contract compatibility finding. It does not establish that a CNA's secondary CVSS score is itself incorrect. The discrepancy is that the pinned manifest describes `cvss_base_score` as the NVD-primary score, while the pinned adapter can populate that field from a secondary/CNA metric when no NVD-primary metric exists. The adapter also emits `cvss_is_nvd_primary=false`, but the pinned manifest's intent mapping does not declare that provenance field.

## Frozen source and method

- VulnRank commit: `eca43a1e4e260cd4a4bbb985b7606caaf97f6848`.
- Pinned README, manifest and three Python source blobs are verified by the runner.
- The runner executes the pinned `parse_nvd`, `select_cvss` and `to_telegraph_answer` functions.
- The snapshot retains CVE IDs, CVE-record blob identities, timestamps, KEV membership and CVSS v3.1 metric projections.
- All permutations of the retained metric arrays are evaluated. Numeric selection remained invariant; original source ordering was not preserved.

The protocol was frozen at `2026-11-29T22:12:18.503Z`, before the replay implementation. Snapshot SHA-256:

`dcd33f275b9ea748c2922bb1597db11bf22ab846556c2d12efc40cc6a92f1d61`.

## Verification

- [PR #200](https://github.com/Iniwura/falsum/pull/200).
- Exact-head Phase5DQ workflow: [run 46316807740](https://github.com/Iniwura/falsum/actions/runs/46316807740).
- Exact-head commit: `7760e39e99d2a5a1b41f096d2beeb62c62dc9753`.
- Dedicated workflow job completed successfully; five protocol/provenance tests passed; the pinned provider source was checked out at the exact commit and the replay completed.
- The other PR-triggered workflows on that head also completed successfully. The separate Vercel check failed because the free-tier daily deployment limit was reached; no payment or upgrade was attempted.

## Limitations and claim boundaries

Phase5DG retained raw NVD response SHA-256 digests and extracted metrics, not the original raw response bodies. The earlier exact raw replay in PR #184 encountered a different digest on re-fetch and correctly failed closed. Phase5DQ does not replace that failed replay.

- Exact raw-response replay: not achieved.
- Original NVD metric order: not retained.
- Raw source report reauthentication during this replay: not performed.
- Blind/source-disjoint holdout: no; the Phase5DG cohort is reused.
- Provider HTTP response or live `/ask`: not captured.
- Provider accuracy, false-acceptance/rejection rates, coverage/abstention quality, or comparative model performance: not measured.
- Telegraph active-snapshot membership, ranking use, ranking improvement, adoption or official acceptance: not established.

No public upstream issue or patch was opened. The connected VulnRank repository access is read-only. Do not use another identity to bypass that restriction.

## Next actionable step

For a defensible accuracy comparison, capture raw source responses and provider answers at ingestion time, preserve immutable body hashes and metric order, and obtain a licensed same-Intent response/reference cohort with independent source-disjoint holdout identities. Then compare verdict-only, a credible context-aware evidence checker and FALSUM on identical inputs. Until then, keep this as a compatibility finding only.

## Score impact

No score increase. Preserve the fixed internal score at 78/100:

- Technical quality: 19/20
- Evaluation coverage/originality: 17/20
- Measured improvement: 13/20
- Evidence/reproducibility: 18/20
- Ecosystem impact/adoption: 11/20

Official Evaluators scoring remains separate. No organizer score is assigned.
