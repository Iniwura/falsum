# Phase 5CI — Truvian / Telegraph live wire compatibility

## Purpose

Phase 5CH recovered the exact public `SECURITY_REVIEW_GENERAL` request and
response types. Phase 5CE already replays seven signed Truvian Shield memos.
Phase 5CI joins those two existing evidence sources to test the actual wire
shape of the published application responses against the current live Intent.

This is a compatibility check, not a miner-quality benchmark. It does not
relabel a documented proxy request as canonical or infer security correctness
from schema validity.

## Preimplementation freeze

The protocol and live contract snapshot were committed before the validator
or replay changes:

- Protocol: `data/phase5ci-truvian-wire-compatibility-protocol.json`
  - Git blob: `9fab43b4f980c9a974fd5d2cb73909502f71db25`
- Live contract: `data/phase5ci-security-review-wire-contract.json`
  - Git blob: `01faed47666a867b03831c8a7d1b2a22eb03c5e8`
  - Live Intent schema SHA-256:
    `5aa601520e854dafbf822e1fda4d227a699b55423a2c189e1a5d6ef64b1aadf0`
- Truvian source commit: `117e90c6b9024e8f96c0406e4b6f66d59d641422`
- Truvian README blob: `d50d3375105b495fecff4f730c20594b7f22a51d`
- Existing Phase 5CE protocol blob:
  `9251465a17153e5bb7bbd7ef05c9bc896c909768`
- Exact memo roster: `FKLfi2qT`, `WOYbyG3x`, `63zSY25V`,
  `B4k2AxbY`, `-gDEis7Y`, `JAdz203v`, `x0bwcUae`.

The source and roster are unchanged from Phase 5CE. No replacement IDs will
be added after observing replay results.

## Frozen live contract

Canonical request:

- Intent: `SECURITY_REVIEW_GENERAL`
- Exactly one required parameter: `target`
- Type: string
- On-chain request maximum: 256 UTF-8 bytes

Off-chain response:

- `verdict`: enum `Secure`, `Needs changes`, `Insecure`
- `vulnerability_count`: number
- `issues`: list
- `summary`: string

On-chain response projection:

- `verdict`
- `vulnerability_count`

The live schema does not expose an item schema for `issues` or required flags
for every off-chain response field. The on-chain schema does not include
`issues` or `summary`.

## Truvian request mode and precommit correction

The pinned Truvian README says that `SECURITY_REVIEW_GENERAL` is used as a
semantic stand-in for `SMART_CONTRACT_AUDIT_GENERAL`, which the node has not
opened. That statement concerns the task being asked, not the request
parameter name.

The precommitted Phase 5CI protocol incorrectly anticipated
`params.token`. Review of the pinned application source
`src/shield/preflight.ts` (Git blob
`3de968c428b2a305032d498627ce5858f9696111`) shows the security plan sends
`params.target`. The seven live signed memos independently confirm the same
shape: all seven have exactly the `target` parameter.

The original protocol JSON remains unchanged. Phase 5CI reports the
contradiction as **7/7 request-shape expectation mismatches** rather than
rewriting the frozen expectation. The observed `target` request is canonical
for the published `SECURITY_REVIEW_GENERAL` wire contract. The README's
semantic stand-in remains a separate limitation: the application is asking
for an audit-like task through the security-review Intent, but it is not
evidence that a dedicated audit Intent or family scorer is registered.

The exact token-only path remains implemented as a documented-proxy
classifier for completeness, but no live memo in this frozen sample used it.
This is a correction to our precommit assumption, not a Truvian defect.

## Hosted result — 28 November 2026

[Exact-head Phase 5CI workflow](https://github.com/Iniwura/falsum/actions/runs/46163830248)
ran on PR #146 head `704794988eac1eb3ff45d4d187c377525db3dce6`.
All three offline contract-test jobs (Python 3.11, 3.12 and 3.13) and the
seven-memo live replay passed. The
[aggregate-only artifact](https://github.com/Iniwura/falsum/actions/runs/46163830248/artifacts/15271190331)
has SHA-256
`0acb2bc15b1589e05cdfd3b43bf652e196ef156790554fd7d0efae362c1e58a3`.

| Check | Result |
| --- | ---: |
| Frozen / fetched / signature verified | 7 / 7 / 7 |
| Fetch or signature failures | 0 |
| Canonical `target` request shapes | 7 |
| Documented token-proxy request shapes | 0 |
| Frozen request-shape expectation mismatches | 7 |
| Complete valid response objects | 2 |
| Invalid response objects or present field types | 5 |
| Local on-chain projection eligible / ineligible | 3 / 4 |
| Exact FALSUM / Truvian security-finding agreement | 4 / 7 |
| Unsafe clean/scan divergences | 0 |
| Restrictive REVIEW divergences | 3 |

Invalid response details: three memos have no response object, two have an
invalid `issues` list type, and one has an invalid `vulnerability_count`
type (the latter memo also has an invalid `issues` type). Two complete
responses pass all four off-chain field checks. The three eligible local
projections each contain only `verdict` and `vulnerability_count`.

The three restrictive divergences remain compatibility differences, not
false-rejection labels or security ground truth. The two previously
maintainer-confirmed missing-code controls account for two; the WETH
holder-concentration case remains unresolved. No accuracy or score increase
is claimed.

## Validation and reporting

- Validate the four off-chain response fields and enum values.
- Validate numeric count as finite, nonnegative, and not boolean.
- Validate that issues is a list and summary is a string.
- Produce an on-chain projection containing only verdict and count.
- Report per-memo status codes, request-protocol mismatches, and aggregate
  counts only.
- Do not retain raw token addresses, issue text, summaries, or full response
  bodies.
- Preserve the existing digest and signature checks.
- Report all seven memos or count an external availability/integrity failure.

## Limits

A schema-valid response is not necessarily correct or secure. The
semantic stand-in for SMART_CONTRACT_AUDIT_GENERAL is not evidence of a
dedicated audit Intent registration. The existing memo signatures
authenticate their envelopes, not the truth of miner claims. This does not
measure accuracy, false acceptance, false rejection, independent adoption,
hidden evaluator ranking, or Telegraph network improvement.

No paid calls, wallet transactions, signing, memo creation, external state
mutation, model inference, or private evaluation material are used.
