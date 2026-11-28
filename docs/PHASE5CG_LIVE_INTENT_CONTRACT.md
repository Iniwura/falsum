# Phase 5CG — live SECURITY_REVIEW Intent contract

## Why this check exists

The current published sources disagree about the scoring class for FALSUM's target:

- The Season II [Model Economy mission page](https://hackathon.telegraphprotocol.com/missions/model-economy) labels `SECURITY_REVIEW` **Hybrid**.
- The Anjoman [Intents documentation](https://anjoman.ai/docs/using/intents) lists `SECURITY_REVIEW` among seeded **Judgment** prefixes and describes `_GENERAL` children for judgment prefixes.
- The migrated/closed [bounty #96](https://github.com/telegraphprotocol/bounties/issues/96) described `SECURITY_REVIEW_GENERAL` as judgment.

These pages may describe different revisions. The current node is authoritative for the live Intent class and scoring configuration. A wrong assumption would misdirect both the material and adapter work.

## Read-only verification

The new [Phase 5CG workflow](../.github/workflows/phase5cg-live-intent-contract.yml) performs two public GET requests:

- `GET /engine/v1/intents/SECURITY_REVIEW_GENERAL` for the current Intent class, request/response schema and miner count.
- `GET /api/wasm?resolve=SECURITY_REVIEW_GENERAL` for the current resolved scorer, family, inheritance and routing state.

The parser is bounded, rejects duplicate JSON keys and mismatched Intent names, records only schema field names and hashes, and never persists full answer or prompt data. It does not sign, pay, register, upload or write to Telegraph.

Reproduce locally:

```bash
PYTHONPATH=src python -m unittest discover -s tests -p 'test_phase5cg_live_intent_contract.py' -v
PYTHONPATH=src python -m falsum.phase5cg_live_intent_contract --out /tmp/SECURITY-REVIEW-INTENT-CONTRACT.json
```

The hosted workflow publishes an aggregate-only JSON artifact. A mismatch between the Intent class and resolved scorer is recorded as a discrepancy, not hidden or silently normalized.

## Interpretation limits

This is protocol-configuration evidence, not a miner-quality benchmark. It does not establish that a scorer passed a hidden Stage 2 competition, that the Intent was routed in a particular epoch, or that FALSUM's evaluation rows were used. The public pool APIs do not expose per-row ranking-use records.

## Next step

Use the live result to correct the repository's Intent-class and evaluation-material description. If the live node confirms `hybrid`, determine which checkable truth-source component is required in addition to judgment material. If it confirms `judgment`, document the mission-page discrepancy and continue with preference-pair material and a judgment adapter. Do not register an adapter or upload material as part of this phase.
