# FALSUM pre-demo scorecard — 30 November 2026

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

**Live rules-page recheck — 29 November 2026.** The [official rules page](https://hackathon.telegraphprotocol.com/rules) confirms the 1 December 2026, 23:59 UTC deadline, the Evaluators contribution definition (adapter, evaluation material, or both), and the common Section 5 requirements: a working contribution, real Telegraph integration, repeatable results, safe handling, accurate claims, and the bounties-repository star. The fresh public text also exposes the 20-point growth split (5 each for content/education, ease of adoption, organic distribution, and community growth/activation), prohibits spam/fake accounts/false adoption/manufactured requests, and says Evaluator delivery ties favor proven measurement improvement or valuable new coverage before validity. The rendered view still defaults to Apps & Agents and does not independently expose the Evaluators-specific category weights. The 40/15/10/10/5/20 table above therefore remains grounded in the 27 November official client-bundle extraction and its pinned provenance note; that bundle was not independently re-fetched on 29 November. No organizer score is available.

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
- Exact patch: [phase5dp-telegraph-kit-judgment-class.patch](../patches/phase5dp-telegraph-kit-judgment-class.patch); protocol: [phase5dp-telegraph-kit-class-patch-protocol.json](../data/phase5dp-telegraph-kit-class-patch-protocol.json). Patch SHA-256: `d5c8c1689c4219a4984cea0c212538a2fd4afaf6d7b87b2b755c8e086bfc7132`; Git blob SHA-1: `0530a32020ee309bf5b6ccffa0f95f92f664a37e`. Proposed post-patch map: 31 supported families, 29 Judgment, 2 Hybrid; both true Hybrid controls are preserved.
- [Exact PR-head workflow 46311427480](https://github.com/Iniwura/falsum/actions/runs/46311427480) ran on `85b8aa0bd121731ddae42c7918b48105682ae47e` before merge. All eight PR-triggered workflows passed. The dedicated Foundation job ran three protocol tests, authenticated the exact source commits/blob IDs, recomputed the complete 18-family roster, applied the patch to exactly three kit files, passed upstream Go tests for `pkg/scoring/catalog` and `pkg/adapterbuild`, and built `cmd/adapterbuild`.
- [Aggregate-only artifact 15330391263](https://github.com/Iniwura/falsum/actions/runs/46311427480/artifacts/15330391263), ZIP SHA-256 `f301c387a0864ae2dbd9b73cbfb0196c7de8d9158795a707c523fc63a754f401`.
- The connected GitHub integration has read-only permission on both Telegraph repositories (`push=false`). No upstream issue/PR or source write was possible. No package export, model-quality result, material acceptance, ranking improvement, independent developer reproduction or adoption is claimed. Vercel preview remains quota-limited; this does not affect the GitHub Actions result.

**Score impact: none.** Preserve the fixed internal score at **78/100**: 19/20 technical, 17/20 coverage/originality, 13/20 measured improvement, 18/20 evidence/reproducibility, 11/20 ecosystem impact/adoption. The patch is a compatibility proposal and reproducibility artifact, not measured improvement or external impact.

**Next handoff:** continue the licensed, source-disjoint same-Intent provider-response gate. The 80-pair PR Guard corpus remains excluded pending explicit permission; the one request is in [issue #113](https://github.com/Iniwura/falsum/issues/113#issuecomment-7259780929), with no response as of this update. Do not repeat outreach. No independent Solana developer reproduction has arrived through [issue #113](https://github.com/Iniwura/falsum/issues/113). The upstream class patch remains blocked by read-only Telegraph repository permissions; do not use another identity. Preserve the Phase5E dataset/model failures and all negative benchmark results. No demo below 90.



### Phase5DQ — VulnRank CVSS parsed-projection replay (29 November 2026)

- [PR #200](https://github.com/Iniwura/falsum/pull/200) executes the pinned VulnRank parser, selector and Telegraph adapter at `eca43a1e4e260cd4a4bbb985b7606caaf97f6848` against the sanitized parsed CVSS projection preserved from Phase5DG.
- The 15-case cohort is reused, not a new blind holdout. Original NVD response bodies and metric order were not retained; the prior exact raw replay in [PR #184](https://github.com/Iniwura/falsum/pull/184) remains blocked by a re-fetch digest mismatch.
- [Exact-head Phase5DQ run 46316807740](https://github.com/Iniwura/falsum/actions/runs/46316807740) completed successfully. Result: 5/5 cases with an NVD-primary metric conform to the declared field; 10/10 cases without an NVD-primary metric emit a secondary/CNA value in `cvss_base_score`, while the adapter emits `cvss_is_nvd_primary=false`. Numeric selection is invariant under all retained metric permutations in 15/15 cases; source/type identity is ambiguous in 1/15.
- This is a source-pinned field-contract compatibility finding, not a claim that CNA scores are incorrect. The manifest describes `cvss_base_score` as NVD-primary but does not map the additive provenance flag. It is not a provider HTTP response, accuracy benchmark, blind holdout, Telegraph ranking result or adoption claim.
- [Reproduction report](PHASE5DQ_VULNRANK_PROJECTION_REPLAY.md). The connected VulnRank repository is read-only; no public upstream issue or patch was opened and no alternate identity was used.

**Score impact: none.** Preserve the fixed internal score at **78/100** (19/20 technical, 17/20 coverage/originality, 13/20 measured improvement, 18/20 evidence/reproducibility, 11/20 ecosystem impact/adoption). Official Evaluators scoring remains separate; no organizer score is assigned.

## Phase5DR — published external adapter baseline (29 November 2026)

- [PR #201](https://github.com/Iniwura/falsum/pull/201), exact verified head `1d866d1f95b32eb8c311ecea63c918b4067d52fe`; [detailed report](PHASE5DR_PUBLISHED_ADAPTER_BASELINE.md); [frozen protocol](../data/phase5dr-adversarialeval-published-adapter-protocol.json).
- The same eight Phase5CC/Phase5CD pairs (16 answers, six GHSA IDs) were compared across four methods. Verdict-only: 6/8 (75%, 87.5% answer coverage, 1 false acceptance, 1 false rejection, 1 abstained pair); context-aware SemVer: 7/8 (87.5%, 87.5% coverage, no false accepts/rejects, 1 abstained pair); FALSUM source-bound: 8/8 (100%, full coverage, no false accepts/rejects); published external adapter: 6/8 (75%, full coverage, 2 false accepts and 2 false rejects).
- FALSUM's bounded preference agreement is +25 percentage points over the published external adapter and +12.5 points over context-aware SemVer on this exact slice. The external model's inference was not rerun; its immutable raw-score arithmetic was reauthenticated. FALSUM's Phase5CD decisions were reused unchanged.
- [Exact-head workflow 46321983349](https://github.com/Iniwura/falsum/actions/runs/46321983349) passed; [aggregate artifact 15334123142](https://github.com/Iniwura/falsum/actions/runs/46321983349/artifacts/15334123142), ZIP digest `sha256:0abe4aa55c56d30e74c2cb27e337ea5e66cc3e994e0c5e10b1c04c51d4d02bb9`. All eight PR-triggered GitHub Actions workflows passed on the exact head. Vercel preview remained blocked by the free-tier daily deployment cap; no payment was made.
- The eight pairs are disjoint only from the frozen four-file public FALSUM inventory; private Anjoman overlap is UNKNOWN and this is not a blind holdout. The two authors used AI assistance and reviewed their preferences; no independent AppSec expert gold exists. This is a narrow package/version preference-agreement result, not generalized accuracy or a Telegraph ranking improvement.

**Score impact: none.** Preserve the fixed internal score at **78/100** (19/20 technical, 17/20 coverage/originality, 13/20 measured improvement, 18/20 evidence/reproducibility, 11/20 ecosystem impact/adoption). Official Evaluators scoring remains separate; no organizer score is assigned.

**Next handoff:** seek a larger licensed, same-intent, source-disjoint response/reference corpus and independent reproduction. The 80-pair PR Guard material remains excluded pending permission in [FALSUM issue #113](https://github.com/Iniwura/falsum/issues/113); do not repeat outreach. Keep the Phase5E dataset/model failures and all negative results visible. No demo below 90.



## Phase5DS — official MiniCheck tokenizer integration (30 November 2026)

- [FALSUM PR #202](https://github.com/Iniwura/falsum/pull/202), exact tested implementation head `34569af4f3c29a591efd9776246ec4db1312f68c); [reproduction report](PHASE5DS_OFFICIAL_MINICHECK_TOKENIZER_REPLAY.md); [frozen protocol](../data/phase5ds-minicheck-tokenizer-protocol.json).
- Pinned current official adapter kit `telegraphprotocol/telegraph-wasm-baseline@a2f02cd52bff4e2969d5db01658806a2daa22cf5`, trainer blob `dce5fadc86c7632d49590af3ef49d06d83312ca7`, checked-in vector blob `aef7fd44670cb004eea7084b65ea56cabbf410dc`, and official generator blob `60a57f085b667e31ac862b4d37fb770946b39945`.
- [Exact-head workflow 46331885080](https://github.com/Iniwura/falsum/actions/runs/46331885080): Python 3.11, 3.12 and 3.13 all passed.
- Each runtime passed the official trainer `check_tokenizer` on 3,040 checked-in vectors and 3,040 generated Foundation-tokenizer vectors, with zero mismatches. The generated set is 3,000 seeded random strings plus 40 fixed/long normalization, Unicode, special-token and truncation probes.
- The pinned Hugging Face model tokenizer and released Foundation tokenizer are byte-identical: SHA-256 `8bfb874b90f3b3ea9481289bf351eef77462f0935f526ea107f53789708cc5d4`. The release checksum file and `foundation.json` tokenizer digest also verified.
- Aggregate artifacts: [Python 3.11](https://github.com/Iniwura/falsum/actions/runs/46331885080/artifacts/15338426861), [Python 3.12](https://github.com/Iniwura/falsum/actions/runs/46331885080/artifacts/15338905022), [Python 3.13](https://github.com/Iniwura/falsum/actions/runs/46331885080/artifacts/15338575760). Each artifact contains only the aggregate report.
- The historical ModernBERT issue [bounties #223](https://github.com/telegraphprotocol/bounties/issues/223) targets kit commit `1ed063e`; current kit main explicitly migrates to MiniCheck and marks ModernBERT/`lora-v1` incompatible. This is a current-path compatibility result, not a claim that the historical issue was closed or fixed upstream.

This validates the current official tokenizer path over the finite checked-in and generated vectors. It does not prove universal tokenization equivalence, security-answer quality, blind-holdout accuracy, material admission, ranking improvement, independent reproduction or adoption. The CI is owner-run. No training, inference, package export, registration, paid call, wallet/signature action, external write or official submission occurred.

**Score impact: none.** Preserve the fixed internal score at **78/100** (19/20 technical, 17/20 coverage/originality, 13/20 measured improvement, 18/20 evidence/reproducibility, 11/20 ecosystem impact/adoption). Official Evaluators scoring remains separate; no organizer score is assigned.

**Next handoff:** stop expanding tokenizer diagnostics. Return to the higher-value gates: obtain a licensed, source-disjoint, same-Intent provider-response/reference cohort; establish real Telegraph evaluation-material admission and actual scoring use; and pursue safe independent Solana application reproduction. The PR Guard 80-pair corpus remains excluded pending permission in [issue #113](https://github.com/Iniwura/falsum/issues/113); do not repeat outreach. Preserve all negative model and benchmark results.


## 30 November execution checkpoint — real Solana integrations and official contract

### Phase5DX — Steady public Solana application replay

- [PR #214](https://github.com/Iniwura/falsum/pull/214) merged to main as [f95d611](https://github.com/Iniwura/falsum/commit/f95d6112a71b9d38b3b1ba7ec2bce5ef465d63d7).
- [Post-merge main replay](https://github.com/Iniwura/falsum/actions/runs/46405039474) passed on the merge commit. [Sanitized artifact](https://github.com/Iniwura/falsum/actions/runs/46405039474/artifacts/15370069326).
- Read-only discovery used only same-origin Next.js static assets from Steady's public proof page; it selected one steady-api-production-df2c081e.up.railway.app host and /ledger route. The initial guessed frontend path returned HTTP 404 and was retained as a negative result.
- Live ledger: 115 entries; 115/115 current memo signatures; 115/115 first-version memo signatures; 84/84 settlement signatures and links; zero signature or linkage failures.
- One distinct self-reported signer, not independently anchored. Application-reported scores were 75/84 Steady hits and 84/84 Frontier hits; neither is independent ground truth.
- The published transaction was present at finalized Solana slot 475692597 with exact signature and meta.err === null. The replay does not independently establish repayment amount or health/debt changes.
- This is an owner-run compatibility replay against a real external Solana app. It is not independent developer reproduction, adoption, FALSUM accuracy, official material admission or ranking improvement.

### Phase5DX/DY/DZ — ResQ source/build/runtime integration

- [PR #213](https://github.com/Iniwura/falsum/pull/213) remains draft. Latest code head: b5fc727b57fc5c602b25fe50190d9190b2a80bc1; exact-head workflow [46409053083](https://github.com/Iniwura/falsum/actions/runs/46409053083) is running. Focused safety/classification tests and native dependency installation passed; pinned Rust/Solana/Anchor CLI installation was in progress at last check.
- The preceding exact-head run [46405704232](https://github.com/Iniwura/falsum/actions/runs/46405704232) produced 3/3 SBF ELF binaries under Phase5DX and passed Phase5DY host-side ProgramTest (42 passed, 0 failed, 0 ignored; all 31 pinned upstream integration tests observed). Its Phase5DZ build also produced 3/3 binaries using original declared IDs, but Anchor RC4 generated three disposable keypair files and the initial fail-closed gate rejected them. Phase5DZ SBF runtime did not run on that attempt.
- Corrective Phase5DZ handling now validates exactly the three expected generated keypair files as 64-byte Solana keypairs, derives their public keys with solana-keygen, rejects any public key matching any of the three original program IDs, deletes the disposable files and verifies no keypair files remain before SBF runtime. Unit tests cover cleanup and rejection of a key matching an original ID. The retry is pending; no Phase5DZ runtime pass is yet claimed.
- No original ResQ deployment key is supplied or proven. No deploy, RPC request, transaction or signature is performed. Even a passing SBF ProgramTest run would be local execution, not public-cluster deployment or security certification. Vercel preview remains rate-limited by the free-tier build cap; no upgrade/payment was attempted.

### Agent evidence heartbeat and reusable CI consumer — 30 November

[PR #212](https://github.com/Iniwura/falsum/pull/212) passed all 13 PR workflows at head 9af3cc4497a8921dd0152e2408a89a0d7d355971. The offline contract passed on Python 3.11/3.12/3.13; first-party and remote caller composite-action consumers passed; pinned Hermes component and OpenClaw shared-parser compatibility checks passed. This verifies a bounded offline evidence gate and reusable CI interface with constructed controls. It does not verify full agent runtime, actual heartbeat scheduling, fresh paid intelligence, provider receipt custody, freshness, external developer consumption or commercial mission completion. **Score impact: none.**

### Official Evaluator contract recheck — 30 November

The official [Evaluator Adapter guide](https://anjoman.ai/docs/scoring/build-a-scoring-module) was updated 28 November. The current protocol is a lora-v2 safetensors delta on the shared MiniCheck-DeBERTa-v3-Large Foundation Model, not a full model or an executable scorer. The node sandbox has no network or filesystem access and requires deterministic same-input outputs.

The official hidden competition uses the same 30 preference pairs for candidate and incumbent. A replacement must reach at least 70% and beat the incumbent by at least 2 percentage points; a family adapter also needs at least 60% on each child with 10 or more scored pairs. A round waits for at least 10 scored pairs. [Official thresholds and scoring protocol](https://anjoman.ai/docs/scoring/build-a-scoring-module#stage-2-for-model-adapters-competition-on-the-hidden-evaluation-pool).

The official [evaluation-material guide](https://anjoman.ai/docs/scoring/contribute-evaluation-data) requires at least five contributors before judgment questions are used. Only rows in a frozen eligible snapshot are used. Rows marked llm, synthetic, generated or model are unverified regardless of URL. A row-level eligible count does not prove that a 5-contributor snapshot has been frozen or that FALSUM's rows are in it.

The current FALSUM draft gate remains negative: six training pairs, zero independent reviews, 16.7% reuse of the most common rejected answer, and an official kit --check-data failure. The eight-pair Phase5DR comparison is not the official 30-pair hidden round and is not a blind holdout. The official live pool endpoints were inaccessible to the available web reader in this run; no current snapshot membership is claimed.

### External review and material blockers

- The Steady reproduction request was prepared for the existing [Mission 14 discussion](https://github.com/telegraphprotocol/bounties/issues/202#issuecomment-7273098533), but the connected GitHub integration returned 403 Resource not accessible by integration when attempting to comment. No comment was posted and no alternate identity was used.
- The 80-pair PR Guard corpus remains excluded pending explicit permission in [FALSUM issue #113](https://github.com/Iniwura/falsum/issues/113). The Truvian repository has no root license, so its evaluator data was not reused.
- No independent outside reproduction, qualified critique, verified per-row frozen-snapshot membership, or resulting network scoring use has been established.

**Internal score impact: none.** Keep the fixed internal score at **78/100** (19/20 technical, 17/20 coverage/originality, 13/20 measured improvement, 18/20 evidence/reproducibility, 11/20 ecosystem impact/adoption). These real app integrations are useful compatibility evidence, but they do not measure evaluator accuracy or establish adoption. Official scoring remains separate; no organizer score is assigned.

**Next handoff:** PR #213 is merged at `74d4daeb4fb32541f1078970222511702d4162df`; its corrected original-ID SBF build and 42-test ProgramTest run passed on exact head `a1a5b2691d4757df424bdb0b877816464b63d0c1`. The source-pinned answer-claim utility merged through [PR #219](https://github.com/Iniwura/falsum/pull/219) as commit [`7cdb425`](https://github.com/Iniwura/falsum/commit/7cdb42558ac6c684a6f27e2ec8a0e2cc9f9a1c10). Its exact code head `7c52b3ac71e937acba7901639addbec90ed5e382` passed all 28/28 PR-triggered workflows, including the dedicated pinned replay and Python 3.11/3.12/3.13 Foundation checks. The Vercel preview remains separately rate-limited. A single ResQ compatibility report is open at [resq-software/programs#105](https://github.com/resq-software/programs/issues/105); no maintainer response or adoption yet. The score gap remains 12 points. Highest-value unresolved gates remain a licensed, independently authored, same-Intent corpus with at least five contributors and at least 10 usable pairs for a 30-pair official round, verified active-snapshot membership, and independent outside reproduction. Do not create synthetic labels to fill the gap. No demo below 90. Official deadline remains 1 December 2026, 23:59 UTC.

## 30 November 2026 — ResQ SBF runtime result, outside critique, and official-rule recheck

### Phase5DZ source-ID safety correction and merge

The final diff review of [PR #213](https://github.com/Iniwura/falsum/pull/213) found and corrected an extra trailing `1` in the Airspace program-ID safety constant. The corrected runner now passes the three original IDs parsed from the pinned ResQ source directly into keypair validation, rejects incomplete/duplicate mappings, and records the audited IDs. This corrected exact head is `a1a5b2691d4757df424bdb0b877816464b63d0c1`.

[Exact-head run 46418403208](https://github.com/Iniwura/falsum/actions/runs/46418403208) passed all 24 GitHub Actions check runs. PR #213 is merged as [74d4daeb4fb32541f1078970222511702d4162df](https://github.com/Iniwura/falsum/commit/74d4daeb4fb32541f1078970222511702d4162df).

- Phase5DX normal-key Anchor build: 3/3 disposable-identity SBF ELF outputs.
  - [Artifact 15379871461](https://github.com/Iniwura/falsum/actions/runs/46418403208/artifacts/15379871461), SHA-256 `4b48ebe578f1d1af17a30fb51cfce08369ad237e64306baeea47b9ce8b5f220b`.
- Phase5DY host ProgramTest: 42 passed, 0 failed, 0 ignored; all 31 expected upstream integration test names passed exactly once.
  - [Artifact 15379691548](https://github.com/Iniwura/falsum/actions/runs/46418403208/artifacts/15379691548), SHA-256 `cd2d6762c712852cbba9824e377e9c21de0c30e72581d8903e4fbadebea73046`.
- Phase5DZ original-declared-ID SBF build and BPF-backed ProgramTest: 3/3 SBF ELF outputs and the same 42/0/0 runtime result, including all 31 expected integration tests exactly once. Three generated disposable keypairs were checked against all audited original IDs, deleted, and absence rechecked before runtime. Rust source and Cargo.lock remained unchanged.
  - [Artifact 15380011125](https://github.com/Iniwura/falsum/actions/runs/46418403208/artifacts/15380011125), SHA-256 `7e74af3e504e2e4dea39fb1d6e699d0e3204d13465fc36abb77ff994506acd4e`.

The separate Vercel preview status failed because the account hit its build-rate limit. This is not a failing source/test check; no paid upgrade or retry was attempted. No deployment, public-cluster transaction, wallet action or signature occurred. This remains an owner-run local compatibility result, not independent reproduction, deployment proof, security certification or ResQ adoption.

### External compatibility report

One concise reproducibility report was posted to [resq-software/programs#105](https://github.com/resq-software/programs/issues/105), because the upstream README describes runtime tests as a separate harness. It records the pinned source/toolchain, original-ID SBF build and local ProgramTest result. No maintainer response has arrived. This is a report, not adoption or an independent rerun; no repeat outreach is planned.

### Phase5Feedback — outside version-boundary critique

[Femtech-web's public comment on FALSUM issue #113](https://github.com/Iniwura/falsum/issues/113#issuecomment-7278465789) supplied one same-Intent axios boundary case: 1.7.2 affected, 1.7.4 first fixed, with unresolved advisory IDs required to fail closed. We replied once with [PR #219](https://github.com/Iniwura/falsum/pull/219), based on the post-ResQ main head; it has since merged.

PR #219 adds a conservative clause-scoped version-claim parser, a local `check-osv-claims` command, unknown/malformed advisory citation checks, 404 fail-closed tests, and a pinned replay against GitHub Advisory Database commit `dc024b3843e6864e571cf0f9646f51f38412128c` and exact blob `d21434ab3b4a28a3bd6a76c0dcd0f5b6440d2291`. A code review found that common English contractions such as “isn't affected” were not recognized as negation and could be misclassified as an affirmative status; the parser now treats ASCII and curly-apostrophe contractions (`isn't`, `wasn’t`, `doesn't`, `can't`, etc.) as ambiguous. Added regressions cover negative forms alongside the existing range, conflict, shared-predicate and advisory-identity cases. The superseded divergent draft PR #218 is closed.

- Previous exact head `001d101ab5fcffb8afc7e425669b3940fd85aa36`: 28/28 PR-triggered workflows passed in [run 46440045718](https://github.com/Iniwura/falsum/actions/runs/46440045718).
- Hardened current head `7c52b3ac71e937acba7901639addbec90ed5e382`: dedicated pinned replay [run 46450523230](https://github.com/Iniwura/falsum/actions/runs/46450523230) passed 16 parser tests, 3 CLI tests, exact advisory commit/blob verification, the 1.7.2 affected / 1.7.4 unaffected result, and unresolved-ID negative controls. Aggregate artifact [15394565951](https://github.com/Iniwura/falsum/actions/runs/46450523230/artifacts/15394565951), SHA-256 `e6feb7e0ab806adb12e577c017472905a9e323923f5bb482216b9783bb1f76fd`.
- Final hardened head `7c52b3ac71e937acba7901639addbec90ed5e382`: all 28/28 PR-triggered GitHub Actions workflows completed successfully, zero failures. The dedicated pinned replay [46450523230](https://github.com/Iniwura/falsum/actions/runs/46450523230) passed 16 parser tests and 3 CLI tests; Foundation Python 3.11/3.12/3.13, Windows LF, Playwright/accessibility, public-evidence reviewer replay and all other PR workflows also passed. PR #219 merged as [`7cdb425`](https://github.com/Iniwura/falsum/commit/7cdb42558ac6c684a6f27e2ec8a0e2cc9f9a1c10). The separate Vercel preview status remains failed due the free-tier build-rate limit; no paid upgrade, deployment or account change was attempted.

This is one developer-supplied counterexample, not an independent expert gold set, blind holdout, provider benchmark, accuracy estimate, material admission or ranking improvement. The contributor has not reviewed the new implementation. No score change is assigned.

### Official Evaluators requirements — separate from internal score

The live [Season II rules](https://hackathon.telegraphprotocol.com/rules) confirm the general 70/100 competition floor and the Evaluators delivery order: distinct commercial missions, distinct H2 app workflows enabled/unblocked/improved, independently verified missing mission-critical Intent needs, then combined technical quality. Evaluators ties favor proven measurement improvement or valuable new coverage, then validity. Mission impact requires an independent rerun, accepted integration test or repeatable mission-specific test.

The Evaluators-specific numeric rubric is preserved in the [pinned official client-bundle extraction](H2_EVALUATORS_RUBRIC_2026-11-27.md): 40 technical quality (minimum 28/40), 15 commercial viability, 10 independent adoption and retention, 10 Telegraph integration/usage quality, 5 reproducibility/demo/proof, and 20 organic growth/education/developer activation. Its source bundle URL, byte length and SHA-256 are recorded in that file. The live rules page text fetched on 30 November renders the Apps & Agents tab by default; it does not independently re-render the Evaluators tab in this reader. Treat the 40/15/10/10/5/20 breakdown as the pinned 27 November official bundle extraction, not a newly fetched bundle. No organizer score is assigned.

The current [Evaluator Adapter guide](https://anjoman.ai/docs/scoring/build-a-scoring-module#stage-2-for-model-adapters-competition-on-the-hidden-evaluation-pool), updated 28 November, says candidate and incumbent are scored on the same 30 hidden pairs; a replacement needs at least 70% and a 2-percentage-point margin over the incumbent, with at least 10 scored pairs. Family adapters also need at least 60% on each child with at least 10 scored pairs. If there is no incumbent, 70% is the first-canonical floor. The [evaluation-material guide](https://anjoman.ai/docs/scoring/contribute-evaluation-data) requires material from at least five contributors before judgment questions are used; only eligible rows in a frozen active snapshot are used.

FALSUM still has six training pairs, zero independent reviews, no verified active-snapshot row membership, and no registered candidate. No official material admission, adapter registration or ranking improvement is claimed.

### Internal score and next action

**Internal score remains 78/100** under the unchanged user rubric:

| Criterion | Score |
|---|---:|
| Technical quality | 19/20 |
| Evaluation coverage / originality | 17/20 |
| Measured improvement | 13/20 |
| Evidence / reproducibility | 18/20 |
| Ecosystem impact / adoption | 11/20 |
| **Total** | **78/100** |

No points are awarded for owner-run SBF/CI, a single external critique, or an unadopted compatibility report. Official criteria are not substituted for the internal rubric; the official 70-point floor is not the user's 90-point pre-demo target.

**Next actionable handoff:**
1. PR #219 is merged after exact-head diff review and 28/28 passing workflows. Do not expand this parser from one counterexample or present the replay as accuracy; prioritize the licensed source-disjoint same-Intent evidence gate.
2. Wait for the single invited critique on issue #113 and the single ResQ report #105. Do not repeat outreach.
3. Prioritize licensed, source-disjoint same-Intent provider responses with independent references and at least five contributors; verify actual eligible/active snapshot membership before claiming material impact.
4. Seek independent Solana developer reproduction and actual Telegraph mission/evaluation use. The ResQ local harness is not adoption.
5. Keep all negative benchmark results visible. No demo below 90. No official submission, public demo publication, paid calls, wallet/signature actions or external account-setting changes.

The official deadline remains **1 December 2026, 23:59 UTC**. If the internal score remains below 90 then, stop hackathon-specific work unless new permission is given.


## 30 November 2026 — full regression batch and measurement corrections

The score remains **78/100** under the fixed internal rubric (19/20 technical, 17/20 evaluation coverage/originality, 13/20 measured improvement, 18/20 evidence/reproducibility, 11/20 ecosystem impact/adoption). The owner-set demo gate remains 90/100. Official organizer score remains unknown. The following evidence is recorded without awarding points for owner-run CI, packaging, compatibility, synthetic controls or non-human labels.

### Exact-head suite and parser correction

- Triggering commit: `001d101ab5fcffb8afc7e425669b3940fd85aa36`, PR #219.
- All 28/28 PR-triggered workflows completed successfully; zero workflow failures.
- The Phase5Feedback exact-head workflow [46440046199](https://github.com/Iniwura/falsum/actions/runs/46440046199) passed parser/CLI regression tests and the pinned Axios advisory replay. Aggregate artifact [15389312421](https://github.com/Iniwura/falsum/actions/runs/46440046199/artifacts/15389312421), SHA-256 `2bbb9109254ae1972106afeba8d122b0d005b370f6484b9b5d067949df408f20`. Three new tests cover recommended-upgrade context in either clause order and a version outside an affected range; the original Axios boundary and shared-predicate tests remain.
- Foundation Python 3.11/3.12/3.13 tests, Phase5CO ingestion, and Phase5DP local patch validation passed on the same head. The wider suite includes source-disjointness, holdout, public-provider, Telegraph and Windows line-ending checks; completion status is recorded in the progress ledger.
- Vercel preview failures are separate free-tier build-rate limits. No deployment or paid upgrade occurred.

### Version applicability and public-provider measurements

- **Phase5BN corrected 24-case holdout:** 12 applicable / 12 inapplicable across six package families and npm/PyPI. Reference labels were frozen before candidate execution; package versions were verified from pinned registry metadata; label leakage was not detected. FALSUM matched 22/24 (11 applicable, 11 inapplicable) and abstained on two cases; the external resolver matched 24/24. The two FALSUM misses were abstentions on PyPI `setuptools@0.6c11` and `pymongo@0.1pre`. This is bounded version-applicability evidence, not human AppSec gold or a model-accuracy claim. FALSUM did not beat the resolver.
- **Phase5BJ fresh public-provider holdout:** 66 reported references across two public captures; 27 source-applicable, 39 unknown/insufficient, 0 inapplicable. FALSUM and the exact-target interval baseline had zero disagreements. The second capture contained no references. No negative applicability cases were present, so this does not establish specificity or general accuracy.
- **Phase5BP public answer-quality audit:** six archived public-provider cases; 18/24 static quality checks passed; two actions were block/remediate and four hold for review. Three free-text and three structured surfaces. This is a bounded static-pattern audit, not human security truth, a blind holdout or a provider ranking result.
- **Phase5BI reviewed-reference scorecard:** on a fixed 12-reference historical roster, baseline displayed two known inapplicable references (2/12); FALSUM displayed only the 10 reviewed applicable references (0/10 known false positives), suppressing two. This is a bounded 100% reduction in known false positives on that small roster, not general advisory recall, model accuracy or independent expert gold.
- **Phase5Z original Miner reference filter:** three external public Miner captures, 12 original references, 10 reviewed applicable references displayed and two inapplicable references suppressed; one distinct advisory/version false-positive condition was identified. No independent Miner ownership, paid settlement, external adoption, full recall or network-ranking improvement was proved.
- **Phase5T application consumption:** 26 application decisions; 8 source-witnessed narrow facts allowed and 18 known off-target/unsupported claims denied. The 26 cases mix 24 constructed conditions with two original external paid captures. FALSUM made zero paid Telegraph calls; the original receipts were not cryptographically authenticated; there are zero certified independent gold labels and no new project-disjoint security cases.
- **Phase5Q paid-response relevance diagnostic:** three original public captures; one true canonical SECURITY_REVIEW_GENERAL capture and two non-comparable/off-target captures. A naive HTTP-200 policy would accept an off-target capture; FALSUM rejected it. No same-intent multi-Miner ranking comparison, cryptographically verified node receipts, paid request by FALSUM or accuracy baseline exists.

### Source, adapter and model diagnostics

- **Phase5DP local official-kit class patch:** all 18 class mismatches within the pinned 31-family adapter whitelist were addressed in a local patch proposal; the whitelist remains 31, with 29 Judgment and two Hybrid families, and zero remaining mismatches inside that whitelist. Ninety-seven other on-network Judgment/Hybrid families remain outside the adapter whitelist. Local patch and official resolver tests passed; no upstream write, maintainer acceptance, package export, registration, adoption or score increase.
- **Phase5DG CVE source audit:** 15 CVE records authenticated; 11 KEV and four non-KEV controls. NVD-primary CVSS v3.1 coverage was 1/11 KEV and 4/4 non-KEV (5/15 total); 10 cases had alternative CVSS but no NVD-primary score, and one source-score disagreement was observed. No Telegraph /ask, paid provider benchmark or inference occurred.
- **Phase5CO IronBee ingestion:** MIT-licensed source corpus from seven candidate runs and five source repositories; 46 candidate findings, six security-category candidates and 11 security gold comments. Panel matching was 9/11; category-only gold coverage 6/11 (five unmatched), with five true-positive and one false-positive category-only candidate. Source-disjointness proof is incomplete and FALSUM accuracy was not evaluated.
- **Phase5P real published Qwen 0.5B diagnostic:** 12 prompts; 4/12 matched researcher-derived public references (macro-class recall 0.333); zero of eight source-present questions matched; four of four source-omitted controls correctly abstained. This is researcher-operated inference, not independent adoption or expert gold.
- **Phase5S Qwen 0.5B small-model diagnostic:** 24 authenticated source prompts; 8/24 matched public researcher references (macro-class recall 0.333), with zero matches on 16 source-present questions and eight of eight correct source-omitted abstentions. The disclosed source-blind constant baseline matched 16/24. The larger Qwen2.5-1.5B original published model also returned ABSTAIN for all 24 prompts: 0/16 source-present matches, 8/8 source-omitted abstentions correct, macro-class recall 0.333, zero source/position reversals. Artifact [15389982592](https://github.com/Iniwura/falsum/actions/runs/46440045718/artifacts/15389982592), SHA-256 `921d4fe8fa27fada670ce4196433fa77621d22e475a6e40883c2ab36bfecf936`. The Qwen2.5-0.5B model had the same all-abstain behavior, artifact [15388364263](https://github.com/Iniwura/falsum/actions/runs/46440045718/artifacts/15388364263), SHA-256 `f86df1015f15c9b9415f25d4aed892ebb91c8386fd9088eb932f34eeece87d78`. Both models failed to demonstrate source-sensitive capability; the disclosed source-blind constant-code-choice-plus-no-source-abstain baseline matched 16/24.
- **Phase5K legacy score falsification:** the historical 80/80 score is invalid as model accuracy because a deterministic source-blind baseline reconstructed all 80 labels from public fields. A new balanced 30-question open-book challenge has a disclosed synthetic source-blind baseline of 22/30 and always-abstain baseline of 10/30, with three of five full source-sensitive parent/fix reversals. It is public and author-constructed, not a blind model benchmark or expert gold.
- **Phase5U new source corpus:** four new public projects, four historical fix families, eight original source Git blobs and eight upstream test Git blobs authenticated. A 24-question source-present/source-omitted challenge was created; no upstream tests were executed, no candidate inference was run and no independent AppSec gold exists.
- **Phase5C / Phase4U typed source witnesses:** five-source witness controls passed 40/40 constructed cases; Phase4U passed 32/32 constructed fixtures. Seven caller-supplied expectations were separately handled as unverified. These deterministic claim gates are not model scores, natural-language security review or human gold.
- **Phase5M source-context interface:** three public researcher-constructed questions from one upstream parent/fix pair; no candidate model scores, no expert gold and no statistically valid accuracy estimate.
- **Phase5F open-book source-test challenge:** 80 public source-derived questions. The always-abstain control has 60/80 raw matches (75%) but only 0.333 macro-class recall, demonstrating why raw accuracy is misleading on the 60/10/10 class distribution. This is not blind or independently adjudicated.
- **Phase5AG independent-reviewer replay:** authenticated public-source replay completed, but coverage remains incomplete, independent expert AppSec gold remains zero, no new independent developer adoption was proved, and no security clearance was granted.

### Score decision

No score change. The new 24-case holdout shows FALSUM below the external resolver; the fresh-provider set has no inapplicable negatives; the public-provider quality audit is static and not human gold; the model diagnostics remain weak; the class patch is local only; and the source/Telegraph diagnostics do not establish live paid execution, independent adoption, registered evaluator status or network ranking improvement. Preserve the failed and negative results. No demo, H2 submission, external publication, deployment, paid action, wallet/signature action or official submission is claimed.


## Phase5DR — published adapter baseline comparison (30 November 2026)

- Exact-head scorecard workflow [46441739118](https://github.com/Iniwura/falsum/actions/runs/46441739118) passed on the updated scorecard branch; the Foundation, Phase5DG, Phase5DO, Telegraph diagnostic, Playwright/accessibility and counterfactual workflows also passed (7/7 PR-triggered workflows).
- Aggregate artifact [15387529609](https://github.com/Iniwura/falsum/actions/runs/46441739118/artifacts/15387529609), SHA-256 `f7ff47ed606f108e90f5ba4c0bf2bd1746244be711a78d4c25053a850380d36d`, was downloaded and inspected.
- On the same eight candidate preference pairs, FALSUM source-bound decisions matched 8/8; the published external adapter matched 6/8; the observed pairwise agreement delta is +25 percentage points. Context-aware SemVer matched 7/8 with one abstention; verdict-only matched 6/8 with one abstention. FALSUM had zero false acceptances and zero false rejections on this fixed sample.
- The comparison is bounded and not blind: eight pairs, six distinct GHSA identifiers with two repeated, author-reviewed AI-assisted preferences, no independent human AppSec gold, private Anjoman overlap unknown, and FALSUM decisions reused unchanged from Phase5CD. The published external adapter's inference was not independently reproduced; only immutable score arithmetic and row joins were reauthenticated. This is preference agreement on a package/version applicability slice, not vulnerability recall, exploitability, production safety, general accuracy, adoption or ranking impact.
- **Score impact: none.** The observed +25pp delta is a small, non-blind preference-agreement comparison with no independent gold or reproduced baseline inference. Preserve 78/100.


## Phase5S final result — two published models fail source-sensitive challenge

- The exact Phase5S run [46440045718](https://github.com/Iniwura/falsum/actions/runs/46440045718) completed successfully; the full PR #219 suite is **28/28 passed, zero failures**.
- Qwen2.5-0.5B and Qwen2.5-1.5B each performed 24 actual greedy CPU inference passes on the same 24 authenticated source prompts. Both returned `ABSTAIN` for every prompt: 0/16 source-present matches, 8/8 source-omitted abstentions correct, macro-class recall 0.333 and zero correct source/position reversals.
- The disclosed source-blind constant-code-choice-plus-no-source-abstain baseline matched 16/24; always-abstain matched 8/24. No model training or prompt tuning was performed. The models did not demonstrate source-sensitive security-review capability.
- Aggregate artifacts: Qwen2.5-0.5B [15388364263](https://github.com/Iniwura/falsum/actions/runs/46440045718/artifacts/15388364263), SHA-256 `f86df1015f15c9b9415f25d4aed892ebb91c8386fd9088eb932f34eeece87d78`; Qwen2.5-1.5B [15389982592](https://github.com/Iniwura/falsum/actions/runs/46440045718/artifacts/15389982592), SHA-256 `921d4fe8fa27fada670ce4196433fa77621d22e475a6e40883c2ab36bfecf936`.
- **Score impact: none.** Researcher-operated inference, public researcher references, zero independent AppSec gold, no adoption and no registered evaluator. Preserve the negative result and do not expand model sizes without a new source-grounded hypothesis and independent labels.


## 30 November 2026 — official SECURITY_REVIEW class contract and demand context

- Pinned current official docs commit [`521aed4c`](https://github.com/telegraphprotocol/telegraph-docs/commit/521aed4c701aa6e54683249cc33a4ecb27e1ca5c) explicitly lists `SECURITY_REVIEW` as a Judgment prefix, states that child intents inherit their family class, and says the class from the live intent-detail endpoint is the class used to test an adapter.
- The pinned node-derived catalogue and the prior owner-run live node observation both say `SECURITY_REVIEW_GENERAL=judgment`; the pinned offline kit still compiles `SECURITY_REVIEW=hybrid`. See [the source-pinned class-contract report](PHASE5E_OFFICIAL_DOCS_CLASS_CONTRACT_2026-11-30.md). Do not build or register the hybrid package until Telegraph reconciles the mismatch.
- A recent search-indexed [Explore Intent catalogue result](https://anjoman.ai/dashboard/explore/intents) showed 91 `SECURITY_REVIEW_GENERAL` requests over 30 days and $0.91 estimated earnings. Its crawl was roughly three days before this 30 November run, so it is not a live snapshot. The dashboard defines earnings as successful requests × miner minimum price, not verified buyer-funded revenue. This is stale demand context only, not current network metrics, FALSUM usage, adoption, ranking improvement or contributor material use.
- The fresh source-pinned docs/catalogue/kit audit and read-only live-node GET is in [workflow `phase5e-official-docs-class-contract`](../.github/workflows/phase5e-official-docs-class-contract.yml). Exact-head [workflow 46512778746](https://github.com/Iniwura/falsum/actions/runs/46512778746) passed 12/12 on head `0eb3ef5f2f1f670b03b5330b12f0c5871a964666`; [aggregate artifact 15422198909](https://github.com/Iniwura/falsum/actions/runs/46512778746/artifacts/15422198909) confirms docs/catalogue/live node `judgment` versus offline kit `hybrid`. This is a reproduced blocker, not a resolved registration path.
- **Score impact: none.** Preserve the fixed internal score at 78/100 (19/20 technical, 17/20 coverage/originality, 13/20 measured improvement, 18/20 evidence/reproducibility, 11/20 ecosystem impact/adoption). Official Evaluators score remains unknown.


## 30 November 2026 — official class contract and Truvian external negative-case replay

### Official SECURITY_REVIEW class contract

- [PR #236](https://github.com/Iniwura/falsum/pull/236) merged at `de338d5e92d8ff4ea06c8461d16d624252351ebf`.
- Exact-head [workflow 46515084566](https://github.com/Iniwura/falsum/actions/runs/46515084566) passed 12/12 workflows on `8688a49e2f5fc52a9e29950d16452b3e28f51a1f`; the dedicated source audit is [workflow 46515083804](https://github.com/Iniwura/falsum/actions/runs/46515083804).
- Pinned official docs, node-derived catalogue and fresh public node GET classify `SECURITY_REVIEW_GENERAL` as `judgment`. The pinned offline adapter kit resolves the same family as `hybrid`.
- Decision: **BLOCK PACKAGE BUILD AND REGISTRATION UNTIL TELEGRAPH RECONCILES THE CLASS CONFLICT.** No package was built, uploaded, registered, evaluated or promoted.
- This is a reproduced compatibility blocker, not a resolved integration or score increase.

### Truvian external negative-case replay

- [PR #237](https://github.com/Iniwura/falsum/pull/237) merged at `7517cda4b3de62aca3baf55c476e530982d38274`; current main includes the source-parity fix and read-only replay harness.
- Exact-head [workflow 46517348807](https://github.com/Iniwura/falsum/actions/runs/46517348807) passed. [Aggregate artifact 15426067261](https://github.com/Iniwura/falsum/actions/runs/46517348807/artifacts/15426067261), ZIP SHA-256 `0da6095bc18f60702cb2c692d3293cc5637bc875bc6e7626364fa792952469a5`; extracted JSON SHA-256 `18cad8c51d8b0789da5b091eb99644b42d2f1d78baf928ba8d892a27a3020026`.
- Pinned external app: [mrnetwork0001/Truvian commit `27ea786b200be3784dcca29aa743d0ea306dac2e`](https://github.com/mrnetwork0001/Truvian/commit/27ea786b200be3784dcca29aa743d0ea306dac2e). Its 30 November run used `SECURITY_REVIEW_GENERAL`; Truvian paid its own $0.02 test-USDC request. FALSUM made no ask or payment.
- Existing public memo `KCuNceVo` signature/digest/signer verified through one GET and the documented free, non-mutating verification POST.
- FALSUM: **REVIEW** (`VERDICT_NEEDS_CHANGES`, `PROVIDER_SAYS_NOT_EXAMINED`). Truvian: **REVIEW** (`security.not_examined`). Exact disposition agreement: **1/1**.
- The Telegraph response contract was **invalid and incomplete** and the target basis was null. This is a negative, unexamined-response case, not a valid completed security review, clean result, security clearance, blind benchmark, human gold, adoption, independent reproduction or Ranking-use evidence.
- The adapter now mirrors Truvian's pinned `notExamined()` contract and treats `Needs changes` as REVIEW while preserving FLAG for independent blocking scan facts/issues. Regression tests cover no-examination wording, ordinary owner-address prose and blocking precedence.

### ResQ Solana integration — preserved result

- [PR #234](https://github.com/Iniwura/falsum/pull/234) merged at `60f243b27fb693d35043ab84ccf1d5575ad24aaf`; exact-head [run 46475902523](https://github.com/Iniwura/falsum/actions/runs/46475902523) passed all 9 PR workflows.
- Pinned ResQ source: [`76ac2d3765b7d5defa403c1b141e898782b4c923`](https://github.com/resq-software/programs/tree/76ac2d3765b7d5defa403c1b141e898782b4c923). The run produced 3/3 SBF builds, 45 host tests, and 42/42 original-ID SBF runtime tests with zero failures or ignored tests.
- Three behavior probes found one README/implementation geofencing mismatch and two contract/design questions. [ResQ issue #105](https://github.com/resq-software/programs/issues/105) has the evidence update; no maintainer confirmation or independent reproduction is recorded.
- Owner-run CI is not independent adoption. No score increase.

### Score decision

No new evidence changes the fixed internal rubric. Preserve **78/100** (19/20 technical, 17/20 coverage/originality, 13/20 measured improvement, 18/20 evidence/reproducibility, 11/20 ecosystem impact/adoption). Official organizer score remains unknown. The Truvian replay, class audit, ResQ CI and owner-run tests receive no automatic points.


## 30 November 2026 — PR Guard routed/fallback compatibility replay

- [PR #240](https://github.com/Iniwura/falsum/pull/240) merged as [`bd8a4c7`](https://github.com/Iniwura/falsum/commit/bd8a4c74446136d8f23c934f1304ca8349eab6d3). Pinned external app: [anvithagowda098/pr-guard](https://github.com/anvithagowda098/pr-guard/commit/f9c9c3d109fb75c1e2e7fcd61a709867883666a0). Four public routed/direct-fallback fixture Git blobs are frozen in [the Phase5EG protocol](../data/phase5eg_pr_guard_routed_fixture_protocol.json).
- Exact-head [Phase5EG PR workflow 46521679337](https://github.com/Iniwura/falsum/actions/runs/46521679337) passed on head `7513adc6558a6953759a9ac6fd0640b2f1bede60`; aggregate artifact [15427152262](https://github.com/Iniwura/falsum/actions/runs/46521679337/artifacts/15427152262), SHA-256 `1e4113ac4e06019fb0f832303c150f39667b5c1027a77f6ba9ed52179ca915f9`. The push replay [46521667545](https://github.com/Iniwura/falsum/actions/runs/46521667545) also passed; artifact [15427232959](https://github.com/Iniwura/falsum/actions/runs/46521667545/artifacts/15427232959).
- The pinned PR Guard `judgeRouted` rejected both raw 77003 responses. Its actual `runCheck` was replayed with mocked transport and published fallback captures: 77010 returned six HIGH package advisories (registry-confirmed); 5530 returned two CRITICAL code findings after PR Guard's local-rule corroboration. PR Guard's own policy returned BLOCK on both cases.
- FALSUM's response-integrity gate on the raw routed arrays returned REVIEW / `NO_VALID_ANSWER` 2/2 and granted no security clearance. The later fallback and BLOCK results are PR Guard's own app behavior, not FALSUM verdicts.
- The Foundation PR suite [46521679403](https://github.com/Iniwura/falsum/actions/runs/46521679403) passed Python 3.11/3.12/3.13, the Phase5EG replay job, Phase5CO ingestion and Phase5DP class-patch validation. Additional PR workflows passed: Phase5DG [46521679331](https://github.com/Iniwura/falsum/actions/runs/46521679331), Windows LF [46521679317](https://github.com/Iniwura/falsum/actions/runs/46521679317), counterfactual draft benchmark [46521679300](https://github.com/Iniwura/falsum/actions/runs/46521679300), Playwright/accessibility [46521679451](https://github.com/Iniwura/falsum/actions/runs/46521679451), Phase5AG [46521679346](https://github.com/Iniwura/falsum/actions/runs/46521679346), official-data diagnostic [46521679725](https://github.com/Iniwura/falsum/actions/runs/46521679725), and public-source replay [46521679356](https://github.com/Iniwura/falsum/actions/runs/46521679356). These are repository-run workflows, not independent reviewer actions. The Vercel preview status remained rate-limited by the free-tier build cap; no paid upgrade was attempted.
- One comment attempt on [official issue #187](https://github.com/telegraphprotocol/bounties/issues/187) was denied by GitHub with HTTP 403 (Resource not accessible by integration). No comment was posted; no alternate identity or repeated outreach was used. The issue remains open with zero comments.
- This is a retrospective compatibility replay of two known app cases. There are no human-adjudicated references, held-out accuracy estimates, independent reproduction, FALSUM adoption, Ranking use or network score improvement. The app's captured fallback findings are not independently adjudicated.

**Score impact: none.** Preserve the fixed internal score at **78/100** (19/20 technical, 17/20 coverage/originality, 13/20 measured improvement, 18/20 evidence/reproducibility, 11/20 ecosystem impact/adoption). Official organizer score remains unknown.


### Phase5EG reporting-precision correction (30 November 2026)

The initial PR #240 aggregate label `exact_policy_agreement` was too strong because PR Guard's raw-route result is REJECT and FALSUM's is REVIEW. Follow-up [PR #243](https://github.com/Iniwura/falsum/pull/243) renames the field to `both_withheld_clearance_on_raw_route`, adds an explicit raw-route-only scope and bumps the report schema to v2. The two systems withhold clearance but do not produce identical decisions. The separate PR Guard `runCheck` replay records its later direct fallback and BLOCK result. This correction changes reporting precision only, not the case outcomes or score.


## Phase 5CQ — IronBee source-anchor comparison (1 December 2026)

- Frozen protocol: [Phase5CQ protocol](../data/phase5cq-ironbee-source-anchor-protocol.json); implementation: [source-anchor runner](../src/falsum/phase5cq_ironbee_source_anchor.py); detailed result: [Phase5CQ report](PHASE5CQ_IRONBEE_SOURCE_ANCHOR_RESULTS_2026-12-01.md).
- External MIT corpus pinned to ironbee-ai/code-review-benchmarks at d7300e86b568dad527f501f50510ab5bdbff3bb5: 7 PRs / 5 repositories / 144 changed files / 46 published Claude Sonnet 5.5 low repeat-1 findings / 11 dataset-described human-checked security comments. All 7 prompts reconstructed; 31 source files fetched, zero unavailable.
- Protocol and source identities were frozen before implementation. The five repositories are distinct by identity from the earlier ReviewBench cohort. This is bounded source disjointness, not complete source-independence proof: the historical audit did not exhaust non-ancestor refs, attachments, semantic overlap or private Anjoman material. The candidate model was selected on the full 50-PR benchmark, so this is not a blind model-selection holdout.
- Exact-head [benchmark run 46543229272](https://github.com/Iniwura/falsum/actions/runs/46543229272) passed on 5a617173db96925cbfc4d3b07bae0dc787e60147; 12 focused tests passed. Aggregate artifact [15437018193](https://github.com/Iniwura/falsum/actions/runs/46543229272/artifacts/15437018193), ZIP SHA-256 a7695a58e7f5488d894d905f67ddcb88a85e877c594d21f982dc4671d5f61ed0, extracted JSON SHA-256 e73c6ea1d07b7942a319d5e85e0b3c4950798ce16df2badd1628614f50bf51cc.

| Gate | Accepted | Abstained | Coverage | Panel-relative false accepts | Panel-relative false rejects |
|---|---:|---:|---:|---:|---:|
| Verdict-only security-category filter | 6/46 | 40/46 | 13.0% | 0 | 3 |
| Context-aware exact source-file/line existence | 46/46 | 0/46 | 100% | 23 | 0 |
| FALSUM exact changed-file/line/new-diff-hunk gate | 46/46 | 0/46 | 100% | 23 | 0 |

- **Negative result:** all 46 candidate anchors were already within valid new-side diff hunks. FALSUM therefore made no acceptance, coverage, false-accept or false-reject change relative to the context-aware source-line baseline on this cohort. It did not demonstrate incremental measured improvement here.
- The 23 false accepts and 3 false rejects are relative to the published Gemini 4 Argon / GPT-6.1 Sol / Grok 4.7 judge panel. The 11 reference comments are described by the dataset as human-checked, but the candidate-to-reference mapping is by that LLM panel; this is not independent human AppSec gold. Two security comments were unmatched by the panel. The gate validates source anchoring only; it does not judge vulnerability truth, exploitability or Secure/Insecure.
- This adjacent source-level code-review corpus is not same-intent SECURITY_REVIEW_GENERAL miner material and does not establish Telegraph acceptance, Ranking use or network impact. No model inference, paid call, Telegraph upload, external repository write, official submission or demo publication occurred.
- **Score impact: none.** Preserve the exact fixed internal score at **78/100** (19/20 technical, 17/20 coverage/originality, 13/20 measured improvement, 18/20 evidence/reproducibility, 11/20 ecosystem impact/adoption). The benchmark is reproducible owner-run evidence, not independent replication or a measured gain. Official organizer score remains unknown and separate.
- [PR #245](https://github.com/Iniwura/falsum/pull/245) remains draft. The benchmark workflow and applicable CI passed; Vercel preview remains rate-limited by the free-tier daily deployment cap. No merge is claimed.
