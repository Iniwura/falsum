# Phase5EG — PR Guard routed-response and fallback compatibility replay

**Status:** full replay implementation committed; exact-head CI pending.  
**External app:** [anvithagowda098/pr-guard](https://github.com/anvithagowda098/pr-guard) at commit [`f9c9c3d109fb75c1e2e7fcd61a709867883666a0`](https://github.com/anvithagowda098/pr-guard/commit/f9c9c3d109fb75c1e2e7fcd61a709867883666a0).  
**Telegraph issue:** [bounties #187](https://github.com/telegraphprotocol/bounties/issues/187).

## Why this integration exists

The public app issue reports that `SECURITY_REVIEW_GENERAL` routed to miner 77003, which returned 100 raw GitHub advisories unrelated to the requested package or diff. The issue reports 32 miners and zero evaluators at the time of its report; those counts have not been independently re-queried.

The app's pinned `judgeRouted` rejects the raw response. Its `runCheck` then disables further routing for this intent during that run and asks a vetted fallback directly. This replay exercises that actual app pipeline with the app's published captured responses.

## Frozen source inputs

The original routed fixtures and the fallback fixtures are pinned by Git blob identity in [the protocol](../data/phase5eg_pr_guard_routed_fixture_protocol.json). The fallback-fixture supplement was committed before the pipeline replay implementation.

| Case | Routed fixture | Direct fallback fixture |
|---|---|---|
| npm `lodash@4.17.15` | [77003 raw routed response](https://github.com/anvithagowda098/pr-guard/blob/f9c9c3d109fb75c1e2e7fcd61a709867883666a0/test/fixtures/miner-responses/ROUTED/security-review-lodash-77003-off-target.json) | [77010 deps.dev response](https://github.com/anvithagowda098/pr-guard/blob/f9c9c3d109fb75c1e2e7fcd61a709867883666a0/test/fixtures/miner-responses/SECURITY_REVIEW/77010-npm-lodash-4.17.15-200-paid.json) |
| JavaScript diff | [77003 raw routed response](https://github.com/anvithagowda098/pr-guard/blob/f9c9c3d109fb75c1e2e7fcd61a709867883666a0/test/fixtures/miner-responses/ROUTED/security-review-diff-77003-off-target.json) | [5530 Verity response](https://github.com/anvithagowda098/pr-guard/blob/f9c9c3d109fb75c1e2e7fcd61a709867883666a0/test/fixtures/miner-responses/SECURITY_REVIEW_GENERAL/5530-review-sqli-eval-diff-200-paid.json) |

The package routed fixture contains zero `lodash` and zero `4.17.15` matches across 100 advisories. The diff fixture has two SQL-injection/eval keyword overlaps, but both advisories concern unrelated products. Keyword overlap is not target relevance.

The direct fallback captures are published historical paid responses. This replay reuses those files; it does not make new paid calls.

## Replayed application behavior

The workflow:

1. Runs PR Guard's own routed-fixture regression.
2. Calls its exported `judgeRouted` on the same two routed captures.
3. Calls the pinned app's actual `runCheck` with a mocked Telegraph transport that returns only the pinned routed and direct-fallback captures.
4. Verifies the configured fallback miner, endpoint, payload, normalizer, local confirmation and final app policy decision.
5. Passes the raw routed advisory arrays to FALSUM's `phase5ar_response_integrity.assess`.

Expected behavior, asserted by the frozen protocol:

| Stage | Package | Code diff |
|---|---|---|
| Routed miner | 77003 | 77003 |
| Routed result | Rejected as raw/off-target | Rejected as raw/off-target |
| Direct fallback | 77010 | 5530 |
| Fallback normalizer | `depsdev-version` | `verity-security` |
| Fallback outcome | 6 findings, HIGH, registry-confirmed | 2 findings, CRITICAL after local-rule corroboration |
| PR Guard app policy | BLOCK | BLOCK |
| FALSUM gate on raw routed array | REVIEW / `NO_VALID_ANSWER` | REVIEW / `NO_VALID_ANSWER` |

The FALSUM result applies only to the raw routed array: it does not grant security clearance. The subsequent direct fallback and BLOCK decision are PR Guard's own app pipeline, not a FALSUM verdict.

The pipeline harness verifies that the routed call occurs once, the configured direct fallback is used next, and `SECURITY_REVIEW_GENERAL` routing is marked unhealthy for the rest of that run. It uses no live Telegram/Telegraph transport.

## Run locally

From the FALSUM repository root, after checking out the pinned PR Guard source into `external/pr-guard`:

```bash
git -C external/pr-guard checkout f9c9c3d109fb75c1e2e7fcd61a709867883666a0
npm --prefix external/pr-guard ci
node --test --test-name-pattern="routed SECURITY_REVIEW_GENERAL went to miner 77003" external/pr-guard/test/normalize.test.js
node scripts/phase5eg_pr_guard_baseline.mjs external/pr-guard /tmp/phase5eg-baseline.json
node scripts/phase5eg_pr_guard_pipeline.mjs external/pr-guard /tmp/phase5eg-pipeline.json
PYTHONPATH=src python scripts/phase5eg_replay_pr_guard_fixtures.py external/pr-guard /tmp/phase5eg-baseline.json --out /tmp/phase5eg-report.json
```

The hosted workflow performs the pinned checkout and verifies all four fixture Git blobs. Artifacts contain aggregate metadata only; raw advisory bodies are not copied.

## Claim limits

This is a retrospective compatibility replay of two known external cases. It is not a held-out benchmark, human gold, a false-acceptance estimate, independent reproduction, FALSUM adoption, Ranking use or proof of network scoring improvement. PR Guard's own app code and tests are a baseline, not an independent evaluator. The direct fallback's findings are not independently adjudicated by this replay. No internal score increase is claimed.

No live asks, payments, wallet/signature actions or external writes occur. PR Guard has not adopted FALSUM; no maintainer confirmation or independent developer reproduction is recorded.

## Reporting-label correction

The first PR #240 aggregate used the field name `exact_policy_agreement`. That wording was too strong: PR Guard's raw-route disposition is `REJECT_ROUTED_ANSWER`, while FALSUM's is `REVIEW`. They are distinct decisions, even though both withhold security clearance at the raw-route stage. The corrected report uses `both_withheld_clearance_on_raw_route` and records the two dispositions separately. The later PR Guard direct fallback and final BLOCK decisions remain in the separate Node pipeline report. This is a reporting-precision correction, not a result change or accuracy claim.
