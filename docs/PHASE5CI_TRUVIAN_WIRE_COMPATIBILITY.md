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

## Truvian request mode

The pinned Truvian README explicitly states that its token preflight uses
`SECURITY_REVIEW_GENERAL` as a stand-in for
`SMART_CONTRACT_AUDIT_GENERAL`, which the node has not opened. Its memo
purchase therefore uses `params.token`, while the current canonical
SECURITY_REVIEW request expects `params.target`.

Phase 5CI classifies the exact token-only shape as
`DOCUMENTED_PROXY_INTENT_REQUEST`. It is not counted as a canonical request,
silently rewritten, or reported as a Truvian defect. Any other shape is
reported as incompatible.

## Validation and reporting

- Validate the four off-chain response fields and enum values.
- Validate numeric count as finite, nonnegative, and not boolean.
- Validate that issues is a list and summary is a string.
- Produce an on-chain projection containing only verdict and count.
- Report per-memo status codes and aggregate counts only.
- Do not retain raw token addresses, issue text, summaries, or full response
  bodies.
- Preserve the existing digest and signature checks.
- Report all seven memos or count an external availability/integrity failure.

The exact results, including invalid or missing fields, are determined by the
hosted replay. No result is assumed in this protocol.

## Limits

A schema-valid response is not necessarily correct or secure. The Truvian
proxy request is not canonical SECURITY_REVIEW input. The existing memo
signatures authenticate their envelopes, not the truth of miner claims. This
does not measure accuracy, false acceptance, false rejection, independent
adoption, hidden evaluator ranking, or Telegraph network improvement.

No paid calls, wallet transactions, signing, memo creation, external state
mutation, model inference, or private evaluation material are used.
