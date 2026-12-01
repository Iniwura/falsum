# Phase5BR — ACP provider lifecycle hardening

## Finding

The original prepare-only event handler's documented invariant says the provider waits for the buyer requirement after `job.created`, but the implementation accepted a requirement message before the creation event and could return `READY_FOR_BUDGET`. It also did not bind the job-created client/provider/evaluator fields as a required participant set, did not require the provider role for message envelopes, did not compare the funded amount to the budget-set amount, and did not reject events after a terminal state. A submitted event could also be observed before funding.

A second review found that the outer CLI session `jobId`/`chainId` were not cross-checked against the nested SDK entry's `onChainJobId`/`chainId`, the buyer could equal the provider, `setBudget` authorization was not checked before proposing a budget, and the lifecycle accepted any positive matching budget even though the registered offering and approved first-job cap are both 0.01 USDC. The normalizer also did not explicitly reject CLI envelopes marked as legacy or compare the session status with the event type.

The ACP v2 event contract at the pinned upstream source defines `job.created` with client/provider/evaluator, `budget.set` and `job.funded` with amounts, `job.submitted` with provider, `job.completed` with evaluator and `job.rejected` with rejector. Source: [ACP v2 event types](https://github.com/Virtual-Protocol/acp-node-v2/blob/392dcc6eb17a6884c214c21aff31afa1b99f45ae/src/events/types.ts).

## Changes

- Require provider role on both system and message envelopes.
- Cross-check the CLI session job/chain identifiers against the nested SDK entry identifiers whenever the nested identifiers are present; reject explicit legacy envelopes.
- Bind the session status to the latest system event using the pinned ACP v2 `JobSession` derivation: `job.created` → `open`, `budget.set` → `budget_set`, `job.funded` → `funded`, and corresponding submitted/terminal states. Requirement messages must arrive while status is `open`. Upstream source: [pinned jobSession.ts](https://github.com/Virtual-Protocol/acp-node-v2/blob/392dcc6eb17a6884c214c21aff31afa1b99f45ae/src/jobSession.ts).
- Require the CLI session status to match each system event's lifecycle state and require requirement messages to arrive while the job is open.
- Require buyer and provider to be distinct.
- Require the event's `setBudget` tool authorization before proposing the budget.
- Reject requirement messages before `job.created`.
- Bind buyer, provider and evaluator from the job-created event; require valid EVM addresses and exact provider-wallet match.
- Require requirement sender and funded-job client to match the original buyer.
- Require a positive finite budget amount and require funded amount to equal the recorded budget amount. The comparison deliberately does not assume token decimals or raw-unit conversion.
- Require `job.submitted` only after funding, with the expected provider identity; reject duplicate submissions.
- Require `job.completed` only after submission and from the recorded evaluator; constrain a rejector to a known job participant.
- Treat terminal state as final; any subsequent event returns HOLD.
- All outputs remain prepare-only. `mutation_executed` remains false. No ACP job, payment, wallet, signer, transaction or settlement is performed.

## Tests

The original constructed acceptance/safety tests remain. New regressions cover out-of-order requirement, participant binding, nested-envelope job/chain mismatch, session-status/event mismatch, distinct buyer/provider, set-budget tool authorization, fixed budget caps, malformed identities, provider role, submission order and post-terminal events. The dedicated workflow also runs the adjacent ACP acceptance, provider preparation and Telegraph binding suites.

Run locally:

```sh
python -m pip install -e .
PYTHONPATH=src python -m unittest discover -s tests -p 'test_phase5bb_acp_security_acceptance.py' -v
PYTHONPATH=src python -m unittest discover -s tests -p 'test_phase5bd_acp_provider_prepare.py' -v
PYTHONPATH=src python -m unittest discover -s tests -p 'test_phase5be_acp_provider_events.py' -v
PYTHONPATH=src python -m unittest discover -s tests -p 'test_phase5bg_telegraph_acp_binding.py' -v
```

## Limits

This hardens local event interpretation only. It does not authenticate event envelopes, verify on-chain amounts/receipts, confirm that a platform sandbox is accessible, provide a distinct buyer agent, prove independent Virtuals collaboration, or complete Discord showcase use case #08. The authenticated caller remains responsible for supplying original ACP history and caller-verified Telegraph custody. Live execution remains explicitly owner-approved and budget-capped in [Phase5BF](PHASE5BF_ACP_LIVE_EXECUTION_PREP.md).

**Status: additional fail-closed hardening committed to the existing draft PR.** Latest exact code/test head `d1340474c750e2c14c0f36dc45ed86bb30a7df63` passed the dedicated Phase5BR suite (33 tests); full PR-wide checks remain pending.
