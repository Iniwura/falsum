# FALSUM pre-demo handoff — 30 November 2026

## Current decision

**Internal score: 78/100. Pre-demo threshold: 90/100. No demo.** The fixed internal rubric remains technical 19/20, evaluation coverage/originality 17/20, measured improvement 13/20, evidence/reproducibility 18/20, ecosystem impact/adoption 11/20. Official Evaluators scoring is separate; no official score is known.

## Verified this run

- [PR #233](https://github.com/Iniwura/falsum/pull/233) merged as df193d758f6facbf68e5ce7a41b8eece44f0b9cd. All 9 exact-head workflows passed. The nine-record VulnSage auxiliary cohort is source-ID-disjoint from the 593-row base table but has 0/9 model-output coverage and no human references or same-intent Telegraph responses. This is the precise paired-corpus blocker, not a FALSUM accuracy result.
- [PR #234](https://github.com/Iniwura/falsum/pull/234) adds three pinned ResQ ProgramTest behavior probes. Exact current PR head: 5bee71d3781725c4933b3ed80625e9d4178945a4. Eight of nine PR workflows passed on the latest check; Phase5DX run [46475902523](https://github.com/Iniwura/falsum/actions/runs/46475902523) remained in progress installing the pinned Anchor CLI at the last observation. Prior head [run 46465682937](https://github.com/Iniwura/falsum/actions/runs/46465682937) passed 34/34 expected tests, 45 total, zero failures/ignored.
- ResQ source is pinned to 76ac2d3765b7d5defa403c1b141e898782b4c923. The Open-policy outside-polygon crossing is accepted although the README describes on-chain geofencing. The unused route_root and delivery-record policy behavior are recorded as contract questions, not confirmed vulnerabilities.
- [ResQ issue #105](https://github.com/resq-software/programs/issues/105) received one evidence update. No maintainer reply or independent reproduction yet.

## Next action

1. Finish exact-head Phase5DX/ResQ CI for PR #234. Do not merge if any required test fails.
2. If all required checks pass, review current main/base and merge with the exact verified head SHA.
3. Record the final result in the scorecard. Keep 78/100 unless genuinely new independent evidence supports a category increase.
4. Keep the primary effort on licensed same-intent provider responses with human references, independent source-disjoint holdouts, and verified active Telegraph snapshot use. Do not treat VulnSage model outputs or ResQ owner-run CI as those things.

## Non-claims and controls

No independent AppSec gold, human reproduction, maintainer acceptance, active Telegraph row usage, provider ranking gain, official submission, deployment, paid call, wallet/signature action or public demo is claimed. No external source repository was modified. No demo before 90/100. Deadline: 1 December 2026, 23:59 UTC.
## Additional public consumer fixture lead

[Jr-kenny/telegraph-preflight](https://github.com/Jr-kenny/telegraph-preflight) is a public MIT-licensed Mission 14 app with two published SECURITY_REVIEW_GENERAL result records: [USDC run](https://github.com/Jr-kenny/telegraph-preflight/blob/main/results/preflight-0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48.json), blob bf3142b18cac24b3162d93e9aa6c724384c134df; and [HNP run](https://github.com/Jr-kenny/telegraph-preflight/blob/main/results/preflight-0x52a7ed336eec9580bb9cc87e5bb8d5a35b844029.json), blob d13efa3356a4af154cc583cfc5518ca8a5263d82. The targets and signal hashes differ, but the response payloads are identical (Secure, null vulnerability_count, null issues, one line scanned). The app downgraded both to REVIEW. This is a real source-sensitivity negative control, not a human reference or same-input pair. The published signal_verified flags have not been independently re-fetched in this run. The GitHub connector is read-only for that repo and the Telegraph mission thread; no permission request or alternate identity was used. Do not use these third-party miner payloads as training/gold data without explicit data-use permission and independent references.