# 30 November — final-day owner decision record

Status: engineering closeout in progress; fixed internal 78/100, gate 90/100, no official score or submission. Deadline 1 December 2026 23:59 UTC (previously verified rules). This record is not a demo or submission and does not authorize merges, deployment, payments, publication or owner actions.

## Exact verified engineering heads

| PR | Head | Actions | Recommendation |
|---|---|---|---|
| #209 | 35847c56d14e81309f2e799c21fb7073efcfabc4 | 9/9 | Consider approval for provenance audit only; do not redistribute raw answers. |
| #210 | c35b7211be09cec2dfcd372267a096c0643b08b7 | 10/10 | Consider approval for bounded PyPI/Go identity bug fix. |
| #211 | a936c449a75dd2176f0125b092d1bd6497ebd0cb | 7/7 | Previous checkpoint head; this documentation update requires new checks. |
| #212 | 9af3cc4497a8921dd0152e2408a89a0d7d355971 | 13/13 | Consider approval for offline integration and distribution; not external adoption. |

39/39 Actions across these four inspected heads were successful. All are draft. #210 and #211 both touch handoff files; check combined diff and required checks after any authorized merge. GitHub Actions success is distinct from Vercel/branch-protection status. PR #212 comments record free-tier deployment-limit errors; no new production deployment is verified.

Remote consumer [run 46395941417](https://github.com/Iniwura/falsum/actions/runs/46395941417) succeeded, with [aggregate artifact 15367765823](https://github.com/Iniwura/falsum/actions/runs/46395941417/artifacts/15367765823), ZIP digest reported by GitHub sha256:ad0bfacf600443e564cceac463c4d517ed396ca4b34f9674b47eb5d7c9da3e9e. Metadata inspected; artifact contents not independently downloaded in this turn. The remote action uses an immutable repository revision and a caller workspace without FALSUM checkout. It is still first-party execution, not an independent app or a live Telegraph mission.

## Strongest independently confirmed impact (historical, not a new score claim)

1. [RealVuln maintainer's production confirmation](https://github.com/kolega-ai/Real-Vuln-Benchmark/issues/68#issuecomment-7220260920) and [merged upstream PR #70](https://github.com/kolega-ai/Real-Vuln-Benchmark/pull/70): after FALSUM identified and measured order dependence, upstream changed the public matcher to deterministic maximum matching, retained legacy replay and deployed v4.0.0. The maintainer reports 5,609 reports replayed, 90 recovered true-positive matches, none lost, identical assignments under input reversal, and unchanged overall ranks. These are upstream matching improvements, not FALSUM detection accuracy or Telegraph miner-ranking improvements. The maintainer explicitly acknowledges FALSUM's reproduction. This is the strongest existing external ecosystem evidence; it was already known to the scorecard.
2. [Swiftbot Labs record reconciliation](https://github.com/Iniwura/falsum/issues/97#issuecomment-7126424685): maintainer confirms 12 planted decisions, 22 audited-v7 decisions and 41 receipt joins, clarifies pre-request holds versus failed requests.
3. [Truvian Shield maintainer confirmation](https://github.com/Iniwura/falsum/issues/97#issuecomment-7132041935): two parsed response memos match; both have missing-code evidence. Not independent AppSec gold or raw HTTP proof.
4. [Prior public EvalPool probe #207](https://github.com/Iniwura/falsum/pull/207): 1,379 eligible rows, 11 submitters at epoch 84, global active snapshot only; no FALSUM row-use attribution.

Issue #113 comments rechecked: no independent developer reply to the pending reproducibility/permission requests. No external outreach made in this closeout.

## PR disposition — no action without owner approval

- #209, #210, #211, #212: review for inclusion; verify required checks and combined-head regressions before any merge. #211 changes after the recorded green head.
- #207: nonmergeable at inspection; preserve exact-head evidence; no need to rebase solely for more green checks. #204 and #205 are also nonmergeable and potentially superseded; confirm differences before closing.
- #184: raw NVD exact replay irrecoverable; preserve failure, do not retry against mutable data as if identical.
- #167: stronger Verified Ask baseline dominates; rights unresolved. Preserve draft and do not redistribute raw responses.
- #160: negative panel-relative result; keep distinct from human gold.
- #192/#193: official judgment/hybrid conflict and model-quality gate; no live adapter registration.
- #29: stale, nonmergeable demo branch; do not finish or publish below gate.

## Final-day critical path

No new speculative integration feature or more first-party compatibility runs solely to inflate the score. Keep the original benchmark and all failures. Prioritize (a) qualified independent adjudication of a frozen, licensed, source-disjoint same-Intent cohort, (b) independent developer replay or actual application use of the pinned interface, (c) official protocol/class clarification and evidence of active contribution use, then (d) a fresh fixed-rubric assessment. No reviewer or app use may be manufactured. The owner can coordinate genuine independent participation; the assistant cannot supply independent human evidence by self-review. The 14 generated candidate rows remain unsubmitted and are not human-adjudicated or eligible.

## Gate decision

Technical 19/20; coverage/originality 17/20; measured improvement 13/20; evidence/reproducibility 18/20; impact/adoption 11/20 = 78/100. No category is increased on the basis of first-party CI or previously scored evidence. 90/100 is not established; no completed demo, official submission, external write, wallet action or deployment is authorized. If owner decides to change the gate, that is a separate explicit decision, not a score improvement.
