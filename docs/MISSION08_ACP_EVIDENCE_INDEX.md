# Mission #08 ACP evidence index

Use [`MISSION08_FINAL_ACP_EVIDENCE_CLOSURE_2026-12-05.md`](MISSION08_FINAL_ACP_EVIDENCE_CLOSURE_2026-12-05.md) as the reviewer entry point.

| Evidence | Purpose |
| --- | --- |
| [`../evidence/mission08-final-acp-closure-2026-12-05.json`](../evidence/mission08-final-acp-closure-2026-12-05.json) | Sanitized consolidated result for Jobs 83120 and 83150, including receipt/block corroboration, amounts, commitments and limitations. |
| [`PHASE5BH_MISSION08_ACP_EVALUATOR.md`](PHASE5BH_MISSION08_ACP_EVALUATOR.md) | Acceptance contract and provider-fulfillment evaluator semantics. |
| [`MISSION08_83150_SETTLEMENT_REPLAY.md`](MISSION08_83150_SETTLEMENT_REPLAY.md) | Existing Job 83150 two-RPC reproduction and final limitation readback. |
| [`../scripts/finalize-mission08-acp-evidence.mjs`](../scripts/finalize-mission08-acp-evidence.mjs) | Read-only two-RPC finalizer; no ACP mutation or wallet access. |
| [`../evidence/mission08-83150-settlement-2026-12-04.json`](../evidence/mission08-83150-settlement-2026-12-04.json) | Existing sanitized Job 83150 verifier result. |
| [`../scripts/test-mission08-report-evaluator.mjs`](../scripts/test-mission08-report-evaluator.mjs) | Deterministic ACCEPT/REJECT/HOLD evaluator regression. |
| [`../scripts/test-acp-83150-settlement.mjs`](../scripts/test-acp-83150-settlement.mjs) | Settlement-control regression suite. |

The six transaction links are in the final closure report and machine package. The package intentionally does not publish private manifests, raw payloads or owner-local paths. Both jobs are `LIVE_SELF_CONTROLLED`; the buyer/provider addresses are distinct on chain, but no independent adoption is claimed. Exact completion-reason bytes were not recovered, and 1,000-micro-USDC residual outflows are not attributed as fees.
