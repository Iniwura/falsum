# Phase5DW — live Telegraph evaluator route and Intent lifecycle

**Status:** read-only live node evidence. No evaluator accuracy, ranking improvement, adapter identity, row-level use, or external adoption is claimed.

## Why this readback was needed

Phase5DF already recorded exact canonical Intent names, schemas, listed providers, and aggregate EvalPool state. It omitted the public evaluation and lifecycle fields returned by each Intent detail endpoint. Those fields are necessary to distinguish an adapter-backed route from a generic evaluator and an active Intent from one that is only registered.

## Reproduction

The existing Phase5DF workflow now captures allow-listed evaluator/lifecycle metadata:

- [Workflow 46369887516](https://github.com/Iniwura/falsum/actions/runs/46369887516)
- Exact source head: 1bf5f2b0667ec7bbffd230e670145279306c379b
- [Artifact 15353468943](https://github.com/Iniwura/falsum/actions/runs/46369887516/artifacts/15353468943)
- Artifact size: 13,327 bytes
- ZIP SHA-256: afe1222d631a46e2d051475ab50a6bf2a212d86f28792fa1317e575c5c71fe4c
- 13 offline Phase5DF contract tests passed before the live GET read.

Re-run from the repository root:

    PYTHONPATH=src python -m unittest discover -s tests -p 'test_phase5df_live_intent_probe.py' -v
    PYTHONPATH=src python -m falsum.phase5df_live_intent_probe --timeout 20 --max-intents 24 --packet data/phase5bq-anjoman-pair-candidate-packet-v2.json --jsonl data/phase5bq-anjoman-upload-preview-v2.jsonl --output /tmp/phase5dw-live-intent-readback.json

## Observed live evaluator routes

At the workflow's read time, the node returned eight exact canonical mission-family Intents:

| Intent | Evaluator route | Lifecycle | Interpretation |
|---|---|---|---|
| CODE_PATCH_VERIFY_GENERAL | generic | active | Generic evaluator route |
| CRYPTO_TRANSFER_VERIFY_GENERAL | generic | registered | Schema incomplete |
| EVENT_OUTCOME_RESOLUTION_GENERAL | generic | active | Generic evaluator route |
| ONCHAIN_METRIC_VERIFY_GENERAL | generic | active | Generic evaluator route |
| SECURITY_REVIEW_GENERAL | generic | active | No adapter-backed route reported for this child Intent |
| SMART_CONTRACT_AUDIT_GENERAL | adapter | registered | Adapter route reported, but no input/output format |
| VULNERABILITY_TRIAGE_GENERAL | generic | active | Generic evaluator route |
| WASH_TRADING_DETECTION_GENERAL | generic | active | Generic evaluator route |

All eight returned kind=judgment and bootstrap_evaluator=false. Seven report via=generic; one reports via=adapter. Two remain registered because the node reports no input and output response formats.

The two important distinctions are:

1. SECURITY_REVIEW_GENERAL is active but reports evaluation.via=generic, not adapter. The response does not identify which generic evaluator is active.
2. SMART_CONTRACT_AUDIT_GENERAL reports via=adapter but is still registered and uncallable because it has no request/response schema.

This does not prove whether a family-level FALSUM adapter is registered elsewhere, whether a generic evaluator is using any FALSUM logic, or whether FALSUM's submitted rows are in the active Ranking half. It also does not prove a miner score changed.

## Implementation changes

- Allow-list evaluation.kind, evaluation.via, and boolean evaluation.bootstrap_evaluator.
- Derive only ADAPTER_BACKED, GENERIC_EVALUATOR, or UNCLASSIFIED.
- Capture only bounded lifecycle state and timestamp; omit free-text lifecycle reasons from the artifact.
- Stop persisting the full detail JSON and raw body excerpt. The report retains HTTP status, body digest, and the sanitized summary.
- Tests cover adapter/generic/unknown values, malformed metadata, and omission of unreviewed fields.

## Safety and limitations

- GET-only public catalogue, Intent detail, miners and aggregate EvalPool reads.
- No /engine/v1/ask, POST, paid call, wallet, signature, upload, or account mutation.
- No row IDs, contributor addresses, raw response bodies, or provider endpoint URLs in the evaluator-route summary.
- The live response is a time-stamped snapshot, not a permanent truth claim.
- Owner-run CI is not independent developer reproduction.
- The public EvalPool endpoint still does not expose per-row Ranking use. Maintainer/validator confirmation or a private use record is required.

**Internal score remains 78/100.** No points are awarded for this readback. The official organizer score remains unassigned. No demo or official submission is authorized below the 90/100 internal gate.

## Next actionable handoff

1. Ask for the exact family-level SECURITY_REVIEW adapter identity and the mapping to SECURITY_REVIEW_GENERAL through an authorized maintainer path.
2. Obtain private per-row Ranking-use confirmation or keep network use explicitly unproven.
3. Keep the PR Guard corpus excluded pending permission and continue seeking a licensed, source-disjoint same-Intent response/reference corpus.
4. Do not merge PR #207 while its required Vercel/branch-protection gate is unresolved.
5. Merge PR #208 only after all exact-head workflows pass and review the final diff.
