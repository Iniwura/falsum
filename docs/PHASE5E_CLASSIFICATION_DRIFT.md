# Phase5E: node-derived catalogue / offline adapter-kit class drift

**Status: BLOCKED — do not build or register the SECURITY_REVIEW adapter from the current offline kit class map.**

This is a source-version compatibility finding, not a model-quality result or an assertion that a maintainer has confirmed a bug.

## What was compared

The audit pins two public repositories before reading any classification:

- [Telegraph bounties commit `d0789fe`](https://github.com/telegraphprotocol/bounties/commit/d0789fe004372341bf53121e9468ee66bd8bd0b2), whose commit message says the catalogue was resynced from the node. Its `catalog/intents.json` blob is `e1b2e6e46494d1911f4d607c9fa9d7770d715a27`.
- [Telegraph adapter kit commit `a2f02cd`](https://github.com/telegraphprotocol/telegraph-wasm-baseline/commit/a2f02cd52bff4e2969d5db01658806a2daa22cf5), the latest commit on the kit's `main` branch at the time of this audit.

The source identities are frozen in [the protocol](../data/phase5e-classification-drift-protocol.json). The workflow verifies both commit IDs and every listed Git blob before parsing. The protocol records a 29 November interpretation correction: non-whitelisted families are out of adapter scope, not class drift.

The bounties repository's [CONTRIBUTING.md](https://github.com/telegraphprotocol/bounties/blob/d0789fe004372341bf53121e9468ee66bd8bd0b2/CONTRIBUTING.md) says the catalogue and `tb intent` output are generated from the node and show the kind the network actually scores. It also says an adapter is registered on the parent family and that every Intent has the same kind as its family.

The kit's [`ResolveClass`](https://github.com/telegraphprotocol/telegraph-wasm-baseline/blob/a2f02cd52bff4e2969d5db01658806a2daa22cf5/pkg/adapterbuild/class.go) uses a DB-loaded class only when one has been loaded in-process; otherwise it falls back to its compiled offline classification. The builder normally runs offline. The compiled maps are in [`catalog.go`](https://github.com/telegraphprotocol/telegraph-wasm-baseline/blob/a2f02cd52bff4e2969d5db01658806a2daa22cf5/pkg/scoring/catalog/catalog.go) and [`compiled_class.go`](https://github.com/telegraphprotocol/telegraph-wasm-baseline/blob/a2f02cd52bff4e2969d5db01658806a2daa22cf5/pkg/scoring/catalog/compiled_class.go).

## Live node corroboration — 29 November 2026

The existing [read-only Phase5DF node probe](https://github.com/Iniwura/falsum/actions/runs/46233242971) queried the public node at `2026-11-29T06:23:27.299166Z`. Its [artifact](https://github.com/Iniwura/falsum/actions/runs/46233242971/artifacts/15298742181) (JSON SHA-256 `5b3c9474b42a3592b0ccb25adaf14989430821c45757f416965a5e7180642563`) reports:

- `SECURITY_REVIEW_GENERAL`: `class=judgment`, complete schema, `onchain.ready=true`
- `VULNERABILITY_TRIAGE_GENERAL`: `class=judgment`, complete schema, `onchain.ready=true`

The two detail-response body hashes are frozen in the protocol. This is an owner-run read-only GET probe, not independent developer reproduction. It corroborates that the node's class at that timestamp agrees with the node-derived bounties catalogue and disagrees with the kit's offline compiled class. It does not establish provider quality, ranking use, material acceptance or adoption.


## Exact result

The source-pinned comparison covers every on-network family in the catalogue:

| Measure | Result |
|---|---:|
| On-network families | 134 |
| Node-derived catalogue classes | 124 judgment, 4 hybrid, 6 deterministic |
| Kit adapter whitelist (11 judgment + 20 hybrid) | 31 |
| Families in the kit's compiled-hybrid map | 20 |
| Adapter families whose class agrees | 13 of 31 |
| Adapter-family class mismatches | 18 of 31 |
| Judgment/hybrid families outside the kit adapter whitelist (not treated as mismatches) | 97 |
| Deterministic families outside the kit adapter whitelist | 6 |
| Child/family class mismatches inside the catalogue | 0 |
| Kit-only adapter families absent from the node-derived catalogue | 0 |

All 18 explicit class mismatches are catalogue **judgment** versus kit **hybrid**. The kit's own `catalog.go` comment defines `judgmentOrHybrid` as the adapter-carrying whitelist (11 judgment plus 20 hybrid families), not as an exhaustive list of all node judgment/hybrid families. The 97 current judgment/hybrid families outside that whitelist are therefore reported as out of adapter scope, not as missing or erroneous. Among the 31 whitelisted families, 13 classes agree and 18 conflict.

Two directly relevant cases:

| Family | Node-derived catalogue | Offline kit |
|---|---|---|
| `SECURITY_REVIEW` | judgment | hybrid |
| `VULNERABILITY_TRIAGE` | judgment | hybrid |

The child `SECURITY_REVIEW_GENERAL` is also marked judgment in the node-derived catalogue. The kit's `compiledHybrid` contains `SECURITY_REVIEW`; `ResolveClass` strips the `_GENERAL` suffix and resolves the child through that family entry, yielding hybrid in offline mode.

This corrects the earlier Phase5E conclusion that the class issue was only a local export misconfiguration and that no node/kit drift had been established. The old pinned-kit test did prove what that kit commit does; it did not prove that the kit's compiled class was current for the node-derived catalogue.

## Consequence for Phase5E

Do not export the SECURITY_REVIEW package as `hybrid`, and do not treat a successful local `adapterbuild` as evidence that the node will accept it. The source contract currently disagrees. Keep [PR #192](https://github.com/Iniwura/falsum/pull/192) and stacked [PR #193](https://github.com/Iniwura/falsum/pull/193) draft until Telegraph maintainers reconcile the catalog/kit versions and a fresh exact-source check agrees.

This does not rescue the model work:

- PR #192's earlier adapter quality gate remains failed at 1/8.
- PR #193's frozen multi-repository dataset gate remains failed: answer-only surface probe 66.7% against the pinned 65% maximum, with duplicate prompts. Training and holdout scoring were skipped.
- Those candidate answers are FALSUM-derived, not human-authored provider responses. They are not Anjoman-eligible evaluation material.

No adapter package was built or uploaded by this audit. No registration, ranking, material admission, provider accuracy, or independent adoption is claimed.

## Reproduction

The workflow checks out the exact source commits, verifies Git object IDs, runs the parser tests, and produces an aggregate JSON artifact:

- Workflow: [Phase5E node-catalog / offline-kit class audit](../.github/workflows/phase5e-catalog-kit-class-drift.yml)
- Script: [`scripts/phase5e_audit_classification_drift.py`](../scripts/phase5e_audit_classification_drift.py)
- Protocol: [`data/phase5e-classification-drift-protocol.json`](../data/phase5e-classification-drift-protocol.json)
- Tests: [`tests/test_phase5e_classification_drift.py`](../tests/test_phase5e_classification_drift.py)

A successful workflow means the audit reproduced the pinned result. Its report can intentionally say `BLOCKED_CLASSIFICATION_DRIFT`; green CI is not a class-match or package-acceptance claim.

## External handoff and limits

The connected GitHub integration has read-only permission on both Telegraph repositories. No upstream issue or PR was posted, and no maintainer confirmation was received. The FALSUM report is the reproducible compatibility result available within current access.

Next external dependency: a Telegraph maintainer must confirm the authoritative class/version and update either the node-derived catalogue or the offline kit's compiled classification. Then rerun this exact audit against the newly pinned sources before any package build.

**Score impact: none.** Preserve the fixed internal score at 78/100 (19 technical, 17 coverage/originality, 13 measured improvement, 18 evidence/reproducibility, 11 ecosystem impact/adoption). This audit prevents a potentially invalid package path; it does not demonstrate improved measurement or external adoption.


## Official docs cross-check — 30 November 2026

The follow-up [official docs / node / offline-kit class contract report](PHASE5E_OFFICIAL_DOCS_CLASS_CONTRACT_2026-11-30.md) pins the current public docs repository at `telegraphprotocol/telegraph-docs@521aed4c701aa6e54683249cc33a4ecb27e1ca5c`.

The official [Intents guide](https://github.com/telegraphprotocol/telegraph-docs/blob/521aed4c701aa6e54683249cc33a4ecb27e1ca5c/using/intents.md) lists `SECURITY_REVIEW` in the Judgment (3) prefix table and says each child has the same class as its family. The official [Build an Evaluator Adapter guide](https://github.com/telegraphprotocol/telegraph-docs/blob/521aed4c701aa6e54683249cc33a4ecb27e1ca5c/scoring/build-a-scoring-module.md) says the class returned by `GET /engine/v1/intents/<intent>` is the class used to test the adapter and that registration belongs on the parent family.

This corroborates the node-derived catalogue and the owner-run 29 November node read (`SECURITY_REVIEW_GENERAL=judgment`). The pinned offline kit still resolves `SECURITY_REVIEW` as hybrid and strips `_GENERAL` before resolving the child. The correct current decision remains **blocked**: do not export or register a hybrid package until Telegraph reconciles the class map. The fresh exact-head audit adds a bounded public GET and verifies the three pinned repositories; it does not establish independent reproduction or model quality.

A recent search-indexed public Explore Intent result showed 91 `SECURITY_REVIEW_GENERAL` requests in the preceding 30 days and $0.91 estimated earnings. Its crawl was roughly three days before this 30 November run, so this is not a live snapshot. The dashboard defines earnings as an estimate, not verified buyer-funded revenue. Treat it as stale demand context only, not current network metrics, FALSUM adoption or Ranking impact. Internal score remains 78/100.


### Exact-head result — 30 November

[Workflow 46512778746](https://github.com/Iniwura/falsum/actions/runs/46512778746) passed 12/12 workflows on `0eb3ef5f2f1f670b03b5330b12f0c5871a964666`. Its [aggregate artifact](https://github.com/Iniwura/falsum/actions/runs/46512778746/artifacts/15422198909) confirms official docs, node catalogue and a fresh read-only node GET all return `judgment`, while the pinned offline kit returns `hybrid`. The live response was 56,672 bytes, `onchain.ready=true`, SHA-256 `6d58dc4ecaf9d75e15069c54edcab3497007505c79b3075e9a4465c9ff52ee22`.

This is a confirmed compatibility blocker. No package was built or registered. The audit's successful CI status means the mismatch was reproduced, not that it was resolved.
