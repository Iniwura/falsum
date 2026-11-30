# Phase5EB — production OSV core retrospective replay

## Why this exists

Phase5BN reported 22/24 for its FALSUM candidate. The two abstentions were PyPI prerelease targets:

- `setuptools@0.6c11`, reference `APPLICABLE`
- `pymongo@0.1pre`, reference `INAPPLICABLE`

The Phase5BN candidate imports `falsum_status` from the older Phase5BM module. That adapter uses a numeric-only version regex and rejects PEP 440 prerelease spellings. FALSUM's production `src/falsum/osv.py::version_status` already uses `packaging.version.Version` for PyPI and strict SemVer for npm.

Focused regression tests show that the production resolver handles the two historical cases while the older benchmark adapter returns `UNKNOWN_OR_INSUFFICIENT`.

## Method

This phase replays the same 24 Phase5BN cases through the production `osv.version_status` function. It pins the Phase5BN protocol/result, the production resolver source blob, the historical candidate source blob, and the Phase5BN module source blob. It fetches the 12 advisory records from the frozen GitHub Advisory Database commit and verifies each SHA-256 before evaluation.

The original Phase5BN protocol and 22/24 result are not changed. The workflow emits a separate replay artifact.


## Verified retrospective replay result

The first exact-head replay completed successfully:

- **Production core:** 24/24 against the frozen Phase5BN reference labels.
- **Historical Phase5BN adapter:** remains 22/24.
- **Advisory source integrity:** 12/12 pinned SHA-256 values verified.
- **Case coverage:** 24/24 frozen target/version pairs mapped.
- **Historical misses corrected:** `dde13b57d6502181` (`setuptools@0.6c11`) and `b8cfbb8df540aa98` (`pymongo@0.1pre`).
- **Regressions:** zero.
- **Unknown production-core outcomes:** zero.

Workflow: [46454065486](https://github.com/Iniwura/falsum/actions/runs/46454065486)  
Artifact: [phase5eb-production-core-retrospective-replay](https://github.com/Iniwura/falsum/actions/runs/46454065486/artifacts/15396650093)  
Artifact SHA-256: `061f520cbe360f24958973e6c158387a5f0b2f09ad1c15d40b1c6e5f36905b6f`  
Committed summary: `data/phase5eb-production-core-retrospective-replay-result.json`

This confirms a benchmark-adapter mismatch on the historical cohort; it does not establish a new 24-case holdout or superiority over external resolvers.

## Claim limits

This is a retrospective same-cohort diagnostic, not a new independent holdout. It does not replace or erase the original 22/24 result. The reference labels are external version-applicability labels, not human AppSec gold. No exploitability, deployment safety, security clearance, superiority, customer adoption, or ranking-improvement claim is made.

## Acceptance criteria

- All 12 pinned advisory source hashes verify.
- All 24 historical target/version pairs map uniquely to the frozen protocol.
- The production core is called directly; the historical Phase5BM candidate is not used as the new candidate.
- The old Phase5BN 22/24 result remains unchanged.
- Per-case output identifies improvements and any regressions.
- If production core does not match a reference label, the result records the discrepancy; it must not force a positive score.
