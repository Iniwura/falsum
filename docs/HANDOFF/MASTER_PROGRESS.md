# FALSUM master progress ledger

Plan: [MASTER_COMPLETION_PLAN.md](MASTER_COMPLETION_PLAN.md). Append material execution results in chronological order; preserve earlier negative and blocked results. Status vocabulary: VERIFIED (bounded evidence), IMPLEMENTED (execution not verified), IN PROGRESS, BLOCKED, NOT STARTED, NEGATIVE, INCONCLUSIVE. Never use a green workflow alone as proof of the scientific or commercial outcome. No artificial percent complete.

## Baseline — 2026-11-30

| Workstream | State | Evidence and next action |
|---|---|---|
| ACP #08 | BLOCKED | 5BE/5BF prepare-only lifecycle; authenticated provider/visible offering historical; no live job; owner resumption and sandbox/buyer required. |
| Solana | IN PROGRESS | 5AV fixed tests passed/affected expected failure; 5DD 12/14 matching entries; 5DN zero SBF binaries, delivery ID diagnostic; next diagnose original CLI identity check and rerun bounded local build. |
| Model Economy | IN PROGRESS | #212 remote CI 13/13, first-party only; external application and cost evidence missing. |
| Web3 Native & DeFi | IN PROGRESS | Solana static and library regression proof; actual authorized end-to-end workflow missing. |
| Continuous intelligence | IN PROGRESS | Hermes/OpenClaw component checks; actual runtime/discovery/recurrence missing. |
| Exchange | NOT STARTED | Bounty #96 identifies relevance; specific legitimate workflow not established. |
| Evaluator quality | NEGATIVE / IN PROGRESS | #167 stronger baseline dominates; #160 negative transfer; frozen data retained; new independent cohort and competent comparison required. |
| Official adapter | BLOCKED | #192 1/8 model gate; #193 66.7% surface probe exceeds 65%; judgment/hybrid conflict. |
| Anjoman | IN PROGRESS | Historic 20 eligible rows; 14 generated candidates not uploaded; independent worksheet ready at a07d7db21ac91e1e3903e71e7d8a6f4992926209. |
| Independent adoption | IN PROGRESS | RealVuln accepted upstream scoring fix; Swiftbot/Truvian specific confirmations; independent application run and AppSec adjudication missing. |
| Release | BLOCKED | Pending draft reviews, merge permissions, Vercel quota, 90-point gate; no submission. |

Verified exact-head Actions: #209 9/9, #210 10/10, #211 prior head 7/7, #212 13/13 (39 total across those heads). See [decision record](2026-11-30-FINAL-DAY-DECISION.md). Main at last inspection 37affe9362a5030a8a38c61d89d606ec6ffc0d5a. Internal score 78/100, no new points. Official score unknown.

### 2026-11-30 — durable planning checkpoint
- Owner requested complete scope retention and Git-based progress tracking.
- Master plan saved in commit 2bf5bf5bb17041573a8883c8027bcf4f188ee6ac on existing draft PR #211, not main.
- Next executable work: Solana local identity/build diagnostics. ACP remains pending explicit resumption, separate buyer/sandbox and individual approval; no payment or signer changes.

### 2026-11-30 — Solana Phase5DX implementation
- [Draft PR #213](https://github.com/Iniwura/falsum/pull/213), exact head 3a798d8ca75ee5d50a14dd570a11ebe699032005; frozen protocol commit 31c537b7ded2f6383e7f4b422ce9e68991d68f2e. Five commits: protocol, runner, tests, workflow, report.
- Source-backed diagnosis: Anchor RC4 pinned cli/src/config.rs lazily generates a missing program keypair; cli/src/lib.rs checks the public key against declare_id!, explaining the type of previous error even after configuration correction. Prior exact key not retained; no claim of reconstructing it.
- New distinct local-only variant creates three disposable identities, changes only local clone declarations/config, retains normal key checking, requires three expected ELF files and no build-time tracked drift. No original identity certification. Previous negative Phase5DN unchanged.
- State: IMPLEMENTED; exact-head execution and build result pending. Next inspect dedicated CI, preserve compiler errors if any, then evaluate local runtime testing. PR mergeability not yet established; no merges or deployments. ACP still tracked and blocked by owner authorization/environment/buyer. Score 78/100 unchanged.

### 2026-11-30 — Phase5DX exact-head build evidence verified
- GitHub Actions run [46399841984](https://github.com/Iniwura/falsum/actions/runs/46399841984), job 141783133163, completed success at Phase5DX head 3a798d8ca75ee5d50a14dd570a11ebe699032005. Every workflow step succeeded, including focused unit tests, pinned toolchain install, source identity checks and local build runner.
- Aggregate artifact 15369224354, digest sha256:bcf8f80284e5c1b2fb2b9cb1ac8329a9828e0866b9bc0e8877c2dc168bf219ce. Classification LOCAL_IDENTITY_BUILD_SUCCEEDED; exit 0; 3/3 verified ELF binaries: airspace 212760 bytes SHA-256 725c722d3f2d2deb35532e992cd28a3ba1092d3e72782833f5e22646d62e6dfa; delivery 148064 bytes SHA-256 29edff46b9422daccd598d5ff1232e95131bd4d755e219d7fdc118770d89d3a2; gating 195976 bytes SHA-256 d01bf56819244186c63bfbaba017db9a9209cd21cc1e7ff9cdb1fe64e8ee5a22.
- Exact toolchain: rustc/cargo 1.100.1; Anchor CLI 1.0.0-rc.4 at pinned source commit 750b9338820ee5708e21034df3c2ff0864a4936c; Solana CLI 3.1.10; SBF platform-tools 1.52. All 3 ephemeral identity checks passed; normal Anchor key check enabled; source and lock unchanged; no deployment/transactions. This is a modified local identity build only, not proof of original production IDs or runtime correctness.
- Added Phase5DY original-source ProgramTest harness for 31 source-pinned integration tests, no source ID/keypair changes, no network deployment. Tests, workflow and docs committed to PR #213. Hardened Phase5DX to parse the ephemeral 64-byte JSON keypair before querying public key.
- Latest PR #213 head ffb119af1a82e031022ccbdfa259ff7903d12eed. Exact-head Phase5DX workflow run 46402046100 queued at last inspection; Phase5DY result pending. Earlier reruns were cancelled by newer pushes and are not counted as failures or passes.
- Next: verify latest focused tests and Phase5DX repeat, then inspect Phase5DY artifact for all 31 tests. Preserve any failure. After ProgramTest, review actual ResQ logic and security invariants against tests; no deployment or score increase without separate evidence. Score remains 78/100.

### 2026-11-30 — Phase5BR ACP event-state hardening
- Draft [PR #215](https://github.com/Iniwura/falsum/pull/215), latest head b1173870fdc181bd9fe0669c430ad1841a62d17f. Official ACP v2 pinned event types were checked against upstream source commit 392dcc6eb17a6884c214c21aff31afa1b99f45ae.
- Fixed documented lifecycle gap: requirement before job.created could previously produce READY_FOR_BUDGET. Handler now binds job-created buyer/provider/evaluator, requires provider role on all events, enforces buyer consistency, positive finite budget and exact budget-to-funded amount equality (without assuming token decimals), funded-before-submitted, evaluator-bound completion, participant-bound rejection and terminal finality. Prepare-only; mutation_executed remains false.
- Exact-head Phase5BR workflow run 46403258746 passed: 4 security-acceptance tests + 3 provider-preparation tests + 8 ACP lifecycle tests + 13 Telegraph binding integration tests = 28 tests. Existing Phase5BE event workflow 46403258814 and Phase5BD provider preparation workflow 46403258894 also passed.
- First Phase5BR attempt (run 46402954132) failed on a malformed test fixture string; corrected in commit 631304bfc7ee05d310721ab17be1bf71d40af08d, and latest exact-head run passed. This failed attempt is retained in CI history.
- No live ACP job, platform sandbox, buyer agent, payment, wallet, signer, chain transaction, submission or settlement. Discord showcase use case #08 remains incomplete pending a distinct authenticated buyer and platform-designated sandbox approval. No score increase.
- At last inspection, remaining PR #215 workflows Phase5DG, Foundation and Windows LF were still in progress; do not call PR fully green until they conclude. Vercel deployment status may separately fail due existing build-rate quota and is not a test failure.
