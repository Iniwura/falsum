# Phase5EG — PR Guard routed SECURITY_REVIEW_GENERAL fixture replay

**Status:** frozen protocol and runnable harness prepared; exact-head CI pending.  
**External app:** [anvithagowda098/pr-guard](https://github.com/anvithagowda098/pr-guard) at commit [`f9c9c3d109fb75c1e2e7fcd61a709867883666a0`](https://github.com/anvithagowda098/pr-guard/commit/f9c9c3d109fb75c1e2e7fcd61a709867883666a0).  
**Telegraph issue:** [bounties #187](https://github.com/telegraphprotocol/bounties/issues/187).

## Why this integration exists

The public issue reports that `SECURITY_REVIEW_GENERAL` has 32 miners but zero evaluators, and that a routed request reached miner 77003, whose response was raw and unrelated to the requested target. The app's published tests reject that response and use its vetted fallback path.

This is a real application-level evaluator gap reported by the app author. The 32/0 counts are issue-reported, not independently re-queried. The app has not adopted FALSUM, and no external comment or patch was posted.

## Frozen inputs

The protocol is committed before the replay implementation:

- [Protocol JSON](../data/phase5eg_pr_guard_routed_fixture_protocol.json)
- `security-review-lodash-77003-off-target.json`, Git blob `0b3268f57d3e21d906e51be9aebf754347e5787d`
- `security-review-diff-77003-off-target.json`, Git blob `90088128cb12c4b55966e72165c6a8b311fdbfb2`

Both captures are from the external app's `ROUTED` fixture directory at the pinned commit. Each contains 100 raw advisory records from miner 77003.

The package fixture asks about npm `lodash@4.17.15`; none of the 100 records mention `lodash` or `4.17.15`. The code-diff fixture has two keyword overlaps for SQL injection/eval, but those records concern SourceCodester Food Ordering System and datamodel-code-generator, not the requested diff. This is why keyword overlap is not target relevance.

## Replay contract

The workflow runs the app's own routed-fixture regression, calls its exported `judgeRouted` baseline on the same captures, and passes the raw result arrays to FALSUM's `phase5ar_response_integrity.assess`.

Expected and required behavior:

- PR Guard: reject the routed answer and use its vetted fallback.
- FALSUM: `REVIEW`, reason `NO_VALID_ANSWER`, `security_clearance=false`.
- Never promote either raw response to clean or flag solely from the 100-item advisory list.

Run locally from the repository root after checking out the pinned external app into `external/pr-guard`:

```bash
npm --prefix external/pr-guard ci
node --test --test-name-pattern="routed SECURITY_REVIEW_GENERAL went to miner 77003" external/pr-guard/test/normalize.test.js
node scripts/phase5eg_pr_guard_baseline.mjs external/pr-guard /tmp/phase5eg-baseline.json
PYTHONPATH=src python scripts/phase5eg_replay_pr_guard_fixtures.py external/pr-guard /tmp/phase5eg-baseline.json --out /tmp/phase5eg-report.json
```

The hosted workflow performs the pinned checkout and blob verification. Its artifact contains aggregate metadata only; raw advisory bodies are not copied.

## Claim limits

This is a retrospective compatibility replay of two known external fixtures. It is not a held-out benchmark, human gold, a false-acceptance estimate, independent reproduction, FALSUM adoption, Ranking use or proof of network scoring improvement. The app's own test is a baseline, not an independent evaluator. No score increase is claimed. No live asks, payments, wallet/signature actions or external writes occur.
