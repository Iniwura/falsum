# Phase5EG — PR Guard routed-response and fallback compatibility replay

**Status:** merged and verified. PR #240 squash commit: [`bd8a4c74446136d8f23c934f1304ca8349eab6d3`](https://github.com/Iniwura/falsum/commit/bd8a4c74446136d8f23c934f1304ca8349eab6d3).  
**External app:** [anvithagowda098/pr-guard](https://github.com/anvithagowda098/pr-guard) at commit [`f9c9c3d109fb75c1e2e7fcd61a709867883666a0`](https://github.com/anvithagowda098/pr-guard/commit/f9c9c3d109fb75c1e2e7fcd61a709867883666a0).  
**Telegraph issue:** [bounties #187](https://github.com/telegraphprotocol/bounties/issues/187).

## Exact-head verification

- PR-triggered [Phase5EG workflow 46521679337](https://github.com/Iniwura/falsum/actions/runs/46521679337) passed on code head `7513adc6558a6953759a9ac6fd0640b2f1bede60`. Aggregate artifact [15427152262](https://github.com/Iniwura/falsum/actions/runs/46521679337/artifacts/15427152262), SHA-256 `1e4113ac4e06019fb0f832303c150f39667b5c1027a77f6ba9ed52179ca915f9`.
- The push-triggered [Phase5EG workflow 46521667545](https://github.com/Iniwura/falsum/actions/runs/46521667545) passed on the same head. Aggregate artifact [15427232959](https://github.com/Iniwura/falsum/actions/runs/46521667545/artifacts/15427232959), SHA-256 `926e121e78a2b83ac3cff33db7ab0ca1ddd9f55823296133c32a464ebcd5c1b7`.
- Both reports: 2/2 routed rejections, 2/2 direct fallback successes, 2/2 PR Guard app BLOCK decisions, FALSUM REVIEW 2/2, `held_out_accuracy=null`.
- The full Foundation PR run [46521679403](https://github.com/Iniwura/falsum/actions/runs/46521679403) passed Python 3.11/3.12/3.13, Phase5EG, Phase5CO and Phase5DP. Other PR workflows listed in the scorecard also passed.
- Vercel preview status was rate-limited by the free-tier build cap; no paid upgrade was attempted.
- One attempt to post the result on official issue #187 returned HTTP 403 (Resource not accessible by integration). No comment was posted and no alternate identity or repeat attempt was used.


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

The first PR #240 aggregate field `exact_policy_agreement` overstated the relationship: PR Guard's raw-route disposition is `REJECT_ROUTED_ANSWER`, while FALSUM's is `REVIEW`. They are distinct decisions. Both withhold security clearance at the raw-route stage, but they are not exact policy agreement. The corrected Python report is schema v2 and uses `both_withheld_clearance_on_raw_route`, with an explicit raw-route-only comparison scope. PR Guard's subsequent direct fallback and final BLOCK outcomes remain in the separate Node `runCheck` pipeline report.

The corrected script blob was verified in [PR #242 workflow 46522816764](https://github.com/Iniwura/falsum/actions/runs/46522816764) on head `b29667b887262617c496bcf55c66f7aee5f21a38`; artifact [15427778078](https://github.com/Iniwura/falsum/actions/runs/46522816764/artifacts/15427778078), SHA-256 `efd54aed7a28ad489bdc018f24fb9e26c1b0c827cccbd49ce458a0016a32dc59`. Corrected summary: two PR Guard route rejections, two FALSUM reviews, and two raw-route cases where both withheld clearance; `held_out_accuracy=null`. This is a reporting-precision correction only. It does not change any case result or the 78/100 score.

## Corrected schema v2 — current-main verification

- [PR #243](https://github.com/Iniwura/falsum/pull/243) merged as `2fd8c366f1aa418b3382a4e6b3ccb335a3fb5217`.
- Exact-head [workflow 46523160478](https://github.com/Iniwura/falsum/actions/runs/46523160478) passed on `81762c9216b671ecdbda6467eda7dd5a605cb2bc`; artifact [15427074575](https://github.com/Iniwura/falsum/actions/runs/46523160478/artifacts/15427074575), SHA-256 `ec4f48ea552b982b88cd60a452deca76ffe7ac11e03375c6907950ea106186cb`.
- Corrected raw-route summary: 2 PR Guard rejections, 2 FALSUM REVIEW results, 2 cases where both withheld clearance; `held_out_accuracy=null`. The separate Node pipeline reports 2 direct fallback successes and 2 PR Guard BLOCK decisions.
- Foundation, Phase5CO, Phase5DP, Phase5DG, Phase5DO, Phase5E, Phase5DR, Phase5CE, Playwright, counterfactual and official-data diagnostic PR workflows passed. Vercel remained rate-limited by the free-tier build cap; no paid upgrade was attempted.
- This is still a two-case retrospective compatibility replay, not human gold, a blind benchmark, accuracy improvement, adoption, independent reproduction or Ranking use. Score impact: none.
