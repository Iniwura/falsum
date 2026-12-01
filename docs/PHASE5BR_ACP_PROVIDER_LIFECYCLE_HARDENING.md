# Phase5BR — ACP provider lifecycle hardening

## Finding

The original prepare-only event handler's documented invariant says the provider waits for the buyer requirement after `job.created`, but the implementation accepted a requirement message before the creation event and could return `READY_FOR_BUDGET`. It also did not bind the job-created client/provider/evaluator fields as a required participant set, did not require the provider role for message envelopes, did not compare the funded amount to the budget-set amount, and did not reject events after a terminal state. A submitted event could also be observed before funding.

A second review found that the outer CLI session `jobId`/`chainId` were not cross-checked against the nested SDK entry's `onChainJobId`/`chainId`, the buyer could equal the provider, `setBudget` authorization was not checked before proposing a budget, and the lifecycle accepted any positive matching budget even though the registered offering and proposed first-job safety cap are both 0.01 USDC. The normalizer also did not explicitly reject CLI envelopes marked as legacy or compare the session status with the event type.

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


## 1 December 2026 — second-pass lifecycle review

A second review of the exact pinned ACP v2 event contract added four further fail-closed conditions:

- The nested SDK entry must carry its own `chainId` and `onChainJobId`, and the system event must carry an explicit matching `jobId`; missing identifiers are no longer silently filled from the outer CLI session envelope.
- Zero-address identities are rejected. The designated evaluator must be distinct from the provider, preventing the seller from approving its own delivery.
- A `job.submitted` event is accepted only after the provider has successfully prepared a deliverable from the funded event. Observing `job.funded` alone is not proof that FALSUM prepared a result; missing history or failed binding leaves the preparation flag false.
- A `job.rejected` event may be issued by the designated evaluator as well as the buyer/provider participants, consistent with the pinned ACP v2 evaluator tool matrix.

New regressions cover zero addresses, missing nested/event job identifiers, evaluator/provider separation, a submission arriving after failed preparation, and a rejection by a distinct designated evaluator. These changes remain prepare-only and do not authenticate external event streams or execute ACP mutations.

**Latest code commit:** `4b51b3a837009bfe12aa56aa10889ab5cd48e94a`  
**Latest test commit:** `36b0b248f2b3f3e86855b4632d0d8e4e0802f15c`  
**Status:** exact-head GitHub checks not yet observed at time of this documentation update. The previous exact head `879d585df63ad7c9d95fb2c397cb1884ac07cb10` passed all 11 listed workflows; its Phase5BR test suite had 33 passing tests.

## Buyer identity status

The owner confirmed on 1 December that no separate buyer agent has been registered. The existing FALSUM provider remains registered and is not to be recreated. A distinct buyer/requestor identity and its restricted smart-wallet setup are still required for the self-evaluation workflow. No buyer registration, wallet creation, signer permission change, funding, paid Telegraph request, ACP job, submission, completion or settlement has been performed.


The 0.01 USDC constant is explicitly named `PROPOSED_BUDGET_CAP_USDC`: it matches the existing offering and bounds the local planner only. It is not a wallet authorization, funding approval, or permission to create or complete a live job.
