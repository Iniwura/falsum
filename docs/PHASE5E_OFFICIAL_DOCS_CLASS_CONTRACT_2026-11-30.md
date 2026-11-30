# Phase5E official docs / node / offline-kit class contract — 30 November 2026

**Status: exact-head audit passed; live source conflict confirmed. Do not build or register the SECURITY_REVIEW adapter until the class conflict is reconciled.**

## Why this audit was added

The existing Phase5E audit compared the node-derived bounties catalogue with the offline adapter kit. The current official docs now make the class contract explicit enough to resolve a previous ambiguity: an intent has the same class as its parent family, and the class returned by the live node's intent-detail endpoint is the class used to test the adapter. The kit's offline map still classifies the target family differently.

## Frozen sources

- Official docs repository: [telegraphprotocol/telegraph-docs commit `521aed4c701aa6e54683249cc33a4ecb27e1ca5c`](https://github.com/telegraphprotocol/telegraph-docs/commit/521aed4c701aa6e54683249cc33a4ecb27e1ca5c)
  - `using/intents.md` blob: `34355af0e3a67b775785131920db28be9bf243fd`
  - `scoring/build-a-scoring-module.md` blob: `e77bc69111044cccaffe4595717af63ca810bb58`
- Node-derived catalogue: [telegraphprotocol/bounties commit `d0789fe004372341bf53121e9468ee66bd8bd0b2`](https://github.com/telegraphprotocol/bounties/commit/d0789fe004372341bf53121e9468ee66bd8bd0b2)
  - `catalog/intents.json` blob: `e1b2e6e46494d1911f4d607c9fa9d7770d715a27`
  - `CONTRIBUTING.md` blob: `e3405f0ee73bf73b792440cc645d9950420e5195`
- Offline adapter kit: [telegraphprotocol/telegraph-wasm-baseline commit `a2f02cd52bff4e2969d5db01658806a2daa22cf5`](https://github.com/telegraphprotocol/telegraph-wasm-baseline/commit/a2f02cd52bff4e2969d5db01658806a2daa22cf5)
  - `pkg/adapterbuild/class.go` blob: `583e3fe4c9f3806cc07e19cda493453b1e185998`
  - `pkg/scoring/catalog/compiled_class.go` blob: `a720c805a9c5752d955841071ed3b9ae2e446d6f`
  - `pkg/scoring/catalog/catalog.go` blob: `36b403031d6ee904c01bd82e6df89847c9785aed`

## Contract evidence

1. The official Intents guide lists `SECURITY_REVIEW` in the Judgment (3) prefix row. It says an intent takes the kind of its longest matching prefix and that a child intent has the same class as its family.
2. The official Build an Evaluator Adapter guide says every intent has the same class as its parent family; the class shown by `GET /engine/v1/intents/<intent>` is the class the adapter is tested with; registration is on the parent family.
3. The pinned node-derived catalogue records `SECURITY_REVIEW` as `judgment` and `SECURITY_REVIEW_GENERAL` as `judgment`.
4. The prior owner-run, read-only live-node observation [Phase5DF run 46233242971](https://github.com/Iniwura/falsum/actions/runs/46233242971) returned `class=judgment` for `SECURITY_REVIEW_GENERAL` at 2026-11-29 06:23:27 UTC. Its aggregate artifact is [15298742181](https://github.com/Iniwura/falsum/actions/runs/46233242971/artifacts/15298742181); recorded JSON SHA-256: `5b3c9474b42a3592b0ccb25adaf14989430821c45757f416965a5e7180642563`. This is owner-run read-only evidence, not independent reproduction.
5. The pinned offline kit places `SECURITY_REVIEW` in `compiledHybrid`. Its `ResolveClass` fallback strips `_GENERAL` and resolves the child through the family map, producing `hybrid` in offline mode.

**Expected result:** official docs, node-derived catalogue and the prior live node observation agree on `judgment`; the pinned offline kit says `hybrid`. This is a source-version compatibility blocker, not a local `--class` typo.

## New executable audit

- Protocol: [`data/phase5e-official-docs-class-contract-protocol.json`](../data/phase5e-official-docs-class-contract-protocol.json)
- Script: [`scripts/phase5e_verify_official_docs_class_contract.py`](../scripts/phase5e_verify_official_docs_class_contract.py)
- Tests: [`tests/test_phase5e_official_docs_class_contract.py`](../tests/test_phase5e_official_docs_class_contract.py)
- Workflow: [`.github/workflows/phase5e-official-docs-class-contract.yml`](../.github/workflows/phase5e-official-docs-class-contract.yml)

The workflow checks out all three exact source commits, verifies every listed Git blob, performs one bounded public GET to the live node's intent-detail endpoint, validates the class and on-chain readiness, and uploads only an aggregate report. It performs no provider call, payment, wallet action, signature, upload, registration or model training.

**Exact-head CI is pending.** The workflow's live GET is owner-run evidence, not independent reproduction. A green audit means the source contract was reproduced; it does not mean the kit is compatible.

## Public demand context

A recent search-indexed [Explore Intent catalogue result](https://anjoman.ai/dashboard/explore/intents) showed `SECURITY_REVIEW_GENERAL` with 91 requests in the preceding 30 days and estimated earnings of $0.91. The result was crawled roughly three days before this 30 November run, so it is not a live snapshot. The page explicitly says earnings are estimates based on successful requests multiplied by miner minimum price and are not verified buyer-funded revenue. Treat this only as stale public demand context, not current network metrics, FALSUM usage, adoption, a paid customer, a Ranking use record or a score improvement.

## Decision and limitations

- Keep [PR #192](https://github.com/Iniwura/falsum/pull/192) and [PR #193](https://github.com/Iniwura/falsum/pull/193) draft.
- Do not export the target as `hybrid`, build a package against the stale offline map, upload, register, pay a bond, or sign.
- Require a Telegraph maintainer to reconcile the public node/catalogue classification and the offline kit's compiled family map. The connected GitHub integration is read-only on the Telegraph repositories, so no upstream write or maintainer request was made.
- The existing model-quality gate remains failed at 1/8. This class-contract audit does not improve the model or supply missing human preference material.
- No independent AppSec adjudication, independent Solana reproduction, FALSUM Ranking use or adoption is established.

**Internal score impact: none.** Preserve 78/100 under the fixed rubric. Official Evaluators score remains unassigned/unknown. No demo below 90/100.


## Exact-head verification result

[Workflow run 46512778746](https://github.com/Iniwura/falsum/actions/runs/46512778746) passed all 12 workflows on FALSUM head `0eb3ef5f2f1f670b03b5330b12f0c5871a964666`.

The new [aggregate artifact 15422198909](https://github.com/Iniwura/falsum/actions/runs/46512778746/artifacts/15422198909) has SHA-256 `f81f9655808c1eea626d1be715d2c50b7d6aa7a8d744fc99ba7ec627647f60f1` and records:

| Source | `SECURITY_REVIEW_GENERAL` class |
|---|---|
| Official docs prefix contract | judgment |
| Node-derived family catalogue | judgment |
| Node-derived child catalogue | judgment |
| Fresh public node GET | judgment |
| Pinned offline adapter kit family | hybrid |
| Pinned offline adapter kit child resolution | hybrid |

The live node response was HTTP 200, `onchain.ready=true`, 56,672 bytes, SHA-256 `6d58dc4ecaf9d75e15069c54edcab3497007505c79b3075e9a4465c9ff52ee22`. The workflow is owner-run read-only evidence. It intentionally exits successfully while reporting `BLOCKED_OFFICIAL_CLASS_MISMATCH`; green CI is not a registration approval.

No adapter package was built, uploaded, registered, evaluated or promoted. The existing model-quality gate remains 1/8. No score change.
