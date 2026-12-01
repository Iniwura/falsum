# FALSUM continuation handoff — 30 November 2026 (latest live batch)

## Qualification-first continuation — 1 December 2026

See [Evaluator qualification and upstream handoff](EVALUATORS_QUALIFICATION_2026-12-01.md), commit b2e4329d18c458b78bfade51551747bc04569949. Official rules permit material-only contributions; 20/20 operator-reported Privy rows were network-read on 28 November (run 44311491808). Organizer acceptance and current row status still require confirmation. Latest upstream kit readback remains a2f02cd; the locally verified 18-family patch is not accepted upstream, and model/data gates remain failed. Prioritize organizer confirmation of the existing material and compatibility proposal over further constructed tests. External message drafted but not sent; owner approval and an authorized channel required. No registration, upload, repeat ACP spend or submission. Keep the 90/100 owner pre-demo gate; current score 78/100.

## CURRENT OPERATING PRIORITIES — 1 December 2026 (supersedes earlier next steps below)

1. ACP showcase #08: job 83120 completed, 0.01 USDC funded, 0.009 USDC provider balance; CLI history includes all six events. Telegraph purchase was Base Sepolia; ACP was Base Mainnet. Same owner, distinct agents, buyer/evaluator same wallet. [Live evidence checkpoint](https://github.com/Iniwura/falsum/blob/4bd0ad2e99c9e1fff258f18ecee51abdd6d20ac1/docs/PHASE5BS_ACP_LIVE_JOB_83120.md); exact checkpoint head all 11 PR workflows passed. No repeat payment, registration, tokenization, wallet changes or job. [Read-only on-chain replay script](https://github.com/Iniwura/falsum/blob/d0ddc93390ce9cd5b14840f22f3809f7f8b49560/scripts/verify-acp-83120-settlement.mjs) implemented, not yet run. It binds job-specific events and actual USDC transfer receipts; strict failure is HOLD, not proof of failure to settle. Original captures remain on the owner machine; no raw bytes have been archived in GitHub. The runner environment cannot resolve mainnet.base.org; use public RPC from the owner's existing CLI environment. No claim of independent adoption or autonomy.
2. Solana / ResQ: PR #234 merged; 34/34 named observations, 45 aggregate passed. Rechecked issue #113: existing independent Axios version-boundary counterexample is already covered in #219; no fresh independent ResQ replay found. Keep #217's 39 items unreviewed; #224's 35/4 static triage is not independent. Do not manufacture maintainer acceptance. Use the existing reviewer discussion and public evidence; independent reviewer and maintainer response remain external gates.
3. Evaluators: fixed score 78/100, owner gate 90/100. Official mission #202 and #198 distinguish an app workflow from a qualifying evaluator entry. Live paid response provides a concrete failure case, not a statistically valid benchmark or independent reference set. Negative prior benchmark retained. Need independently adjudicated, licensed same-Intent evidence or authorized evaluation-material contribution. No adapter registration or official submission absent passing gates.
4. Deadline: 1 December 2026, 23:59 UTC. Preserve original raw evidence, independent validation, honest qualification boundaries; no score increase, merge, deployment or submission claimed.

Historical notes below are retained for audit; earlier no-buyer, no-job, no-payment blockers are superseded for job 83120.

Read first:
- [Master completion plan](MASTER_COMPLETION_PLAN.md)
- [Master progress ledger](MASTER_PROGRESS.md)
- [Current pre-demo scorecard PR #220](https://github.com/Iniwura/falsum/pull/220)
- [Current main head](https://github.com/Iniwura/falsum/commit/74d4daeb4fb32541f1078970222511702d4162df)
- [Current PR #219 hardened parser head](https://github.com/Iniwura/falsum/commit/001d101ab5fcffb8afc7e425669b3940fd85aa36)

## Live verified state

- Main remains `74d4daeb4fb32541f1078970222511702d4162df`; PR #213 is merged. PR #214 is also merged.
- PR #219 remains draft/unmerged at `001d101ab5fcffb8afc7e425669b3940fd85aa36`. Its Phase5Feedback exact-head workflow [46440046199](https://github.com/Iniwura/falsum/actions/runs/46440046199) passed the parser/CLI tests and pinned Axios replay. New conservative parsing tests cover recommended-upgrade context in both clause orders and outside-range ambiguity.
- The PR #219 head triggered 28 PR workflows; all 28 completed successfully with zero failures, including the final Phase5S larger-model CPU job.
- Foundation Python 3.11/3.12/3.13, Phase5CO ingestion, and Phase5DP patch checks passed. The broader suite includes Phase5BN/BJ/BP/T/Q/BI/Z/DG/P/S/K/U/C/M/F/AG, Phase4U, Phase5BO, Windows LF and independent reviewer replay; detailed metrics and limitations are in MASTER_PROGRESS.md and the scorecard.
- **Phase5BN:** balanced 24-case version-applicability holdout; FALSUM 22/24, external resolver 24/24; two FALSUM misses are abstentions; no leakage. Not human AppSec gold.
- **Phase5BJ:** 66 public-provider references, 27 applicable, 39 unknown, zero inapplicable; zero disagreement with exact-target interval baseline. No negative cases; no specificity claim.
- **Phase5DP:** local patch resolves 18 class mismatches inside the 31-family adapter whitelist; 97 on-network families remain outside whitelist. No upstream adoption, package export or registration.
- **Phase5P/S:** small Qwen 0.5B source-review diagnostics are weak (4/12 and 8/24 respectively, with zero source-present matches); larger Qwen run pending.
- **Phase5T/Q/BI/Z:** app-level policy denies 18 of 26 mixed constructed/observed cases; a 3-capture relevance diagnostic rejects off-target HTTP-200 material; bounded historical reference measurement is 10/12 reviewed-applicable references, with two known inapplicable references suppressed. None is independent human gold or network-ranking evidence.
- **Phase5DG/CO:** CVE source coverage and MIT dataset ingestion are complete, but no paid provider benchmark or FALSUM accuracy is established; IronBee source-disjointness proof is incomplete.
- **Phase5K:** legacy 80/80 raw score is invalid due source-blind leakage. New public 30-case challenge remains open-book, synthetic baseline only.
- Internal score remains **78/100**, owner-set demo gate **90/100**, official score unknown. No score increase.
- Vercel preview limits are separate free-tier build-rate failures; no deployment or paid upgrade.

## Latest bounded comparison

Phase5DR reports 8/8 FALSUM source-bound pairwise matches versus 6/8 for the published external adapter on the same eight author-reviewed, AI-assisted pairs (+25pp). The baseline inference was not independently reproduced, private Anjoman overlap is unknown and no human AppSec gold exists. Preserve as a bounded positive comparison only; no score change.

## Remaining work, in order

1. Phase5S is complete: both published Qwen2.5-0.5B and 1.5B models abstained on all 24 counterbalanced prompts. Preserve the negative result; do not tune against the public challenge or expand model sizes without a new source-grounded hypothesis and independent labels.
2. The owner-approved follow-up to Femtech-web is already posted as [issue #113 comment #7282227530](https://github.com/Iniwura/falsum/issues/113#issuecomment-7282227530). Await a reply; do not send repeated nudges. If feedback arrives, freeze it as a regression before changing code.
3. Obtain a genuine independent Solana developer replay and qualified human adjudication of the 39 Phase5EA source-pointer findings. All remain unreviewed; no security clearance.
4. Secure licensed, source-disjoint same-intent provider-response/reference material and competent independent human labels. Keep the 1/8 adapter quality result, 66.7% dataset surface-probe failure, negative #167/#160 results and all holdout failures.
5. Establish real Telegraph material acceptance and row-level active-snapshot/ranking evidence. The 20/20 eligible row count does not prove active membership or network use.
6. Resolve adapter class/source conflict with the local Phase5DP patch, but do not export/register a package until genuine dataset and model gates pass.
7. Verify full Hermes/OpenClaw runtime and independent external consumer adoption; owner-run component checks and remote CI are not independent adoption.
8. Keep missions distinct: Exchange #189, Model Economy #198, Web3 Native & DeFi #202 and Virtuals ACP showcase #08. Each requires its own authentic request/receipt, application outcome, cost/latency and failure evidence.
9. ACP remains suspended; provider lifecycle work is prepare-only. No live job, funding, payment or settlement.

## Authorization and deadline gates

- ACP funding, paid Telegraph inference/settlement, wallet/signer actions, public RPC transactions, deployments, external messages, registrations, package uploads, PR merges and official submissions require the relevant explicit owner approval.
- Do not pay to bypass Vercel's free daily build cap without approval.
- Keep PR #211, #212, #217, #219, #220, #221 and #222 draft/unmerged unless explicitly approved. PR #213 and #214 are already merged.
- Official deadline: **1 December 2026, 23:59 UTC**. If the fixed score remains below 90/100 at the deadline, stop hackathon-specific work and report the shortfall. Do not claim a demo, submission, independent adoption or background work that did not occur.
- Record every material batch, exact commit, run, artifact, result, limitation and approval gate in MASTER_PROGRESS.md.


## External reviewer follow-up

Owner-approved request sent to Femtech-web in [issue #113 comment #7282227530](https://github.com/Iniwura/falsum/issues/113#issuecomment-7282227530), linking the hardened parser/tests and 28/28 CI. Await a response; no repeated nudge or adoption claim. If feedback arrives, reproduce it as a frozen regression before changing code.


## Latest exact-head audit — 30 November 2026

- PR #211 7/7, #212 13/13, #217 9/9, #219 28/28, #220 7/7 and #221 9/9 PR-triggered workflows passed on their latest inspected heads.
- PR #222's CVE-identity guard/test/docs update is at head `7483f5abf1b88eb6683218a4f16e7fe9c832c4a0`; its Python 3.11/3.12/3.13 tests passed 3/3. Latest broader check snapshot: 21 checks (13 success, two in progress, four queued, two skipped, zero failures). Vercel separately rate-limited the preview; do not pay to bypass without approval.
- Phase5EA's 39 ResQ findings remain unreviewed; no independent human adjudication.
- Phase5DS tokenizer/release checks remain zero-mismatch across three Python versions; this is compatibility evidence, not model quality.
- Phase5DI's original 15-case replay remains failed closed. The latest code correction ensures the returned NVD CVE ID must match the frozen query ID; wait for exact-head CI.
- Femtech-web has not replied to the owner-approved issue #113 follow-up yet.
- Score remains 78/100; official score unknown.


## 1 December 2026 — current continuation point

Live main was rechecked at `2fd8c366f1aa418b3382a4e6b3ccb335a3fb5217`. The authoritative master ledger now includes the current Mission 08 and Solana state: [MASTER_PROGRESS.md](MASTER_PROGRESS.md).

### Immediate order

1. **Discord showcase use case #08 — Virtuals ACP:** continue read-only readiness checks and prepare the exact sandbox buyer/provider packet. The existing prepare-only provider handler is at PR #215, head `b1173870fdc181bd9fe0669c430ad1841a62d17f`; its 11 listed GitHub Actions workflows passed. Verify the current platform-designated Sandbox and distinct buyer before any job creation. Do not treat the CLI testnet switch as Sandbox. The owner has authorized continuation of non-mutating work, not buyer creation, signer changes, wallet approvals, funding, Telegraph payment, submission, completion or escrow release. Obtain explicit approval for each required mutation and exact capped amount before proceeding.
2. **Solana / Anchor:** local implementation and SBF/ProgramTest evidence are substantially complete. PR #234 is merged. Do not repeat owner-run CI for points. Prepare the independent reviewer packet from `docs/PHASE5DZ_INDEPENDENT_REPLAY_CHECKLIST.md`, seek one genuine independent Solana replay through the existing discussion only, and preserve the three ResQ behavior probes as one geofence mismatch plus two contract/design questions. No exploit severity or maintainer acceptance is established.
3. **Evaluator delivery:** preserve the Phase5CQ negative result (46/46 accepted by both FALSUM and the exact source-line baseline; 23 panel-relative false accepts; no incremental improvement). Keep score at 78/100; the 90/100 owner demo gate remains. Secure genuinely independent same-Intent evidence only if licensed and human-adjudicated.
4. **Final-day gate:** deadline is 1 December 2026, 23:59 UTC. If the fixed score is still below 90/100, do not demo or submit under the owner-set gate. Report the shortfall honestly. Do not continue hackathon-specific work beyond the deadline without new permission.

### Current external blockers

- No distinct authorized ACP buyer or platform Sandbox identity/access is available in the current session.
- No live ACP job, Telegraph purchase, settlement receipt or independent Virtuals collaboration is verified.
- No independent Solana developer reproduction or ResQ maintainer confirmation is recorded; issue #113 has no external reproduction response and ResQ issue #105 currently contains only the owner's evidence comment.
- No licensed, source-disjoint same-Intent cohort with independent human reference answers is available.

Keep all previous negative evidence and stop conditions. No secret, private key, wallet credential, signature, payment or transaction may be added to the repository.


## 1 December 2026 — continuation after ACP and ResQ hardening

### 1. ACP / Virtuals showcase #08
- PR #215 code/test head `d1340474c750e2c14c0f36dc45ed86bb30a7df63`; docs head `879d585df63ad7c9d95fb2c397cb1884ac07cb10`. Dedicated Phase5BR/BE/BD workflows passed on the code/test head (33 lifecycle/adjacent tests in Phase5BR). Latest docs-head Foundation, Phase5DG and Playwright checks were still running at the last recorded snapshot; check exact PR head before declaring the full PR green.
- The handler is prepare-only. It now cross-binds envelope and nested job/chain IDs, rejects legacy envelopes, binds session status to the pinned ACP v2 event-derived status, requires a distinct buyer, requires `setBudget` authorization, and caps budget/funding at 0.01 USDC.
- Next safe step: continue read-only platform Sandbox route verification and prepare the operator packet. Do not create a buyer agent, change signers, approve wallet prompts, pay Telegraph, fund or submit a job, or release escrow without explicit approval for each exact mutation and amount. `IS_TESTNET=true` is not accepted as proof of official Sandbox designation.

### 2. Solana / ResQ
- PR #234 merged; 34 expected tests and 45 aggregate ProgramTest tests passed on pinned source. PR #228 contains the behavior review memo and remediation options. The latest remediation-doc commit must pass its exact-head checks.
- Keep three behavioral results separated: geofence README/implementation mismatch; route-root contract question; delivery policy/CPI contract ambiguity. No severity or exploitability is assigned.
- Next safe step: preserve the blind independent reviewer packet and wait for an actual independent Solana developer reproduction and ResQ maintainer clarification. Do not reclassify the owner-run probes as independent review.

### 3. Evaluator and final gate
- Phase5CQ remains negative; no accuracy improvement and no score increase. Internal score 78/100; owner demo gate 90/100; official score unknown.
- Continue only licensed, source-disjoint, same-Intent evidence with independent human reference answers. Do not tune against the frozen cohort or inflate the score.
- Do not demo or submit below the 90/100 owner gate. No external submission or deployment is recorded.

### Explicit external blockers
- No authenticated platform-designated ACP Sandbox/buyer session is connected.
- No independent Solana reviewer or ResQ maintainer response is recorded.
- No independent human gold corpus is available for a valid same-Intent benchmark improvement.
- No live ACP job, Telegraph purchase, escrow settlement, or independent Virtuals collaboration is verified.


### Exact-head check update — 1 December 2026

- ACP PR #215 exact latest head `879d585df63ad7c9d95fb2c397cb1884ac07cb10`: all 11 distinct PR workflows now passed, including Phase5BR 33-test lifecycle suite, Phase5BE, Phase5BD, Foundation, Windows LF, Phase5DG, Playwright/accessibility, Phase5AG, public replay, counterfactual and Telegraph diagnostic. PR remains draft; no live ACP mutation is claimed.
- ResQ PR #228 latest docs head `6c35e9528b0c192853caf4bc4c8a8a456aac40de`: Foundation, Playwright/accessibility, PR counterfactual and Telegraph diagnostic passed; Phase5DG source audit was still running at the latest status check. Wait for that exact-head audit before calling all PR checks green.
- The ResQ behavior memo and remediation matrix are saved in PR #228. No source patch was applied upstream. Independent reviewer and maintainer clarification remain blockers.


### ResQ documentation gate completion — 1 December 2026

- PR #228 latest head `6c35e9528b0c192853caf4bc4c8a8a456aac40de` now has all five distinct workflows green, including the Phase5DG source audit [46553584157]. The memo/remediation document is verified at the GitHub CI level.
- The remaining ResQ work is external: independent Solana developer reproduction and maintainer clarification of route-root and delivery-policy semantics. Do not treat local ProgramTest or owner-side static triage as independent review.


## Owner confirmation — buyer registration

The owner confirmed on 1 December 2026 that no separate buyer agent was registered. Reuse the already registered FALSUM provider; do not register it again. The remaining external setup is a distinct buyer/requestor agent and its restricted smart wallet. The assistant cannot complete this through the currently available GitHub-only connector; no browser-control or Virtuals account-write integration is available in this session. Continue code/tests and read-only preparation, then have the owner complete or explicitly authorize the buyer setup. No signer changes, funding, Telegraph payment, ACP job, submission, completion, or settlement are authorized by the general instruction to continue.

PR #215 second-pass hardening is on code commit `4b51b3a837009bfe12aa56aa10889ab5cd48e94a` and test commit `36b0b248f2b3f3e86855b4632d0d8e4e0802f15c`; wait for exact-head checks before marking those regressions verified. The previous head `879d585df63ad7c9d95fb2c397cb1884ac07cb10` passed 11 workflows.


### Latest ACP lifecycle safety changes — 1 December 2026

PR #215 now also requires explicit matching outer-session, nested-entry and system-event job/chain identifiers; rejects zero addresses and an evaluator equal to the provider; prevents submission unless local funded-job preparation succeeded; and permits the designated evaluator to issue a rejection. The 0.01 USDC constant is a proposed local safety cap, not permission to spend. Exact-head checks are still required before calling these latest changes verified.

Because the owner confirmed no separate buyer exists, the next external step is buyer/requestor registration in the platform-designated ACP Sandbox. The existing FALSUM provider must be reused. The current session has GitHub read/write only, no Virtuals account-write or browser-control integration; do not claim to create the buyer here. No signer setup, wallet approval, funding, Telegraph purchase or ACP transaction has authorization.


### Virtuals ACP current-v2 environment correction

Use the current official EconomyOS v2 workflow as the source of truth: ACP is now a production, event-driven protocol; the older Python SDK README's Sandbox flow is legacy/environment-specific and must not be assumed to match the current CLI. See [Phase5BI](https://github.com/Iniwura/falsum/blob/phase5be-acp-lifecycle-hardening/docs/PHASE5BI_ACP_V2_ENVIRONMENT_RECONCILIATION.md). The owner confirmed no separate buyer/client agent exists. Keep FALSUM's already-registered provider unchanged; a distinct buyer/client is needed for the planned self-evaluation. Before any setup or job, confirm both parties use the same verified chain (FALSUM's previously read-back provider chain includes Base mainnet 8453).

The current v2 setup includes agent creation and browser-approved P256 signer setup. The session has no Virtuals account-write connector, ACP CLI execution environment, or connected browser-control context. The assistant cannot perform these actions here. Owner approval is still required for agent creation, signer policy, USDC funding, paid Telegraph requests and live job settlement. Do not infer gas sponsorship from the older sandbox instructions.


### Avoid unnecessary buyer-agent costs

Do not use the hosted Agent Console path for the minimal ACP buyer without separate approval: current official docs say it automatically tokenizes the agent (3 USDC one-time) and charges 20 USDC/month after a 7-day trial. If creating the buyer, prefer the current CLI identity path where agent creation provisions wallet/email and tokenization is optional. Signer setup is a separate browser-approved action and still requires exact owner approval. Do not create or fund anything from this session.


### ACP code/test gate now passed

PR #215 code/test head `df598cbb44aac3770fc5a3bc5591782cca2f7b43` passed all 11 unique PR-triggered workflows. Phase5BR ran 35 tests across four suites; Phase5BE v2 event + Telegraph binding, Phase5BD preparation, Foundation across Python 3.11–3.13, Windows LF replay, Phase5AG, Phase5DG, public replay, Playwright/accessibility, counterfactual and Telegraph diagnostics passed. The PR remains draft/unmerged. Later commits only update documentation and do not change that code/test tree.

The remaining ACP blocker is external buyer identity and signer setup, not the local lifecycle tests. Do not call Mission 08 live-complete until an actual same-chain job has been created, funded, submitted, evaluated and settled with receipts. No second buyer exists; no account or financial mutation has been performed.


### Solana / ResQ current exact-head results

PR #217's 39-finding source-pointer queue passed all 9 listed workflows; the queue still marks all 39 `UNREVIEWED`. PR #224's owner-side triage passed all 8 listed workflows and records 35 contradicted / 4 insufficient-evidence; it is not independent review. PR #228's ResQ build/source replay passed all 5 listed workflows. PR #234 remains merged with 34/34 expected ProgramTest observations and 45 aggregate tests passing. Do not treat any of these owner-run checks as independent developer reproduction or maintainer acceptance. PRs #217, #224 and #228 remain drafts.

Remaining Solana acceptance: independent reviewer adjudication of the 39 scanner findings, one outside developer reproduction of the three behavior probes, and maintainer clarification of route-root and delivery-policy semantics. Keep the 78/100 internal score unchanged.


## December 1 official evaluator-material gate

1. The current Anjoman guide requires an open `work:evaluator` issue or an evidenced gap filed through the board's issue forms. A read-only query found no open issue with that label. Do not upload material or treat Mission #202 / App issue #187 as evaluator authorization. Keep protected prompts, answers and private diagnostics out of public GitHub.
2. Keep the 80 PR Guard pairs excluded until explicit permission or a suitable license exists. Sireadell's 150 accepted rows target `CODE_PATCH_VERIFY_GENERAL`, not `SECURITY_REVIEW_GENERAL`; no reuse permission is recorded.
3. Do not invent a same-Intent benchmark. Continue only if a licensed, source-disjoint `SECURITY_REVIEW_GENERAL` cohort with independent human references becomes available. The Phase5CQ result remains negative; no measured-improvement points.
4. Solana/ResQ: preserve the existing three behavior probes and 39-item queue. Wait for independent developer reproduction and maintainer clarification. Do not alter polygon semantics or publish a security-severity claim without confirmation.
5. ACP PR #215's latest documentation head `1b54a437eaca25a81582f8673d049cc904b25374` has 11/11 workflows green, but remains draft. It is prepare-only; no buyer or signer exists. No Console tokenization/hosting, wallet, funding, Telegraph payment or live job is authorized.
6. Fixed internal score remains **78/100**. The official Evaluators rubric and common Section 5 eligibility bar remain separate; official organizer score is unknown. At **1 December 2026, 23:59 UTC**, stop hackathon-specific work if still below the user's 90/100 gate unless new permission is given.


## FALSUM Buyer setup now completed — 1 December 2026

The owner created the separate buyer/client agent `FALSUM Buyer` (agent ID `01a22f5e-2b30-7bcc-b355-ca48018a5625`, email `falsum_buyer@agents.world`) and the console confirmed that an EC P-256 public key was added successfully. One signer is visible and its EVM policy reads `VIRTUALS-ONLY`. The Solana policy is unconfigured; leave it alone for the Base/EVM scope. Tokenization, hosted Console, Agent Card and funding were not enabled; balance is `$0.00`.

Next: obtain the full public EVM wallet address from the console (current screenshot only shows `0x811b...b9da`), compare it with the existing FALSUM provider's verified Base mainnet chain ID `8453`, and confirm privately that the owner saved the one-time private key securely. Never request or transmit the private key. Then perform read-only provider/buyer capability and chain checks. No deposit, paid Telegraph call, ACP job, submission, completion or settlement has occurred; stop for explicit approval before any financial/on-chain mutation.


### Full buyer EVM address received — 1 December 2026

FALSUM Buyer public EVM address: `0x811b2fc84d52683716973790f8470aadba44b9da` (matches the dashboard's `0x811b...b9da`). This is a valid EVM address format, not proof of a selected chain. Verify the buyer's chain and refresh the provider's Base mainnet (`8453`) registration before any funding or ACP mutation. No explorer balance/activity or transaction was verified. Owner still needs to confirm private-key storage without disclosing the key.


### FALSUM Buyer setup and key backup — confirmed 1 December 2026

Buyer agent `FALSUM Buyer` (ID `01a22f5e-2b30-7bcc-b355-ca48018a5625`), email `falsum_buyer@agents.world`, EVM address `0x811b2fc84d52683716973790f8470aadba44b9da`, and one registered P-256 signer are confirmed by owner screenshots. Owner confirmed the private key was saved securely; never request or store it. EVM signer policy displays Virtuals Only (`ACP_ONLY`); leave Solana policy untouched.

Next safe step is read-only network preflight. Current ACP v2 is multi-chain and the chain is selected per job; use Base mainnet `8453` for this test, not Base Sepolia `84532`. Refresh the existing provider's identity/offering/chain and inspect buyer identity/address/balance and signer policy through an authorized Virtuals CLI/session. The provider's Base registration was last read on 26 November, not freshly verified today. Do not fund, create a job, pay Telegraph or settle until fresh same-chain checks pass and the owner explicitly approves the exact transaction parameters.


## CLI identity inventory verified — 1 December 2026

Owner ran `acp agent list --json` under CLI 1.0.40. Exactly two agents are returned: FALSUM Buyer (ID `01a22f5e-2b30-7bcc-b355-ca48018a5625`, EVM `0x811b2fc84d52683716973790f8470aadba44b9da`, role HYBRID, no offerings) and existing FALSUM provider (ID `01a21868-850b-7c91-80de-65e2add32087`, EVM `0x012501f623e8a45c0de5716d1228d2b61f1b3a0c`, role HYBRID, offering `verifySecurityReport` at 0.01 USDC, 30-minute SLA). Provider's active chain records include Base mainnet 8453.

Important interpretation: buyer's `chains: []` does not alone prove ACP jobs cannot run on Base. The current CLI docs describe per-agent chain entries as token/ERC-8004 status and specify the client selects the job network with `--chain-id`. First run `acp chain list --json`; then select buyer locally using `acp agent use --agent-id 01a22f5e-2b30-7bcc-b355-ca48018a5625` and inspect `whoami`, `wallet address`, `wallet balance --chain-id 8453`, and `signer-policy`. All are read-only except the local active-agent context selection. No top-up, job creation, funding, submission or settlement is approved yet.


### Mainnet and Base support verified through CLI — 1 December 2026

Owner ran `acp chain list --json` on ACP CLI v1.0.40. Output: `environment: mainnet`; Base `8453`, Robinhood Chain `4663`, Arc `5042`, Solana `501` supported. Mainnet environment and Base support are confirmed. Next: set local active agent to FALSUM Buyer, inspect buyer identity and signer policy, and read Base 8453 wallet balance. No top-up, ACP job, funding, submission or settlement has been run.


## Testnet is active — verify agent inventory before proceeding

CLI v1.0.40 now reports `environment: testnet` with Base Sepolia `84532` supported after the owner set `$env:IS_TESTNET = "true"`. Next run `acp agent list --json` in the same PowerShell session. This must establish whether the existing FALSUM Buyer and FALSUM provider are available in the testnet environment. Mainnet agent records may be isolated; do not create duplicate agents, add signers, top up or create a job if either identity is missing. If identities are absent, inspect the official testnet onboarding requirements and cost first.


### Settlement replay stop decision — 1 December 2026
Owner execution confirmed Base block boundaries 64615122–64621122, but public RPC returned HTTP 429 on both bounded attempts, including optimized commit 18edd5fd961505e9b07215c2d3c2af3dee6adc14 with 2/4/8-second cooldowns. Stop repeated scans for this session. ACP CLI completed history and provider USDC balance remain valid owner-reported evidence; exact settlement transaction and fee allocation are not independently corroborated. No new payment or job. Prioritize remaining Solana independent reproduction and Evaluators evidence gates. Original capture remains local.
