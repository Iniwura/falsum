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

## Claim limits

This is a retrospective same-cohort diagnostic, not a new independent holdout. It does not replace or erase the original 22/24 result. The reference labels are external version-applicability labels, not human AppSec gold. No exploitability, deployment safety, security clearance, superiority, customer adoption, or ranking-improvement claim is made.

## Acceptance criteria

- All 12 pinned advisory source hashes verify.
- All 24 historical target/version pairs map uniquely to the frozen protocol.
- The production core is called directly; the historical Phase5BM candidate is not used as the new candidate.
- The old Phase5BN 22/24 result remains unchanged.
- Per-case output identifies improvements and any regressions.
- If production core does not match a reference label, the result records the discrepancy; it must not force a positive score.
