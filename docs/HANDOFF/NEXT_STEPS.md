# FALSUM continuation handoff — 30 November 2026 (live checkpoint)

Read these first:
- [Master completion plan](MASTER_COMPLETION_PLAN.md)
- [Master progress ledger](MASTER_PROGRESS.md)
- [Current scorecard update PR #220](https://github.com/Iniwura/falsum/pull/220)
- [Current main head](https://github.com/Iniwura/falsum/commit/74d4daeb4fb32541f1078970222511702d4162df)

## Verified repository state

- Main head: `74d4daeb4fb32541f1078970222511702d4162df`, merging [PR #213](https://github.com/Iniwura/falsum/pull/213).
- **Solana local build/runtime gate:** exact-head run [46418403208](https://github.com/Iniwura/falsum/actions/runs/46418403208) passed on `a1a5b2691d4757df424bdb0b877816464b63d0c1`. Phase5DX built 3/3 SBF binaries; Phase5DY passed 42 tests with all 31 expected upstream integration tests individually passing exactly once; Phase5DZ built 3/3 original-declared-ID SBF binaries and passed 42 SBF tests with all 31 expected integration tests individually passing exactly once. Disposable keypairs were validated against audited original IDs, deleted and absence rechecked. All 24 GitHub Actions check runs passed. The separate Vercel preview failed only because the free daily deployment quota was exhausted; no deployment or RPC transaction occurred.
- [PR #214](https://github.com/Iniwura/falsum/pull/214) Steady replay is also merged. Its published transaction finalized at slot 475692597 with `meta.err === null`; this remains owner-run compatibility evidence, not independent adoption or ranking impact.
- [PR #212](https://github.com/Iniwura/falsum/pull/212): reusable GitHub Actions consumer, isolated remote consumer without a local FALSUM checkout and pinned Hermes/OpenClaw component checks passed 13/13. Full agent runtime, discovery, recurrence and third-party adoption are not verified.
- [PR #217](https://github.com/Iniwura/falsum/pull/217), Phase5EA: exact-head workflow passed; artifact [15376843712](https://github.com/Iniwura/falsum/actions/runs/46418460435/artifacts/15376843712) was inspected. It contains 39 source-pointer findings across 14 files (30 integer_overflow, 8 missing_signer_check, 1 unchecked_account). Every item is still unreviewed. Queue generation is complete; independent human adjudication is not.
- [PR #219](https://github.com/Iniwura/falsum/pull/219), Phase5Feedback: exact-head run [46425669772](https://github.com/Iniwura/falsum/actions/runs/46425669772) passed. One outside developer Axios counterexample was reproduced: 1.7.2 affected, 1.7.4 unaffected. This is one regression case, not a benchmark or expert gold set.
- [PR #221](https://github.com/Iniwura/falsum/pull/221), Phase5DS: exact-head run [46435751714](https://github.com/Iniwura/falsum/actions/runs/46435751714) passed on Python 3.11/3.12/3.13, including release-lock regressions and 3,040 tokenizer vectors per runtime with zero mismatches. This is tokenizer/release compatibility, not model quality.
- [PR #222](https://github.com/Iniwura/falsum/pull/222), Phase5DI: the NVD envelope diagnostic completed four observations for one CVE. It explains differing raw bytes/timestamps and metadata drift but does not reconstruct the original body or repair the failed v1 result (0/15 exact digests, 0 VulnRank comparisons).
- Internal score remains **78/100**. Owner-set demo gate is **90/100**. Official score is unknown. Do not add points for owner-run CI, compatibility, packaging or one outside counterexample.

## Workstreams that remain in scope

1. **Independent Solana / ResQ review:** obtain a genuine independent developer reproduction of the pinned SBF build/runtime and source findings. Use the independent replay checklist and Phase5EA source-pointer queue. The queue is not a verdict; all 39 findings remain unreviewed. No reviewer contact has been made in this batch.
2. **Evaluator measurement:** acquire licensed, independently authored, source-disjoint same-intent response/reference material; obtain qualified human adjudication with dissent/abstention; compare source-bound, verdict-only, citation-only and competent context-aware baselines on identical inputs. Preserve the 1/8 model-quality result, 66.7% dataset surface-probe failure, negative #167/#160 results and all failed holdouts. Do not tune on sealed holdouts or weaken thresholds.
3. **Telegraph material and Anjoman:** the historical 20/20 SECURITY_REVIEW_GENERAL rows remain eligible only; row-level active-snapshot membership and actual ranking use are unverified. Fourteen generated candidates still require human review; generated material must not be relabelled human-authored. Upload/sign only with owner approval.
4. **Official adapter:** retain the MiniCheck-DeBERTa-v3-Large 512 / lora-v2 route. Reconcile the live node's judgment classification with the offline kit's hybrid classification. Do not export/register a package until the genuine dataset and model gates pass. Keep PRs #192/#193 draft.
5. **Agent integrations:** move from pinned component compatibility to actual Hermes skill runtime, OpenClaw discovery/runtime/recurrence and an independent external GitHub Actions consumer. First-party/owner-run CI is not independent adoption.
6. **Telegraph missions:** Mission 01 Exchange (#189), Mission 10 Model Economy (#198), Mission 14 Web3 Native & DeFi (#202), and the distinct Virtuals Discord showcase use case #08 remain separate. Each needs a legitimate application workflow, genuine Telegraph request/receipt, checked result, useful application outcome, cost/latency and failure evidence. Shared tests do not complete multiple missions.
7. **Virtuals ACP:** provider lifecycle hardening is prepare-only. ACP remains suspended pending explicit owner approval, a permitted sandbox/network and a distinct authorized buyer/collaborator. No live job, payment or settlement is claimed.
8. **Negative/blocked research:** preserve Phase5DI v1's 0/15 exact digest failure, #167/#160 negative results, #184, #192/#193 gate failures, #207 read-only EvalPool limits, and Vercel free-tier deployment quota. Do not silently remove them.

## Execution order

1. Prepare the independent Solana reviewer packet and preserve the unadjudicated 39-finding queue.
2. Continue source-disjoint evaluator/reference work without accessing sealed holdouts.
3. Establish authentic Telegraph material acceptance and row-level use evidence.
4. Resolve adapter class/source conflict and data/model gates only when authentic evidence permits.
5. Advance full agent runtime and independent consumption.
6. Reassess mission-specific paid/receipt/application outcomes only with explicit approval.
7. Run combined release checks and update the scorecard only when new evidence directly supports a rubric category.

## Authorization and deadline gates

- ACP funding, paid Telegraph inference/settlement, wallet or signer actions, public RPC transactions, testnet/mainnet deployment, external messages, registrations, package uploads, PR merges and official submissions require the relevant explicit owner approval.
- Do not pay to bypass Vercel's free daily deployment limit without approval. A preview status failure is not a source/test failure.
- Keep PR #211, #212, #217, #219, #220, #221 and #222 draft/unmerged unless explicitly approved. PR #213 is already merged; do not imply otherwise.
- Official deadline: **1 December 2026, 23:59 UTC**. If the fixed internal score remains below 90/100 at the deadline, stop hackathon-specific work and report the shortfall. Do not claim a demo, submission, independent adoption or background work that did not occur.
- Record every material batch, exact commit, run, artifact, result, limitation and approval gate in [MASTER_PROGRESS.md](MASTER_PROGRESS.md).
