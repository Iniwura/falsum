# FALSUM pre-demo scorecard — updated 30 November 2026

**Status: 78/100 internal; not demo-ready.** The user's strict pre-demo gate remains **at least 90/100**. No demo, official submission or external publication is authorized below that gate.

## Fixed internal rubric

| Criterion | Score | Maximum |
|---|---:|---:|
| Technical quality | 19 | 20 |
| Evaluation coverage / originality | 17 | 20 |
| Measured improvement | 13 | 20 |
| Evidence / reproducibility | 18 | 20 |
| Ecosystem impact / adoption | 11 | 20 |
| **Total** | **78** | **100** |

This sprint follows the exact user-provided 78-point reference split above. A prior 28 November working note temporarily reallocated one point between measured improvement and evidence/reproducibility (12/19); this 29 November scorecard preserves the user's explicit 13/18 reference split. Category maxima and weights remain 20 each. Phase 5CY earns no score increase. The total remains 78.

## Official Evaluators scoring — separate

The official rules page confirms a 70/100 overall competition floor and a 20-point organic growth / developer activation category. The Evaluators-specific criteria were extracted from the official client bundle on 27 November; provenance and bundle SHA-256 are recorded in [H2_EVALUATORS_RUBRIC_2026-11-27.md](H2_EVALUATORS_RUBRIC_2026-11-27.md).

| Official Evaluators criterion | Maximum |
|---|---:|
| Measurement validity, quality discrimination and baseline evidence | 40 |
| Integrity and robustness | 15 |
| Reproducibility and protocol compatibility | 10 |
| Useful evaluation coverage and demonstrated improvement | 10 |
| Documentation and integration clarity | 5 |
| Organic growth, education and developer activation | 20 |
| **Total** | **100** |

Official technical minimum: **28/40** on measurement validity. Official organizer score: **not assigned / unknown**. The user's internal 90/100 gate is independent and stricter than the official 70/100 floor.

Official sources: [Season II rules](https://hackathon.telegraphprotocol.com/rules), [official Intent catalogue](https://github.com/telegraphprotocol/bounties/blob/main/docs/INTENTS.md), [evaluation-material contribution requirements](https://anjoman.ai/docs/scoring/contribute-evaluation-data).

**Live rules-page recheck — 30 November 2026.** The [official rules page](https://hackathon.telegraphprotocol.com/rules) confirms the 1 December 2026, 23:59 UTC deadline, the Evaluators contribution definition (adapter, evaluation material, or both), and the common Section 5 requirements: a working contribution, real Telegraph integration, repeatable results, safe handling, accurate claims, and the bounties-repository star. The fresh public text also exposes the 20-point growth split (5 each for content/education, ease of adoption, organic distribution, and community growth/activation), prohibits spam/fake accounts/false adoption/manufactured requests, and says Evaluator delivery ties favor proven measurement improvement or valuable new coverage before validity. The rendered view still defaults to Apps & Agents and does not independently expose the Evaluators-specific category weights. The 40/15/10/10/5/20 table above therefore remains grounded in the 27 November official client-bundle extraction and its pinned provenance note; that bundle was not independently re-fetched on 29 November. No organizer score is available.

## Evidence since the previous handoff

### ResQ full lockfile replay — negative benchmark result

- [Phase 5CX report](PHASE5CX_RESQ_FULL_LOCKFILE_SCAN.md)
- [Exact source replay](https://github.com/Iniwura/falsum/actions/runs/46218012979)
- Pinned ResQ lockfile / RustSec roster: 168 pairs, including 160 pairs outside the six Phase5BY calibration advisory IDs.
- FALSUM decided 152/160; semver 7.8.6 decided 155/160. Eight versus five abstentions. The eight positive cargo-audit references were all calibration cases; the 160 novel pairs contained no positive cargo-audit reference.
- This does not establish new-positive sensitivity or a false-rejection rate. SemVer had better coverage. No measured-improvement point is awarded.

### Phase 5CY SolSec integration — real Solana tool, negative fixture separation

- [PR #170](https://github.com/Iniwura/falsum/pull/170)
- [Pinned integration report](PHASE5CY_SOLSEC_TELEGRAPH_ADAPTER.md)
- [Exact successful v2 workflow](https://github.com/Iniwura/falsum/actions/runs/46224064347)
- [Aggregate-only artifact](https://github.com/Iniwura/falsum/actions/runs/46224064347/artifacts/15295191933)
- External MIT-licensed SolSec source pinned at commit 98df9dda6f5c1572c0cb785b3e2048b6a1be52da, version 0.2.1.
- Both actual published reentrancy fixtures emitted 9 findings: 4 high reentrancy and 5 medium unchecked_account. The README-labeled secure fixture expected zero and did not match. Both fixtures had the same rule-count and severity-count profiles.
- Protocol v1 mapped unadjudicated high findings to Insecure, which emitted Insecure for both fixtures. Protocol v2 now maps all unadjudicated scanner output, including empty output, to Needs changes. It never emits Secure or Insecure without independent adjudication.
- Both off-chain and bounded on-chain Telegraph response validations completed. This is owner-run interface compatibility, not independent AppSec gold, detection accuracy, external adoption or ranking impact.
- The SolSec collaborator-permission lookup returned HTTP 403. No upstream write or issue was attempted.

### Real external developer evidence already recorded

- [Truvian discussion #97](https://github.com/Iniwura/falsum/issues/97): Truvian maintainer checked two stored memo fixtures field-for-field; Swiftbot Labs also reconciled original ledger counts. These are qualified confirmations of specific records, not general adoption.
- [RealVuln issue #68](https://github.com/kolega-ai/Real-Vuln-Benchmark/issues/68) and [upstream PR #70](https://github.com/kolega-ai/Real-Vuln-Benchmark/pull/70): maintainer merged and deployed the deterministic maximum-matching correction in v4.0.0 after the FALSUM reproduction. This is genuine external benchmark impact, not a Telegraph ranking improvement.
- [FALSUM Solana reproduction request #113](https://github.com/Iniwura/falsum/issues/113): still awaiting an independent Solana developer replay. The owner-run SolSec workflow is not independent evidence.

### Telegraph material status

[Phase 5CF readback](PHASE5CF_ANJOMAN_CURRENT_READBACK_2026-11-28.md) records 20/20 currently eligible rows for the operator-reported address and an active aggregate pool of 1,379 rows / 11 submitters at epoch 72. The public endpoints do not expose per-row active-snapshot membership or ranking use. No maintainer acceptance or canonical live SECURITY_REVIEW adapter registration is verified. Eligibility is not network impact.



### Phase 5CZ — SolSec source-anchor integrity (29 November 2026)

[Phase 5CZ protocol](../data/phase5cz-solsec-source-anchor-protocol.json) was frozen before implementation. [PR #170](https://github.com/Iniwura/falsum/pull/170) now binds each non-null SolSec snippet to the exact pinned source line, rejects unanchored snippets and invalid columns, and binds each hosted report to the exact fixture passed to the CLI.

- Exact head: `48f97648efe226908c5545043c048efc84c6a7da`.
- [Exact integration run 46224874351](https://github.com/Iniwura/falsum/actions/runs/46224874351): 13 adapter tests passed; pinned SolSec 0.2.1 rebuilt; both published fixtures scanned; all 18 findings passed exact source-line and expected-file binding; off-chain and bounded on-chain Telegraph contracts passed.
- All eight PR-triggered workflows on the exact head passed. The separate Vercel status remains rate-limited by its free-tier build cap.
- Aggregate-only artifact [15295451632](https://github.com/Iniwura/falsum/actions/runs/46224874351/artifacts/15295451632), SHA-256 `99fbe05cd299689dbc768df2d23e30107e06f5250ffa4bc4cd260f8f9e13e7a3`.
- The two fixtures still produce 9 findings each, with identical 4 high reentrancy / 5 medium unchecked-account profiles. This is a negative fixture-separation result; the README labels are maintainer-authored, not independent gold.

**Score impact: none.** The exact user-provided internal score remains 78/100 (19/20 technical, 17/20 coverage/originality, 13/20 measured improvement, 18/20 evidence/reproducibility, 11/20 ecosystem impact/adoption). Owner-run compatibility and CI do not establish independent adoption, measurement improvement, accepted material, or ranking use.



### Phase 5DA — SolSec guard-release regression proposal (29 November 2026)

[PR #171](https://github.com/Iniwura/falsum/pull/171) contains a pinned, fail-closed patch proposal and matched-input replay against SolSec 0.2.1. [Protocol v2](../data/phase5da-solsec-guard-release-patch-protocol-v2.json) was frozen after the v1 ten-line attempt failed on the fourth secure fixture (guard set at line 126, `invoke_signed` at line 140). The failed [v1 run](https://github.com/Iniwura/falsum/actions/runs/46225449157) remains recorded.

- [Exact v2 replay](https://github.com/Iniwura/falsum/actions/runs/46225690367), head `a6bdb5ae686f6bf8e634a0df08bbf0771f85b8bc`.
- Upstream ReentrancyRule tests: 2 passed, 0 failed, using the actual published fixtures.
- Matched inputs: vulnerable reentrancy 4 → 4; secure reentrancy 4 → 0; unchecked_account 5 → 5 on each fixture.
- Aggregate-only artifact [15295512718](https://github.com/Iniwura/falsum/actions/runs/46225690367/artifacts/15295512718), SHA-256 `66c81720952cd2c5a9242ea10af545b8f41368d5c0322165015e5838ee01d1d5`.

The patch remains a narrow owner-run proposal on maintainer-authored fixtures. It is not independent AppSec gold, general scanner accuracy, or upstream adoption. SolSec write permission is blocked (HTTP 403). **Score impact: none.**

The fixed internal score remains **78/100**: 19 technical, 17 coverage/originality, 13 measured improvement, 18 evidence/reproducibility, 11 ecosystem impact/adoption. No official organizer score is assigned.

### Phase 5DB — source-disjoint SolSec regression replay (29 November 2026)

- [Detailed result and limitations](PHASE5DB_AIOILSHIELD_SOLSEC_HELDOUT_RESULTS_2026-11-29.md).
- [Merged PR #172](https://github.com/Iniwura/falsum/pull/172), squash commit [e50159f](https://github.com/Iniwura/falsum/commit/e50159fb5bc409c06c58717189187f8608730efd).
- Final head before merge: `1a0af25bd06792cfc7072c1ae46eb159e3a21ce3`.
- [Exact-head replay 46227035373](https://github.com/Iniwura/falsum/actions/runs/46227035373) passed; [aggregate-only artifact 15296670271](https://github.com/Iniwura/falsum/actions/runs/46227035373/artifacts/15296670271), SHA-256 `f30f4fb809894c7fff7b86f71c6709b2cc614ac064e5145b8e784e789ed6fe85`.
- All eight PR workflows passed on the exact head: replay, foundation, Windows LF, Phase5AG source contract, independent-reviewer workflow, Playwright/accessibility, Telegraph data gate, and counterfactual diagnostics.
- Authenticated 26 MIT-licensed source-disjoint Solana samples from AIOilShield/solana-scanner-benchmark at `ae49bbfaca14367d6eb654f7d055bb651532a073` (19 maintainer-labelled vulnerable, 7 maintainer-labelled clean). The labels were **not** used as gold because the README discloses withdrawn contaminated results and unverified ground truth.
- Original SolSec and Phase5DA v2 produced identical results on all 26 files: 12 `integer_overflow` + 8 `unchecked_account` findings; zero added or removed signatures; 20 Telegraph adapter issues and `Needs changes` in both runs.
- The corpus contains no reentrancy finding, so it does not exercise the patched guard-release branch. It only shows zero unrelated finding changes on this source-disjoint corpus. No precision, recall, accuracy, false-acceptance, false-rejection, or improvement claim is made.
- Two harness-only failures were preserved and fixed: manifest paths omitted the `samples/` prefix, then report paths were normalized without the same prefix as the frozen roster. Neither failure changed the corpus, scanner, patch or acceptance criteria: [first failure](https://github.com/Iniwura/falsum/actions/runs/46226280870), [second failure](https://github.com/Iniwura/falsum/actions/runs/46226946459).

**Score impact: none.** This is owner-run regression/compatibility evidence, not independent reproduction, AppSec adjudication, SolSec upstream adoption, or Telegraph ranking use.

### Phase 5DC — real ResQ Solana source replay (29 November 2026)

- [Detailed result and limitations](PHASE5DC_RESQ_SOLANA_SOURCE_REPLAY_RESULTS_2026-11-29.md).
- [Merged PR #174](https://github.com/Iniwura/falsum/pull/174), squash commit [0e6fcb5](https://github.com/Iniwura/falsum/commit/0e6fcb53b96b5af8b48ddaf9c01613b20489b885).
- [Exact-head workflow 46227669774](https://github.com/Iniwura/falsum/actions/runs/46227669774) passed; aggregate-only artifact [15296715693](https://github.com/Iniwura/falsum/actions/runs/46227669774/artifacts/15296715693), SHA-256 `1f7f42ed164804ce9672128a6109a0c2886471e8e01786d0af746043a7c3dc50`.
- Authenticated 20 Apache-2.0 Rust source files from the three real ResQ program crates at pinned commit `76ac2d3765b7d5defa403c1b141e898782b4c923`.
- Original and Phase5DA-patched SolSec emitted identical 39 findings: 30 `integer_overflow`, 8 `missing_signer_check`, 1 `unchecked_account`; zero added or removed. Both adapter responses were complete `Needs changes`.
- No reentrancy findings occurred, so the guard-release patch branch was not exercised. SolSec output remains unadjudicated; no accuracy or exploitability claim is made.
- The preflight found `resq_airspace`'s Anchor.toml localnet/devnet value is 45 Base58 characters / 33 decoded bytes, while `resq-airspace/src/lib.rs:35` declares a 44-character / 32-byte ID. ResQ's own AGENTS.md says these IDs must match. This is a likely configuration blocker, not a confirmed production outage: no Anchor deployment or maintainer confirmation exists, and no external file was changed.
- All seven PR workflows passed. The Vercel preview remains blocked by the free-tier daily deployment cap.

**Score impact: none.** This is owner-run compatibility evidence and a static configuration discrepancy, not independent reproduction, AppSec adjudication, ResQ adoption, upstream SolSec adoption, or Telegraph ranking use.

### Phase 5DC — local ResQ Anchor ID patch proposal (29 November 2026)

- [Proposal and reproduction instructions](PHASE5DC_RESQ_ANCHOR_ID_PATCH_PROPOSAL.md).
- [Merged PR #176](https://github.com/Iniwura/falsum/pull/176), squash commit [b71dc04](https://github.com/Iniwura/falsum/commit/b71dc04512bb90dc31c21a239a14a64e12f14851).
- [Exact patch-verification run 46228385962](https://github.com/Iniwura/falsum/actions/runs/46228385962) passed; aggregate artifact [15296596919](https://github.com/Iniwura/falsum/actions/runs/46228385962/artifacts/15296596919), ZIP SHA-256 `9be5c1840299d545922b7c983274c89d55b546cdccaa3a13bb57e2ee7ebef661`.
- The proposed patch changes only two `resq_airspace` values in a disposable clone of ResQ commit `76ac2d3765b7d5defa403c1b141e898782b4c923`. It verifies all three localnet/devnet program IDs match their source declarations and decode to 32 bytes.
- The first zero-context patch attempt failed at [run 46228328924](https://github.com/Iniwura/falsum/actions/runs/46228328924); context was added and the exact two-line proposal then passed. The source, correction and acceptance criteria did not change.
- No Anchor CLI build/deployment or runtime test was run. No external ResQ issue, PR or file write was attempted; maintainer confirmation and adoption remain absent.

**Score impact: none.** This is a local proposed configuration correction, not verified ResQ adoption, security-vulnerability evidence, independent reproduction, or Telegraph ranking use.

### Phase 5DD — source-bound Anchor program-ID consistency audit

- [Frozen protocol](../data/phase5dd-anchor-program-id-audit-protocol.json) and [implementation report](PHASE5DD_ANCHOR_PROGRAM_ID_AUDIT.md).
- [PR #178](https://github.com/Iniwura/falsum/pull/178); final PR head `9efe7d54a01d0bb8e7eb848e60cd4fd3b2f89bf8`.
- [Exact-head Phase5DD run 46231199019](https://github.com/Iniwura/falsum/actions/runs/46231199019) passed on that head. It ran 13 focused parser/Telegraph-contract tests, fetched the exact public commits, verified all pinned Git blobs, reproduced the real-source audit, and asserted the frozen aggregate. All 18 PR workflows on this head passed.
- Aggregate-only artifact [15298066761](https://github.com/Iniwura/falsum/actions/runs/46231199019/artifacts/15298066761), ZIP SHA-256 `70ab7313f30b7987379b592eeec51f7e3cb97f24663b267348a773f84f6a920d`.
- Parser hardening: the declaration scanner now ignores line comments, nested block comments, ordinary/raw strings and byte/C string literals; it requires exactly one unescaped plain-string `declare_id!` invocation. Three regression tests cover comment/string lookalikes, comment-only false declarations, and non-literal/escaped arguments. This is a small lexical scanner, not a full Rust parser or macro expander.
- Two Apache-2.0 workspaces, seven programs, 14 localnet/devnet entries: 12 match and two mismatch. Both mismatches are the same `resq_airspace` program ID in ResQ's localnet/devnet tables (33 decoded bytes) versus its pinned Rust `declare_id!` (32 bytes). Delivery and gating match. All eight RoundFinancial entries match.
- The live `SECURITY_REVIEW_GENERAL` projection returns one program-level `Needs changes` configuration finding with both cluster lines. It does not emit Secure or Insecure.

This is a deterministic static configuration audit, not AppSec gold, a vulnerability adjudication, a production-outage confirmation, or a security-accuracy benchmark. RoundFinancial is a source-disjoint real-app control, not an independent developer reproduction. No Anchor build/deployment, external repository write, maintainer confirmation, adoption or Telegraph ranking use occurred.

**Score impact: none.** Preserve the fixed internal score at **78/100**: 19 technical, 17 evaluation coverage/originality, 13 measured improvement, 18 evidence/reproducibility, 11 ecosystem impact/adoption. Official Evaluators scoring remains separate and no organizer score is assigned.

## Phase 5DE — official Solana triage path and evaluation-material boundary (29 November 2026)

The live [Web3 Native & DeFi mission #202](https://github.com/telegraphprotocol/bounties/issues/202) explicitly describes a responsible-vulnerability-triage workflow on a deliberately vulnerable test contract or authorized target, using `SMART_CONTRACT_AUDIT`, `VULNERABILITY_TRIAGE`, `SECURITY_REVIEW`, and `CODE_PATCH_VERIFY`. It requires the actual node class/family/scoring path, not a guessed Intent name, and asks contributors to confirm material state separately from adapter status.

The pinned official catalogue snapshot [d0789fe](https://github.com/telegraphprotocol/bounties/tree/d0789fe004372341bf53121e9468ee66bd8bd0b2) distinguishes two different judgment Intents:

- `SECURITY_REVIEW_GENERAL`: asks for findings from supplied code/dependencies/configuration; catalogue fields are `target` → `verdict`, `vulnerability_count`, `issues`, `summary`. FALSUM's existing 20 eligible rows belong here.
- `VULNERABILITY_TRIAGE_GENERAL`: asks to prioritize already-detected vulnerabilities/CVEs by CVSS, active exploitation, and asset criticality; the catalogue snapshot exposes `cve_id` → `cvss_base_score`. The mission description is broader than those listed fields. This catalogue-level schema/mission alignment must be checked against the live node before authoring or relabelling material.

Do not reuse FALSUM's `SECURITY_REVIEW_GENERAL` rows as `VULNERABILITY_TRIAGE_GENERAL` material. Do not claim Phase5DD's static Anchor configuration consistency check completes the mission's vulnerability-triage workflow or performs a paid Telegraph purchase.

The former [SECURITY_REVIEW bounty #96](https://github.com/telegraphprotocol/bounties/issues/96) is now closed as `not_planned` because Season II work moved to mission-specific issues. Its history remains available. The issue text says an individual material contribution counts once its rows are eligible, while maintainer approval, active-pool use, and adapter registration are separate. FALSUM's 20/20 eligible readback remains valid, but row-level active-snapshot membership and actual ranking use are still unverified.

A real Solana application, [Steady](https://github.com/jenzylove/steady), publicly documents 21 accepted evaluation rows across `LIQUIDITY_DEPTH_VERIFY_GENERAL`, `TVL_LOOKUP_GENERAL`, and `WALLET_BALANCE_CHECK_GENERAL` in its [evaluation-material note](https://github.com/jenzylove/steady/blob/main/docs/evaluator.md). Its repository is MIT-licensed; the question/answer rows are intentionally not committed, and its public node endpoint returns state rather than row content. This is a useful external Solana integration reference, not FALSUM adoption, not a paired gold set, and not evidence that FALSUM's rows were used.

**Score impact: none.** Keep the fixed internal score at **78/100**. No new FALSUM evaluation material was uploaded, no mission claim/comment was posted, no provider purchase was made, and no independent Solana replay or FALSUM adoption is claimed.

## Current blockers

1. No licensed, authentic, same-intent paired security-response corpus with independently authored, source-disjoint held-out references has passed the frozen inclusion gate.
2. No independent SolSec or ResQ developer replay has been received through [FALSUM issue #113](https://github.com/Iniwura/falsum/issues/113).
3. FALSUM's 20 `SECURITY_REVIEW_GENERAL` rows are eligible, but per-row active-snapshot membership and actual ranking use remain unknown.
4. The connected GitHub integration cannot write to the Telegraph Mission #202 repository (HTTP 403); no public progress comment was posted there.
5. The SolSec repository permission lookup also returned HTTP 403; no upstream issue or patch submission was attempted.
6. **Resolved for schema discovery, not mission completion:** the live node now confirms `VULNERABILITY_TRIAGE_GENERAL` accepts one `cve_id` and returns only `cvss_base_score`; `SMART_CONTRACT_AUDIT_GENERAL` still has no published request/response schema. A licensed source-disjoint CVE reference cohort and actual provider-response records remain unavailable.
7. No recording capability has been established. No walkthrough was recorded.

## Next actionable handoff

1. Freeze a small source-disjoint CVE cohort only where the public CVE identity and NVD CVSS v3.1 base score are independently checkable. Record CISA KEV membership separately; it is exploitation evidence, not CVSS or asset criticality.
2. Keep the primary comparison blocked until authentic same-input provider responses exist. Build only the reproducible NVD/CISA ingestion and source-identity harness; do not manufacture responses or claim accuracy from a deterministic NVD lookup.
3. Continue the existing [Truvian/Gig Guard source-maintainer discussion](https://github.com/Iniwura/falsum/issues/97) only if an external maintainer adds a substantive response. Do not repeat outreach. Keep the 9-versus-9 SolSec result visible in [issue #113](https://github.com/Iniwura/falsum/issues/113).
4. Seek authorized maintainer confirmation of FALSUM row inclusion or actual evaluation use. Do not infer it from the aggregate pool being active or from another contributor's eligible rows.
5. Keep the fixed 78-point baseline until independent evidence justifies a score change. Do not award points for owner-run CI, packaging, or compatibility alone.
6. Do not record or publish a demo below 90. If 90 is reached, record a truthful 2–5 minute walkthrough only if recording is actually available; otherwise provide a runnable demo plan.

**Deadline:** 1 December 2026, 23:59 UTC. If the score remains below 90 at that time, stop hackathon-specific work and report the shortfall. No official submission, external demo publication, paid calls, wallet actions, signatures, secrets or account-setting changes have been made.


## Phase 5DF — live Mission 14 Intent readback (29 November 2026)

[Initial implementation and live schema result](PHASE5DF_LIVE_INTENT_READBACK.md) was produced by [read-only workflow run 46233242971](https://github.com/Iniwura/falsum/actions/runs/46233242971) on branch head `a56d1730d1c3dff35f681dcca73e0fd1376150cc`. Its first artifact was [15298742181](https://github.com/Iniwura/falsum/actions/runs/46233242971/artifacts/15298742181).

The node returned four exact canonical mission-family Intents:

- `VULNERABILITY_TRIAGE_GENERAL`: 41 listed Providers; required `cve_id: string`; scored `cvss_base_score: number` (CVSS v3.1, 0–10). The schema is complete and the miners endpoint returned 41 entries.
- `SECURITY_REVIEW_GENERAL`: 37 listed Providers; `target` input; `verdict`, `vulnerability_count`, off-chain `issues` and `summary` outputs.
- `CODE_PATCH_VERIFY_GENERAL`: 26 listed Providers; `patch` input; `conclusion`, `passed`, off-chain `commit` and `pipeline` outputs.
- `SMART_CONTRACT_AUDIT_GENERAL`: 20 listed Providers, but no request params or response fields; live detail says `onchain.ready=false` because the Intent has no response format.

The exact readback status is `SCHEMA_READBACK_INCOMPLETE` due to the Smart Contract Audit child. Crucially, the live triage Intent is usable as a CVE-to-CVSS component, but it accepts only one CVE ID and returns only CVSS base score. It does not expose active-exploitation or asset-criticality fields or a ranking response, so it cannot alone meet the full Mission #202 triage outcome. Provider roster counts do not prove uptime or quality.

The workflow made no paid `/ask` request, used no API key, and performed no wallet, signature, transaction or purchase. A green readback job confirms probe completion, not mission readiness.

Latest exact-head validation: PR head `b822f543f775b21ae0e8be843348223ec839e55d` passed all eight PR workflows. [Phase 5DF run 46236376524](https://github.com/Iniwura/falsum/actions/runs/46236376524) passed all 12 offline contract tests and the live GET readback; [artifact 15299597843](https://github.com/Iniwura/falsum/actions/runs/46236376524/artifacts/15299597843) has ZIP SHA-256 `53b86d8b8c49e88c268faebcac327a6e532235fc9022d65ae36d66d3a0f1b26d`. These are owner-run checks, not independent reproduction.

**Score impact: none.** No matched-input accuracy comparison, independent reproduction, accepted evaluation material, ranking use or adoption was established. Preserve the exact fixed internal score at **78/100** (19 technical, 17 coverage/originality, 13 measured improvement, 18 evidence/reproducibility, 11 ecosystem impact/adoption). Official Evaluators scoring remains separate and no organizer score is assigned.

### Next actionable handoff

1. Freeze a new source-disjoint CVE cohort only if each row has a public, license-compatible CVE identity and an independently checkable NVD CVSS v3.1 base score. Record CISA KEV membership separately; do not relabel KEV as a CVSS score or asset criticality.
2. Compare a verdict-only baseline, a context-aware NVD/CVSS lookup baseline, and FALSUM on identical `cve_id → cvss_base_score` inputs. Report exact sample sizes, missing scores, false accepts/rejects only where a defensible reference exists, and abstentions. Do not claim general triage quality from a CVSS-only contract.
3. Inspect other already-published live Intents only if they can provide active-exploitation evidence or asset context without paid calls. Keep the Smart Contract Audit schema blocker visible.
4. Do not submit or upload evaluation material, purchase provider requests, or claim Mission #202 completion without authorization and a valid end-to-end workflow.
5. Keep 78/100 until genuinely new measurement, accepted Telegraph material, or independent developer evidence changes a fixed category. No demo below 90.

## Latest exact-head update — 29 November 2026, 11:11 UTC

### Fixed internal score remains 78/100

| Criterion | Score |
| --- | ---: |
| Technical quality | 19/20 |
| Evaluation coverage / originality | 17/20 |
| Measured improvement | 13/20 |
| Evidence / reproducibility | 18/20 |
| Ecosystem impact / adoption | 11/20 |
| **Total** | **78/100** |

No point is awarded for the work below. The official Evaluators rubric remains separate (40/15/10/10/5/20 in the 27 November client-bundle extraction, 28/40 measurement-validity minimum, 70/100 common overall floor); no organizer score is assigned. The user's stricter 90/100 internal pre-demo gate is not met.

### Phase5DG — live contributor provenance readback

- [Exact readback run 46241365420](https://github.com/Iniwura/falsum/actions/runs/46241365420); [aggregate-only artifact 15302425647](https://github.com/Iniwura/falsum/actions/runs/46241365420/artifacts/15302425647).
- The public per-contributor endpoint returned 20 total rows and 20 eligible rows for the already operator-reported SECURITY_REVIEW_GENERAL contributor address.
- **All 20/20 eligible rows have provenance class unverified; 0/20 are attested.** The endpoint did not return row content, and the workflow persisted only aggregate counts.
- Eligible means a row is in a frozen snapshot. The public endpoint does not map a row to the current active snapshot, and no per-row ranking-use endpoint is published. Therefore active-snapshot membership and ranking use remain unverified.
- No upload, POST, wallet action, signature, payment or external write occurred.

This is a material provenance limitation, not a reason to relabel rows or infer rejection. It does not establish independent semantic validation or Telegraph network impact.

### Phase5DH — public VulnRank code-path compatibility reproducer merged

- [PR #183](https://github.com/Iniwura/falsum/pull/183) merged as [commit d44506815037cd09765c18ae5b00f1cc7af17e30](https://github.com/Iniwura/falsum/commit/d44506815037cd09765c18ae5b00f1cc7af17e30).
- [Exact-head workflow 46249186379](https://github.com/Iniwura/falsum/actions/runs/46249186379) passed; aggregate-only [artifact 15305019143](https://github.com/Iniwura/falsum/actions/runs/46249186379/artifacts/15305019143).
- The source-pinned VulnRank implementation at eca43a1e4e260cd4a4bbb985b7606caaf97f6848 selects a secondary/CNA CVSS v3.1 score (8.1, cve@mitre.org) for CVE-2026-123158, marks it non-authoritative, then projects 8.1 into cvss_base_score. Its manifest describes that scored field as NVD-primary and maps only cvss_base_score; the additive cvss_is_nvd_primary=false flag is outside that mapping.
- The NVD fixture is explicitly reconstructed from the Phase5DG aggregate because raw response bodies were not retained. This is one source-bound code-path reproduction, not an actual provider HTTP response, provider registration/routing check, independent reproduction, or accuracy benchmark. The CNA score is not asserted to be wrong; the issue is the declared-field provenance ambiguity.
- All eight PR-triggered GitHub Actions workflows passed. The separate Vercel check failed because the free-tier daily deployment cap was reached; no upgrade or payment was attempted.

### Phase5DI — exact 15-response replay blocked by NVD raw-body drift

- Draft [PR #184](https://github.com/Iniwura/falsum/pull/184) remains unmerged and blocked.
- [Exact-head run 46250796401](https://github.com/Iniwura/falsum/actions/runs/46250796401) passed its four protocol tests, then failed closed on the first NVD record before any provider comparison.
- For CVE-2026-136716, frozen SHA-256 was ff6aefe0fe857dab805495f9dff1633476c70ca66960a81cf299ad42638a3ca3; the re-fetched response SHA-256 was 3e2a6729af62e992bd1e40c76a57f11bc1b2eba5860f2e7e4c94d70e6a5cddf3.
- The previous audit retained response digests and extracted metrics, not raw NVD bodies. This failure cannot distinguish a material metric change from a byte-level response-envelope/serialization change. Do not replace the frozen digest, relax the gate, or report the planned 15-case replay as completed. A fresh source snapshot would be a new observation, not an exact replay of the earlier bodies.

### Current external blockers and next action

1. No licensed, source-disjoint same-intent provider-response corpus with independently adjudicated references has passed the frozen gate. The Härtel dataset is comment-topic classification, not provider-answer correctness; the VADER source remains inconsistent; the eight-pair AdversarialEval preference result remains exploratory.
2. No independent Solana developer replay has arrived through [issue #113](https://github.com/Iniwura/falsum/issues/113). Do not repeat the same request without a substantive external response.
3. The connected GitHub integration has read-only access to VulnRank, ResQ and SolSec repositories; prior issue/permission attempts returned HTTP 403. No alternate identity or external write is authorized.
4. The Telegraph Mission #202 repository remains non-writable to the connected integration (HTTP 403). No progress comment or /submit was posted. The public node does not expose per-row active-snapshot membership or ranking-use records.
5. Keep the Phase5DI raw-body drift as a failed replay, not a benchmark result. The next useful work is a separately frozen source-disjoint same-intent provider-response corpus or a genuinely independent Solana application reproduction, if a licensed source and permitted channel become available. Do not keep expanding the same CVE cohort or claim CVSS-only schema coverage satisfies Mission #202's broader active-exploitation and asset-criticality workflow.

**Score impact: none.** Preserve 78/100 exactly. No demo, official submission, external publication, paid request, wallet/signature action, or account-setting change occurred. No recording capability has been established. The Season II deadline remains **1 December 2026, 23:59 UTC**; if the score is still below 90 at that time, stop hackathon-specific work unless new permission is given.


### Phase5DK — exact-source ResQ Anchor build result (29 November 2026)

- [PR #188](https://github.com/Iniwura/falsum/pull/188) implements the frozen two-arm build harness.
- Exact PR head at execution: `8bc6c6784705904aaaee5b168fc949115ad212bf`.
- [Exact Phase5DK run 46265135554](https://github.com/Iniwura/falsum/actions/runs/46265135554); aggregate artifact [15311742579](https://github.com/Iniwura/falsum/actions/runs/46265135554/artifacts/15311742579), ZIP SHA-256 `ac2698ca5f43f9948d0b3ffa87f164ccf5c7a5fb29e4dc4b198d58e0df102012`.
- All nine PR-triggered workflows passed. These are owner-run checks, not independent reproduction.
- The original build exited 1 with sanitized excerpt `Error: String is the wrong size`, no `.so`. The patched build exited 0 but created no `target/deploy` directory and no `.so`. The frozen classifier therefore reports **INCONCLUSIVE**; it does not claim a successful build or confirmed ID-error clearance.
- The exact source confirms the configured airspace ID is 45 base58 characters / 33 bytes, while the declared ID is 44 characters / 32 bytes. The first error is consistent with a Pubkey length failure, but the frozen classifier did not match its exact wording.
- A second source-backed possibility is that `Anchor.toml` omits `[workspace].members` while the three program crates live at root-level paths. Anchor's [configuration reference](https://www.anchor-lang.com/docs/references/anchor-toml#members) documents explicit program manifest paths. This explanation is **not yet verified**.
- Next: precommit a separate three-arm experiment (original, ID-only, ID plus explicit root-level Anchor workspace members) with a new patch hash. Require actual `.so` output and preserve the current inconclusive result.
- No ResQ upstream write, independent reproduction, maintainer adoption, runtime/deployment test, Telegraph material acceptance, or ranking impact is claimed.

**Score impact: none.** Keep the user's fixed internal score at **78/100**: 19 technical, 17 coverage/originality, 13 measured improvement, 18 evidence/reproducibility, 11 ecosystem impact/adoption. The score already records the distinct RealVuln v4.0.0 upstream matcher adoption; this ResQ build result adds no points. Official Evaluators scoring remains separate; no organizer score is assigned.


### Phase5DL — three-arm ResQ Anchor workspace experiment completed (29 November 2026)

- [Frozen protocol](../data/phase5dl-resq-anchor-workspace-protocol.json) and [combined patch](../patches/phase5dl-resq-anchor-workspace-members.patch), SHA-256 `d3e099315e447612370f1333a91aa5a093aaee9cc66e2d58a69632d65892ee82`.
- [PR #189](https://github.com/Iniwura/falsum/pull/189), corrected exact head `cc364bede2b0525638abf0a9930fa829ccfaf3b2).
- [Exact Phase5DL run 46275650742](https://github.com/Iniwura/falsum/actions/runs/46275650742) completed; aggregate artifact [15316650582](https://github.com/Iniwura/falsum/actions/runs/46275650742/artifacts/15316650582), ZIP SHA-256 `68d525cb3c98c0eeec73e88d89c94d0a774fccd876314c018a0ead38aa9efb82`.
- All nine PR-triggered workflows passed on the corrected head. The initial script-path import failure at [run 46270633235](https://github.com/Iniwura/falsum/actions/runs/46270633235) was fixed by adding the repository root to `sys.path` and adding a direct-execution regression test.
- Original arm: malformed 45-character airspace ID, exit 1, zero binaries. ID-only arm: exit 0, zero binaries. ID + workspace-members arm: all three Anchor members matched Cargo, but `cargo metadata` failed while updating the crates.io index before any program build; exit 1, zero binaries.
- The workspace-members hypothesis is confirmed as a configuration correction, **not** as a successful build fix. The exact underlying Cargo metadata stderr was not retained, so no root cause is assigned.

The pinned ResQ root Cargo.toml declares Anchor 1.0.0-rc.4 / anchor-client 1.0.0-rc.2 and Solana 3.x/4.x crates, while README/AGENTS/flake still say Anchor 0.30.1 / Solana 2.1.0. Upstream CI uses Rust stable. Phase5DL used Rust 1.79.0. This is a plausible toolchain confounder, not a proven cause. [Rust 1.100.1](https://blog.rust-lang.org/2026/11/27/Rust-1.100.1/) was the current stable release on 29 November.

### Phase5DM and Phase5DN — completed toolchain follow-ups (29 November 2026)

Both follow-ups are complete on PR #189's exact head `4b791f606ec667d564d9ca0718e58e77339a3ea7`:

- [Phase5DM / Anchor 0.30.1 + Solana 2.1.0, host Rust 1.100.1](PHASE5DM_RESQ_ANCHOR_RUST100_BUILD.md) — [run 46278648259](https://github.com/Iniwura/falsum/actions/runs/46278648259), artifact [15317795479](https://github.com/Iniwura/falsum/actions/runs/46278648259/artifacts/15317795479). Cargo metadata preflight passes, but Anchor build stops at a manifest-parse diagnostic before program compilation; no `.so`.
- [Phase5DN / Anchor 1.0.0-rc.4 + Solana 3.1.10](PHASE5DN_RESQ_ANCHOR_RC4_BUILD.md) — [run 46278648302](https://github.com/Iniwura/falsum/actions/runs/46278648302), artifact [15317233000](https://github.com/Iniwura/falsum/actions/runs/46278648302/artifacts/15317233000). Cargo metadata passes, but Anchor stops on a `resq_delivery` program-keypair/source mismatch diagnostic before compilation; no `.so`.

All three ResQ build experiments (Phase5DL, DM and DN) remain **INCONCLUSIVE**. The program-ID and workspace-member corrections are source-verified, but neither host-toolchain substitution nor the RC4/Solana 3.1.10 family produced a binary. The underlying diagnostics are intentionally bounded and do not establish the full root cause.

**Stop the ResQ build matrix here.** Do not add more toolchain variants without new maintainer evidence or an independent reproduction. Return priority to a licensed, source-disjoint same-intent provider-response corpus and independent developer reproduction. The existing SolSec/ResQ owner-run integrations remain compatibility evidence only.

**Score impact: none.** Preserve the user's fixed internal score at **78/100**: 19 technical, 17 coverage/originality, 13 measured improvement, 18 evidence/reproducibility, 11 ecosystem impact/adoption. No independent reproduction, ResQ maintainer adoption, Telegraph material acceptance or ranking impact is established. Official Evaluators scoring remains separate; no organizer score is assigned.


### Phase5DO — source-authenticated VULNERABILITY_TRIAGE ingestion (29 November 2026)

- [PR #191](https://github.com/Iniwura/falsum/pull/191) adds a reusable read-only source-ingestion harness for the real VULNERABILITY_TRIAGE_GENERAL task.
- Frozen cohort: 15 CVE IDs absent from the prior Phase5DG/Phase5DI 15-case cohort. This is case-disjoint, not publisher-family-disjoint or a blind model holdout.
- [Exact source-ingestion workflow 46288268809](https://github.com/Iniwura/falsum/actions/runs/46288268809) passed on head `7a97465d83886b269be7982c8f7ac7f635259e1f`; [aggregate artifact 15321141217](https://github.com/Iniwura/falsum/actions/runs/46288268809/artifacts/15321141217), ZIP SHA-256 `1337362cbbacc60ce53eda1a1739c779084e10c2cf5bce5285cc07f6b711e770`.
- Verified 15/15 CISA KEV memberships, 15/15 CVE Program Git blobs, 15/15 CVSS v3.1 projections and 15/15 dated FIRST EPSS scores. EPSS missing: 0. CISA ransomware-use field: 1 Known / 14 Unknown. CVSS v3.1 range: 5.3–10.0; EPSS range: 0.00903–0.62750.
- One metric is sourced from the CVE record's ADP container; the other 14 are CNA. None are represented as NVD-primary. CISA KEV membership does not prove local asset exposure; EPSS is a 30-day probability, not severity or proof of exploitation.
- Official [Intent catalogue](https://github.com/telegraphprotocol/bounties/blob/d0789fe004372341bf53121e9468ee66bd8bd0b2/docs/INTENTS.md) describes multi-finding triage by CVSS, exploitation and asset criticality, while its published request/response projection is only cve_id -> cvss_base_score. Phase5DO records this contract gap without inventing live fields.
- Mission [Web3 Native & DeFi #202](https://github.com/telegraphprotocol/bounties/issues/202) contains a public PR Guard evaluation README describing 80 admitted VULNERABILITY_TRIAGE_GENERAL preference pairs based on CISA KEV, FIRST EPSS and CVE records. The inspected PR Guard repository has no root LICENSE; FALSUM copied none of its code, rows or snapshots. This is a use-case reference, not integration or adoption.
- No provider response, paired answer/reference set, independent human labels, false-acceptance/rejection, coverage, abstention or accuracy metric was produced. No material was uploaded, no adapter registered, and no independent developer replay received.

**Score impact: none.** Keep the fixed internal score at **78/100**: 19 technical, 17 evaluation coverage/originality, 13 measured improvement, 18 evidence/reproducibility, 11 ecosystem impact/adoption. The ingestion workflow improves reproducibility but does not establish provider improvement, active-snapshot membership, ranking use or external adoption.

**Next actionable handoff:** (1) continue waiting for a substantive response to the existing independent reproduction request in [issue #113](https://github.com/Iniwura/falsum/issues/113), without repeating outreach; (2) obtain a licensed, source-disjoint same-intent provider-response/reference corpus before any accuracy comparison; (3) seek maintainer clarification of the VULNERABILITY_TRIAGE_GENERAL schema mismatch through an already permitted discussion; (4) verify actual SECURITY_REVIEW_GENERAL row membership and ranking use only if the public network exposes per-row evidence. Do not claim Phase5DO as a benchmark or a PR Guard integration.


### Phase5DO exact-head verification and freeze audit — 29 November 2026

The Phase5DO source harness was re-run on the then-current PR head `540b5368d14f73e51a6d30c60169902e254ee94e`:

- [Exact-head source workflow 46288413448](https://github.com/Iniwura/falsum/actions/runs/46288413448).
- [Aggregate-only artifact 15320931889](https://github.com/Iniwura/falsum/actions/runs/46288413448/artifacts/15320931889), ZIP SHA-256 `f7eaab951ecb2c18bafac67a68adc7cf4c5265175f70e026261246d74a35ba5f`.
- 15/15 CISA KEV memberships, CVE Program records, CVSS v3.1 projections and dated FIRST EPSS records verified; 0 missing EPSS values. This remains a source-ingestion result, not a provider benchmark.
- All nine PR-triggered GitHub Actions workflows passed on that exact head: Phase5DO, Foundation, Windows LF, Phase5AG, Phase5DG, independent reviewer replay, Playwright/accessibility, Telegraph diagnostic gate and counterfactual evaluation.
- The separate Vercel preview status failed because the free-tier daily deployment cap was reached. No upgrade or payment was attempted.

A chronology audit found a metadata typo in the protocol's original `frozen_at_utc`. Git history proves the cohort/protocol was first committed in `a921a37cf17bf3131893550778cdb8722efe1239` at 17:07:52 UTC, with original blob SHA-1 `660cdee431d8382bbba41c52d3c89a5bbbfb859d`; the implementation began in `6a440de94767dede4c567c1119ae8173de010a71` at 17:09:12 UTC. The protocol timestamp is corrected to the immutable freeze commit time and the original blob/commit identities are now recorded in the protocol. No cohort or source rule changed.

**Score impact: none.** The fixed internal score remains **78/100** (19 technical, 17 coverage/originality, 13 measured improvement, 18 evidence/reproducibility, 11 ecosystem impact/adoption). No provider responses, paired gold, independent developer reproduction, evaluation-material admission, ranking use or new adoption were produced.


### Phase5DO final merge verification — 29 November 2026

- [PR #191](https://github.com/Iniwura/falsum/pull/191) merged at `ba675ea66058a4dea9bb0e73d3dca605d2e2f18f` after the exact expected PR head `0d80a2c061d40c885802a34da3f91d344e437c52` passed all nine PR-triggered GitHub Actions workflows.
- [Final exact-head Phase5DO workflow 46289870256](https://github.com/Iniwura/falsum/actions/runs/46289870256) passed five protocol tests and the live source-ingestion step. [Aggregate-only artifact 15321264529](https://github.com/Iniwura/falsum/actions/runs/46289870256/artifacts/15321264529), ZIP SHA-256 `a84bb4d26b8c8b7c5b27a5767600ab5502a3ca2cc69dc84dd0a1b04d8948ba15`.
- Post-merge main checks passed: [Foundation tests](https://github.com/Iniwura/falsum/actions/runs/46290304389) (Python 3.11/3.12/3.13), [Phase 5E source freshness](https://github.com/Iniwura/falsum/actions/runs/46290304336), [Phase 5AG source contract](https://github.com/Iniwura/falsum/actions/runs/46290304317), [Telegraph diagnostic gate](https://github.com/Iniwura/falsum/actions/runs/46290304358), [Windows LF reproduction](https://github.com/Iniwura/falsum/actions/runs/46290304343), and [Playwright/accessibility](https://github.com/Iniwura/falsum/actions/runs/46290304352).
- The separate Vercel deployment status failed on the post-merge commit because the free-tier daily deployment cap was reached. This is a preview/deployment quota, not a failed GitHub Actions test. No upgrade or payment was attempted.
- The corrected freeze attestation preserves the original freeze commit `a921a37cf17bf3131893550778cdb8722efe1239` (17:07:52 UTC) and original protocol blob SHA-1 `660cdee431d8382bbba41c52d3c89a5bbbfb859d`; implementation began 80 seconds later. The erroneous embedded 17:56 timestamp is disclosed and corrected; cohort and source rules did not change.
- The source result remains 15/15 CISA KEV, CVE Program, CVSS v3.1 and dated EPSS records; 0 missing EPSS. Decision: `NO_PROVIDER_BENCHMARK`.

**External corpus gate:** PR Guard's public `evaluation/vulnerability-triage` directory exposes 80 same-intent preference pairs, but neither repository root nor the evaluation subtree has a LICENSE. No rows, snapshots or code were copied or executed. A single permission request to the author is pending in [FALSUM issue #113 comment](https://github.com/Iniwura/falsum/issues/113#issuecomment-7259780929). The separate qualified-critique request to Femtech-web remains unanswered. No repeat outreach has been sent.

**Score impact: none.** Preserve the fixed internal score at **78/100**: 19 technical, 17 coverage/originality, 13 measured improvement, 18 evidence/reproducibility, 11 ecosystem impact/adoption. No provider-response benchmark, false-acceptance/rejection estimate, independent developer reproduction, evaluation-material admission, ranking use or new adoption is established.


## Phase5E multi-cluster adapter replay — negative result (29 November 2026)

PR [#192](https://github.com/Iniwura/falsum/pull/192) and stacked draft [#193](https://github.com/Iniwura/falsum/pull/193) test the official `hybrid` adapter route on a frozen RealVuln v4.0.0 cohort: 26 human-authored Python repositories, 18 GitHub target owners, 679 manually reviewed source findings, and an explicit 18/4/4 repository split with no owner shared across train, validation and holdout.

The first full replay on exact head `0c615fd628b492ef547308e129b46ba5509b4b6f` produced 156 pairs (103 train, 34 validation, 19 holdout). The official MiniCheck dataset gate failed closed: the answer-only surface probe reached **66.7%**, above the pinned 65% maximum. The audit also reported duplicate prompts. Adapter training and holdout scoring were skipped. This is a dataset-quality failure, not an adapter result. The answers are FALSUM-generated, not human-authored/provider responses; labels are from one publisher; this corpus is not Anjoman-eligible.

The first run also exposed an evidence-path bug: the gate log copy ran after changing into the official kit directory while `EVIDENCE_DIR` was relative. The initial workflow correction used `runner.temp` in job-level `env`, which created runs without jobs. [Commit e7f5640](https://github.com/Iniwura/falsum/commit/e7f5640f510d2e5ee84ae64f2793e5b8eeb74b84) now exports the absolute runner-temp path from the first shell step, stages only aggregate evidence, and uploads the full evidence directory. Its exact-head workflow is [run 46301659693](https://github.com/Iniwura/falsum/actions/runs/46301659693); it passed cohort construction and reached the pinned official kit's Go validation, while final artifact and enforcement steps are pending.

No threshold was lowered, no holdout was tuned, and no accuracy or network improvement is claimed. Keep #192/#193 draft; do not merge the adapter candidate unless the official data, adapter and package gates all pass on the exact expected head.

### Current external blockers and next handoff

- VADER remains blocked by the frozen CSV/XLSX provenance mismatch documented in Phase5CA/CB; do not repair or reselect its 174-row cohort post hoc.
- The PR Guard 80-pair same-intent corpus remains excluded pending explicit license/permission; the single request in [FALSUM issue #113](https://github.com/Iniwura/falsum/issues/113) has no permission grant.
- No independent Solana developer reproduction has arrived. The ResQ full-lockfile replay remains owner-run, positive-only on its four known findings, and lacks negative controls.
- Next: complete the exact-head Phase5E evidence artifact, then prioritize a source-authenticated Solana application regression with an independent published advisory or a genuinely licensed same-intent response corpus. Do not expand the unrelated RealVuln scanner-ranking corpus for points.

**Internal score remains 78/100** under the fixed 19/20, 17/20, 13/20, 18/20, 11/20 rubric. Phase5E earns no points. Official Evaluators scoring remains separate; no organizer score has been assigned.

## Phase5E official catalogue / offline kit class drift audit — 29 November 2026

A source-pinned audit now compares the node-derived [bounties catalogue at `d0789fe`](https://github.com/telegraphprotocol/bounties/commit/d0789fe004372341bf53121e9468ee66bd8bd0b2) with the [latest adapter-kit commit `a2f02cd`](https://github.com/telegraphprotocol/telegraph-wasm-baseline/commit/a2f02cd52bff4e2969d5db01658806a2daa22cf5).

- 134 on-network families: catalogue classes 124 judgment, 4 hybrid, 6 deterministic.
- The kit lists 31 adapter families, including 20 hybrid.
- The kit's own comment defines its 31-family `judgmentOrHybrid` map as the adapter-carrying whitelist (11 judgment, 20 hybrid). Within that whitelist, 13 classes match the node-derived catalogue and 18 conflict. Another 97 current judgment/hybrid families are outside this adapter whitelist; their absence is not treated as a mismatch. Six deterministic families are also outside adapter scope.
- Both `SECURITY_REVIEW` and `VULNERABILITY_TRIAGE` are judgment in the node-derived catalogue but hybrid in the kit's offline compiled map. The child `SECURITY_REVIEW_GENERAL` is also judgment in the catalogue.
- The official bounties CONTRIBUTING guide says the catalogue is generated from the node and that its kind is the kind the network scores. The pinned kit's `ResolveClass` falls back to compiled maps when no DB class is loaded; the builder normally runs offline. A separate owner-run read-only [live node snapshot](https://github.com/Iniwura/falsum/actions/runs/46233242971) at 2026-11-29 06:23:27 UTC confirmed both `SECURITY_REVIEW_GENERAL` and `VULNERABILITY_TRIAGE_GENERAL` return judgment with complete schemas; this is not independent developer reproduction.

This is a versioned compatibility conflict, not a maintainer-confirmed bug. It supersedes the earlier Phase5E note that diagnosed only a local export-class misconfiguration. Keep [PR #192](https://github.com/Iniwura/falsum/pull/192) and [PR #193](https://github.com/Iniwura/falsum/pull/193) draft; do not build or register a Phase5E package until the class source is reconciled. The new [reproduction report](PHASE5E_CLASSIFICATION_DRIFT.md), [protocol](../data/phase5e-classification-drift-protocol.json), [audit script](../scripts/phase5e_audit_classification_drift.py), and [workflow](../.github/workflows/phase5e-catalog-kit-class-drift.yml) preserve the result.

**Score impact: none.** The adapter dataset gate and model-quality gate remain failed. No upstream write was possible because the connected Telegraph repositories are read-only. No package, registration, ranking, adoption or independent reproduction is claimed.

### Phase5DP — official adapter-kit class compatibility patch proposal (29 November 2026)

- [FALSUM PR #197](https://github.com/Iniwura/falsum/pull/197) merged as [b1488cf](https://github.com/Iniwura/falsum/commit/b1488cf2b6fc8ff7bce942d5073b493718ffc745). This merge records a reproducible proposal in FALSUM only; it is **not** an upstream Telegraph merge or maintainer acceptance.
- Pinned node-derived catalogue: `telegraphprotocol/bounties@d0789fe004372341bf53121e9468ee66bd8bd0b2`, 124 Judgment / 4 Hybrid / 6 deterministic on-network families.
- Pinned official adapter kit: `telegraphprotocol/telegraph-wasm-baseline@a2f02cd52bff4e2969d5db01658806a2daa22cf5`, current upstream `main` at the time of this audit. Its bounded adapter whitelist contains 31 families: 11 Judgment and 20 Hybrid.
- The exact source comparison found 18 class mismatches within that whitelist, all node-Judgment versus kit-Hybrid. The other 13 whitelist entries matched. Another 97 node Judgment/Hybrid families are outside this kit whitelist and are not counted as mismatches.
- Frozen patch SHA-256: `d5c8c1689c4219a4984cea0c212538a2fd4afaf6d7b87b2b755c8e086bfc7132`; patch Git blob SHA-1: `0530a32020ee309bf5b6ccffa0f95f92f664a37e`. Proposed post-patch map: 31 supported families, 29 Judgment, 2 Hybrid; both true Hybrid controls are preserved.
- [Exact PR-head workflow 46311427480](https://github.com/Iniwura/falsum/actions/runs/46311427480) ran on `85b8aa0bd121731ddae42c7918b48105682ae47e` before merge. All eight PR-triggered workflows passed. The dedicated Foundation job ran three protocol tests, authenticated the exact source commits/blob IDs, recomputed the complete 18-family roster, applied the patch to exactly three kit files, passed upstream Go tests for `pkg/scoring/catalog` and `pkg/adapterbuild`, and built `cmd/adapterbuild`.
- [Aggregate-only artifact 15330391263](https://github.com/Iniwura/falsum/actions/runs/46311427480/artifacts/15330391263), ZIP SHA-256 `f301c387a0864ae2dbd9b73cbfb0196c7de8d9158795a707c523fc63a754f401`.
- The connected GitHub integration has read-only permission on both Telegraph repositories (`push=false`). No upstream issue/PR or source write was possible. No package export, model-quality result, material acceptance, ranking improvement, independent developer reproduction or adoption is claimed. Vercel preview remains quota-limited; this does not affect the GitHub Actions result.

**Score impact: none.** Preserve the fixed internal score at **78/100**: 19/20 technical, 17/20 coverage/originality, 13/20 measured improvement, 18/20 evidence/reproducibility, 11/20 ecosystem impact/adoption. The patch is a compatibility proposal and reproducibility artifact, not measured improvement or external impact.

**Next handoff:** continue the licensed, source-disjoint same-Intent provider-response gate. The 80-pair PR Guard corpus remains excluded pending explicit permission; the one request is in [issue #113](https://github.com/Iniwura/falsum/issues/113#issuecomment-7259780929), with no response as of this update. Do not repeat outreach. No independent Solana developer reproduction has arrived through [issue #113](https://github.com/Iniwura/falsum/issues/113). The upstream class patch remains blocked by read-only Telegraph repository permissions; do not use another identity. Preserve the Phase5E dataset/model failures and all negative benchmark results. No demo below 90.



## 30 November 2026 evidence addendum

### Real Solana application compatibility

[PR #214](https://github.com/Iniwura/falsum/pull/214) merged at [main commit f95d6112](https://github.com/Iniwura/falsum/commit/f95d6112a71b9d38b3b1ba7ec2bce5ef465d63d7). Its [exact-head run 46404377625](https://github.com/Iniwura/falsum/actions/runs/46404377625) passed all nine PR workflows. The read-only Steady replay checked 115 current memo signatures, 115 first-version memo signatures, 84 settlement signatures and 84 settlement links, with zero signature/linkage failures. The published Solana transaction finalized at slot 475692597 and `meta.err === null`.

Limits: owner-run replay; one self-reported signer not independently anchored; does not prove the private miner response, repayment amount, health/debt change, FALSUM adoption, material admission or ranking use. **No score increase.**

### ResQ original-ID SBF runtime and acceptance-gate correction

Draft [PR #213](https://github.com/Iniwura/falsum/pull/213) contains the three build/runtime paths. Historical [run 46410001676](https://github.com/Iniwura/falsum/actions/runs/46410001676) passed 3/3 original-ID SBF ELF builds and 42 host / 42 SBF ProgramTest cases; all 31 expected upstream integration-test names were observed. [Phase5DZ artifact 15375452485](https://github.com/Iniwura/falsum/actions/runs/46410001676/artifacts/15375452485), ZIP SHA-256 `6d9bdf64f044637b49a71b6953060b3b89e0d519ea671e687569377ce2af02af`.

A subsequent code review found the acceptance parser counted expected names as observed without requiring each to be `ok`; extra unit tests could mask an ignored expected test. The parser now requires each of the 31 pinned tests exactly once as `ok`, no duplicates, and no ignored/failed tests. Regression cases cover ignored and duplicate expected tests. The same predicate gates Phase5DZ. [New exact-head run 46414246027](https://github.com/Iniwura/falsum/actions/runs/46414246027) on `0817128d2ad74b60ddec55710e861b244eb2d092` is **in progress**; focused tests passed, toolchain installation pending. The historical run is not the final strict-gate claim.

Independent source confirmation: [Agave v3.1.10 ProgramTest source](https://github.com/anza-xyz/agave/blob/v3.1.10/program-test/src/lib.rs), blob `d5d13977d5ef7faa844ed60e36da1edbc541f5e3`, sets BPF preference when `BPF_OUT_DIR` exists and selects the matching .so over a supplied native processor. Pinned ResQ test files use the same three program names as the compiled ELFs. Still no public-cluster deployment, original private-key proof, independent developer reproduction, maintainer adoption or security certification.

### AdversarialEval full-corpus scope audit

At upstream MIT-licensed commit `09f9fa4a584b513720b215731baf54187039ac10`, the public test has 40 AI-assisted, author-reviewed preference pairs and 40 raw adapter score rows. Dataset blob `e5b57e2b56c8a99026740d31d34087895718ccdf`; raw scores blob `d2d162855e3a3b188aca4cd8f8e9b702e06965e3`.

Only eight rows match FALSUM's frozen GHSA/package-advisory source-bound scope; the other 32 cover code-level or other security-review scenarios outside that narrow policy. The eight rows contain six distinct GHSAs, two repeated. The published adapter is 31/40 on its full corpus and 6/8 on the in-scope subset. The frozen matched comparison remains FALSUM source-bound 8/8, context-aware SemVer 7/8, verdict-only 6/8, published adapter 6/8. Do not inflate FALSUM's sample to 40. The FALSUM candidate model artifact was not retained; its separate model gate remains 1/8. No new inference was run. Private Anjoman overlap is unknown.

### Score and next action

The fixed internal score remains **78/100** (19 technical, 17 evaluation coverage/originality, 13 measured improvement, 18 evidence/reproducibility, 11 ecosystem impact/adoption). No point for owner-run compatibility, CI, or the scope audit. Official Evaluators scoring remains separate; the 27 November client-bundle extraction records 40/15/10/10/5/20 and a 28/40 measurement-validity minimum, with the common 70/100 overall floor. No organizer score is assigned.

Next: verify strict-gate run 46414246027; then add only a factual update to the existing [issue #113](https://github.com/Iniwura/falsum/issues/113), without repeating the existing requests. Independent Solana reproduction and a licensed, source-disjoint same-intent response/reference cohort remain the blockers. No demo below 90. Deadline: **1 December 2026, 23:59 UTC**.


### External Mission 10/14 thread audit — 30 November 2026

- Read-only review of [Mission 10 issue #198](https://github.com/telegraphprotocol/bounties/issues/198) shows the AdversarialEval author has published a 40-pair independent test and an 81-pair material submission. The 40-pair test is MIT-licensed at the pinned public repository commit; its 81 uploaded Anjoman material rows are a separate set and were not used. The published 40-pair corpus still has only eight GHSA/package-advisory rows in FALSUM's frozen scope.
- The same Mission 10 thread records other teams' independent app work and evaluator submissions. These are ecosystem context, not FALSUM adoption.
- [Mission 14 issue #202](https://github.com/telegraphprotocol/bounties/issues/202) records Steady's first mainnet rescue and Acceptor's use of Truvian checks. The transfer-verification node cited in those comments is Truvian node 8453, not FALSUM. FALSUM's [PR #214](https://github.com/Iniwura/falsum/pull/214) replays Steady's public transaction as a read-only compatibility fixture; it does not establish that Steady consumed FALSUM. Searches of both mission threads returned no FALSUM mentions.
- A single targeted clarification/reproduction comment was attempted in the existing Mission 10 thread, but the connected GitHub integration returned **403 Resource not accessible by integration**. No comment was posted. Do not bypass the read-only permission boundary or use another account. Use the existing FALSUM [issue #113](https://github.com/Iniwura/falsum/issues/113) for any later factual reproduction update after the strict SBF run completes; do not repeat the unanswered request.
- No adoption or score credit is assigned from other teams' work. FALSUM's 20/20 rows remain eligible only; the available public evidence does not prove their per-row active-snapshot membership or ranking use.


### RealVuln maintainer follow-up — 30 November 2026

The existing [issue #68](https://github.com/kolega-ai/Real-Vuln-Benchmark/issues/68) discussion now shows the maintainer's final confirmation: [PR #70](https://github.com/kolega-ai/Real-Vuln-Benchmark/pull/70) was deployed in RealVuln v4.0.0. The maintainer reports a full replay of 5,609 saved reports, 90 additional true positives and none lost at report level, identical assignments under reversed input order, independent solver verification, and unchanged overall leaderboard ranks. This confirms the upstream fix already credited in the 78-point baseline. The 90 recovered true positives belong to RealVuln's maintainer-authored matcher, not FALSUM; FALSUM's own 51-report candidate still tied the original published F3. No additional score point and no FALSUM adoption claim.


### Current official adapter-kit shift — 30 November 2026

- Latest upstream kit commit: [telegraph-wasm-baseline a2f02cd](https://github.com/telegraphprotocol/telegraph-wasm-baseline/commit/a2f02cd52bff4e2969d5db01658806a2daa22cf5), 28 November. The current workflow is MiniCheck-DeBERTa-v3-Large, pinned revision `2f2d01a54fa022a7ffadb76260e1ea8bc88c82bb`, 512 tokens, `lora-v2`, query/value LoRA and a two-class head. The released foundation is `minicheck-deberta-v3-large-512-v1`; ModernBERT and `lora-v1` packages are explicitly incompatible.
- The new trainer uses the node's tokenizer conformance vectors and fixes the old print-variable NameError in its current path by printing `deltapkg`. The ModernBERT tokenizer-byte mismatch is therefore superseded for the new path, but [issue #223](https://github.com/telegraphprotocol/bounties/issues/223) remains open with no maintainer response; do not call it closed or claim an upstream fix to the old path.
- The new official dataset gate refuses repeated negatives, a single negative reused above 2%, length shortcuts above 65%, held-out negative leakage above 10%, identical pairs above 1%, and answer-only surface probes above 65%. Its post-training gate requires at least 65% held-out pairwise accuracy and a 10-point margin over the longer-answer baseline.
- FALSUM's exact MiniCheck replay in [PR #193](https://github.com/Iniwura/falsum/pull/193), [run 46302205408](https://github.com/Iniwura/falsum/actions/runs/46302205408), failed closed on the 103-pair training split: answer-only surface probe 66.7% and `unique_prompts=false`. Training, foundation download, export and package validation were skipped. The 30 November synthetic symmetric-contrast work is development-only, not independent answers; the original failure remains.
- A second blocker remains: live node catalogue class for `SECURITY_REVIEW_GENERAL` is judgment, while the offline adapter kit's family whitelist classifies it as hybrid. No package export or registration until the sources agree and the authentic data/model gates pass. The old ModernBERT candidate artifact was not retained and cannot be reused as a MiniCheck `lora-v2` package.
- No score increase. No model training on the failed holdout, no threshold weakening, no synthetic-data relabeling, no package registration and no wallet action.
