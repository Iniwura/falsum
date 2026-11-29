# Phase 5CG — live SECURITY_REVIEW Intent contract

## Why this check exists

The current published sources disagree about the scoring class for FALSUM's target:

- The Season II [Model Economy mission page](https://hackathon.telegraphprotocol.com/missions/model-economy) labels `SECURITY_REVIEW` **Hybrid**.
- The Anjoman [Intents documentation](https://anjoman.ai/docs/using/intents) lists `SECURITY_REVIEW` among seeded **Judgment** prefixes and describes `_GENERAL` children for judgment prefixes.
- The migrated/closed [bounty #96](https://github.com/telegraphprotocol/bounties/issues/96) described `SECURITY_REVIEW_GENERAL` as judgment.

These pages may describe different revisions. The current node is authoritative for the live Intent class and scoring configuration. A wrong assumption would misdirect both the material and adapter work.

## Read-only verification

The [Phase 5CG workflow](../.github/workflows/phase5cg-live-intent-contract.yml) performs three bounded public GET requests:

- `GET /engine/v1/intents/SECURITY_REVIEW_GENERAL` for the live class, family, request/response schema and miner count.
- `GET /api/wasm?resolve=SECURITY_REVIEW_GENERAL` for the actual scorer, family fallback, inheritance and routing state.
- `GET /api/wasm?intent=SECURITY_REVIEW` for the family-level champion and historical registration states.

Each response has a 4 MiB hard cap. The resolver response is 332,133 bytes, so the original 256 KiB cap was too small; that first hosted run failed closed, and the cap was raised without removing the bound. The parser rejects duplicate JSON keys, wrong Intent/family identities and malformed typed fields. It stores only schema names, allowlisted public registration metadata, short rejection reasons, response hashes and byte counts. It never persists full prompt, answer or private evaluation-row content. It does not sign, pay, register, upload or write to Telegraph.

## Observed live contract — 28 November 2026

The exact-head read is [GitHub Actions run 46155084298](https://github.com/Iniwura/falsum/actions/runs/46155084298), head `4cb5de9bf5384ff6f19633213b31aa316a0cefbc`. Its aggregate artifact is [15267142581](https://github.com/Iniwura/falsum/actions/runs/46155084298/artifacts/15267142581), ZIP SHA-256 `d316ded17fd66b4c8868e3bcaf08854debdc2de2cf588a414a942511adb3c8f0`.

| Live field | Observed value |
|---|---|
| Intent | `SECURITY_REVIEW_GENERAL` |
| Class / family | `judgment` / `SECURITY_REVIEW` |
| Miner count | 37 |
| Request parameters | `target` |
| Response fields | `verdict`, `vulnerability_count`, `issues`, `summary` |
| Resolved scorer | `judgment` |
| Served by | `GENERIC` |
| Inherited / generic fallback / routed | `true / true / true` |
| Family champion | none |
| Family historical entries | 5 (2 superseded, 2 rejected, 1 deregistered) |

The live Intent's adapter-registration metadata identifies `module=evaluator_adapter`, `register_on=SECURITY_REVIEW`, and `tested_as=judgment`. The `serves_intent` member is a schema descriptor, not a registration-status value. No explicit `registered` flag is present. The family read shows no current SECURITY_REVIEW champion; the child currently falls back to GENERIC. Do not claim that FALSUM has a registered or active adapter.

The five historical family entries explain why an old package must not be reused:

- Registration 93 was superseded after the Foundation Model changed; its recorded score was 0.8214286 on the old `modernbert-base-lora16-v1` foundation.
- Registration 900109 was superseded because it was built for foundation hash `0a49b325…`, while the current node reports `675c4647…`.
- Registration 134 was rejected because its runnable URL returned HTTP 303 and refused the batch request.
- Registration 109 was rejected after three attempts because its temporary Cloudflare hostname no longer resolved.
- Registration 59 was deregistered after repeated runnable-endpoint connection timeouts.

The first two are stale-foundation history, not evidence that a current MiniCheck package fails. The last three are executor/availability failures, not model-quality results.

## Current adapter compatibility

The [current scoring-model page](https://anjoman.ai/docs/scoring/current-models), updated 28 November, pins MiniCheck-DeBERTa-v3-Large, 512 tokens, a `lora-v2` safetensors package, and foundation hash `675c4647…`. The current [Build an Evaluator Adapter guide](https://anjoman.ai/docs/scoring/build-a-scoring-module) also describes MiniCheck. The [participant adapter kit](https://github.com/telegraphprotocol/telegraph-wasm-baseline) README targets that MiniCheck release.

The separate [Train an Evaluator Adapter guide](https://anjoman.ai/docs/scoring/train-a-scoring-adapter), last updated 25 November, still contains a ModernBERT/`lora-v1` workflow. That is inconsistent with the 28 November current-model page and kit. Use the current-model manifest and participant kit as the compatibility source; do not build or register a ModernBERT/`lora-v1` package. No adapter is trained or packaged in this phase.

Reproduce locally:

```bash
PYTHONPATH=src python -m unittest discover -s tests -p 'test_phase5cg_live_intent_contract.py' -v
PYTHONPATH=src python -m falsum.phase5cg_live_intent_contract --out /tmp/SECURITY-REVIEW-INTENT-CONTRACT.json
```

The hosted workflow publishes an aggregate-only JSON artifact. A mismatch between the Intent class and resolved scorer is recorded as a discrepancy, not hidden or silently normalized.

## Interpretation limits

This is protocol-configuration evidence, not a miner-quality benchmark. It does not establish that a scorer passed a hidden Stage 2 competition, that the Intent was routed in a particular epoch, or that FALSUM's evaluation rows were used. The public pool APIs do not expose per-row ranking-use records.

## Next step

Treat this as a judgment Intent. Continue with authentic, balanced preference-pair material and a MiniCheck-compatible adapter path only after its data and model compatibility gates pass. The existing 14-pair V2 packet is generated/unverified, not human-adjudicated, and is insufficient for a credible adapter. The aggregate pool is active with 1,379 eligible rows from 11 submitters; the documented five-contributor rule is met. The node's live minimum is three, also met. FALSUM's own 20 rows are eligible, but the public API does not prove their inclusion in the active snapshot or their use in ranking.

Do not register an adapter, sign or upload material, spend the bond, or claim network use. First obtain independent source-disjoint human adjudication or a properly licensed paired corpus, and resolve the conflicting 25 November training page against the current 28 November MiniCheck manifest and kit.


## Typed wire contract read — 28 November 2026 (Phase 5CH)

The existing read-only workflow now preserves the live field types and bounded
on-chain constraints instead of recording field names alone.

[Exact-head run 46157461899](https://github.com/Iniwura/falsum/actions/runs/46157461899)
passed the deterministic contract suite and live public GET reads.
[Aggregate artifact 15268750270](https://github.com/Iniwura/falsum/actions/runs/46157461899/artifacts/15268750270)
was generated at 2026-11-28 14:59:38 UTC. The live Intent schema SHA-256 was
`5aa601520e854dafbf822e1fda4d227a699b55423a2c189e1a5d6ef64b1aadf0`.

| Layer | Field | Live contract |
|---|---|---|
| Request | `target` | required string |
| On-chain request | `target` | string, maximum 256 bytes |
| Response | `verdict` | enum: `Secure`, `Needs changes`, `Insecure` |
| Response | `vulnerability_count` | number |
| Response | `issues` | list |
| Response | `summary` | string |
| On-chain response | `verdict` | same three allowed values, maximum 256 bytes |
| On-chain response | `vulnerability_count` | number |

The live off-chain response contract exposes four fields, while the on-chain
response schema exposes only `verdict` and `vulnerability_count`. An adapter
must not claim that the issue list or summary is on-chain committed merely
because those fields appear in the off-chain response schema. The schema did
not expose a nested item contract for `issues` or a required flag for each
response field; those details remain unknown.

The Intent remains class `judgment`, resolved scorer `judgment`, served by
`GENERIC` with inherited generic fallback. The family module has no champion.
Five historical entries remain two superseded, two rejected and one
deregistered. This is not an active FALSUM adapter or a miner-quality result.

Phase 5CH retains only allowlisted schema semantics (type, requiredness,
enum/allowed values, bounded nested fields and byte caps). It excludes
descriptions, examples, defaults and arbitrary server metadata. It rejects
duplicate field names and bounds recursion/list sizes. The suite passed on the
exact PR head; this adds no benchmark accuracy or network-use claim.
