# Phase5BR — ACP provider lifecycle hardening

## Finding

The original prepare-only event handler's documented invariant says the provider waits for the buyer requirement after `job.created`, but the implementation accepted a requirement message before the creation event and could return `READY_FOR_BUDGET`. It also did not bind the job-created client/provider/evaluator fields as a required participant set, did not require the provider role for message envelopes, did not compare the funded amount to the budget-set amount, and did not reject events after a terminal state. A submitted event could also be observed before funding.

The ACP v2 event contract at the pinned upstream source defines `job.created` with client/provider/evaluator, `budget.set` and `job.funded` with amounts, `job.submitted` with provider, `job.completed` with evaluator and `job.rejected` with rejector. Source: [ACP v2 event types](https://github.com/Virtual-Protocol/acp-node-v2/blob/392dcc6eb17a6884c214c21aff31afa1b99f45ae/src/events/types.ts).

## Changes

- Require provider role on both system and message envelopes.
- Reject requirement messages before `job.created`.
- Bind buyer, provider and evaluator from the job-created event; require valid EVM addresses and exact provider-wallet match.
- Require requirement sender and funded-job client to match the original buyer.
- Require a positive finite budget amount and require funded amount to equal the recorded budget amount. The comparison deliberately does not assume token decimals or raw-unit conversion.
- Require `job.submitted` only after funding, with the expected provider identity; reject duplicate submissions.
- Require `job.completed` only after submission and from the recorded evaluator; constrain a rejector to a known job participant.
- Treat terminal state as final; any subsequent event returns HOLD.
- All outputs remain prepare-only. `mutation_executed` remains false. No ACP job, payment, wallet, signer, transaction or settlement is performed.

## Tests

The original three constructed acceptance/safety tests remain. New regressions cover out-of-order requirement, participant binding, budget/funding mismatch, malformed identities, provider role, submission order and post-terminal events. The dedicated workflow also runs the adjacent ACP acceptance, provider preparation and Telegraph binding suites.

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

**Status: implementation committed; exact-head CI pending.**
