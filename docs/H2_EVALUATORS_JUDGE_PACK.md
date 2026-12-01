# FALSUM — Judge guide

**Telegraph Season II / Evaluators / Intent: `SECURITY_REVIEW_GENERAL`**  
**Evidence checkpoint: 1 December 2026**  
**Official H2 entry: NOT SUBMITTED.**  
**Internal sprint score: 78/100. The user's 90/100 pre-demo gate is not met. Official organizer score: unknown.**

- **Official deadline:** 1 December 2026, 23:59 UTC (2 December, 00:59 Europe/Zurich).
- **Current form-ready entry:** [H2 final entry draft](H2_FINAL_ENTRY_DRAFT.md).
- **Current execution handoff:** [1 December pre-demo handoff](FALSUM_PREDEMO_HANDOFF_2026-12-01.md).
- **Repository:** https://github.com/Iniwura/falsum.

## Current judge-facing evidence — use this section first

### Evaluator contribution and Telegraph status

- The last successful read-only run [46546128644](https://github.com/Iniwura/falsum/actions/runs/46546128644) at 00:33 UTC returned **20/20 Eligible rows** for the address in the public `/submit` comment on `SECURITY_REVIEW_GENERAL`. Aggregate-only artifact [15438607758](https://github.com/Iniwura/falsum/actions/runs/46546128644/artifacts/15438607758), SHA-256 `674cec839f0a55fb29807ce72dde63f0e6e15f4d31761b397c24be7e5b72e010`. A later 00:41 UTC contributor-endpoint attempt [46547211109](https://github.com/Iniwura/falsum/actions/runs/46547211109) returned HTTPError; this is unavailable/unknown, not zero.
- The separate Intent-wide readback on that later run still showed **1,379 eligible rows, 11 eligible submitters, current epoch 90, active snapshot epoch 11**, and the runtime minimum of three submitters met. The published guide's threshold is five; 11 exceeds both.
- The contributor endpoint proves address-level row status only. The aggregate endpoint does not identify contributors or rows. These results do **not** prove cryptographic wallet ownership, that FALSUM's 20 rows are in the active snapshot, maintainer acceptance, independent expert validation, a registered adapter, or ranking impact.

### Measurement and baseline evidence

- **Phase5DR matched published-adapter comparison:** On the same eight frozen package/version pairs, FALSUM source-bound preference agreement was **8/8**, compared with **7/8** for context-aware SemVer and **6/8** for verdict-only and the published external adapter. The external adapter's published score bytes were reauthenticated; its inference was not rerun. This is a narrow version-applicability slice, not human AppSec gold, a blind holdout or general security-review accuracy. [Report](PHASE5DR_PUBLISHED_ADAPTER_BASELINE.md) · [replay](https://github.com/Iniwura/falsum/actions/runs/46321983349).
- **Phase5BN corrected registry-backed holdout:** FALSUM resolved **22/24** cases; the independent `packaging`/`semver` reference resolved **24/24**. FALSUM abstained on two boundary cases. This is a conservative limitation, not a win over the reference and not human AppSec gold. [Report](PHASE5BN_CORRECTED_INDEPENDENT_HOLDOUT.md) · [replay](https://github.com/Iniwura/falsum/actions/runs/45949446218).
- **Phase5CQ source-anchor benchmark:** On 46 IronBee candidates, the source-line baseline and FALSUM diff-hunk gate both accepted 46/46 and produced the same 23 panel-relative false accepts and zero false rejects. The gate added **no measured benefit** on this cohort. The three-model panel is not independent human AppSec gold. [Report](PHASE5CQ_IRONBEE_SOURCE_ANCHOR_RESULTS_2026-12-01.md) · [PR #245](https://github.com/Iniwura/falsum/pull/245). This is **not model accuracy or trained-model accuracy**: the benchmark ran no model inference or training.
- **Phase5AR Truvian response-integrity gate:** On three explicit missing-code cases, the gate returned zero clean candidates, compared with 3/3 for verdict-only and 2/3 for Secure-plus-zero-count. This is bounded historical fixture coverage, not general accuracy or adoption. [Report](PHASE5AR_TRUVIAN_RESPONSE_INTEGRITY_GATE.md).
- **Published Qwen2.5 experiments:** The 0.5B and 1.5B models abstained on all 24 prompts and failed the source-present cases. They did not demonstrate source-sensitive security-review capability.
- **Phase5BI reviewed-reference scorecard:** On its frozen public roster, FALSUM suppresses two known inapplicable references from the 12-reference accept-all baseline, giving 10/10 narrow reviewed-reference precision and a 2/12 false-positive reduction. This is not recall, human gold or model accuracy.

- **Live public evidence experience:** [Witness](https://falsum-evidence-lab.vercel.app/witness/) and [Applications](https://falsum-evidence-lab.vercel.app/applications/) passed [public Playwright run 46547210988](https://github.com/Iniwura/falsum/actions/runs/46547210988): four desktop/mobile route combinations, HTTP 200, expected title/main/H1/viewport and zero axe violations. [Screenshots/accessibility artifact 15440225140](https://github.com/Iniwura/falsum/actions/runs/46547210988/artifacts/15440225140). This is a candidate accessible web equivalent; it is not a recorded 2–5 minute video. The Playwright run checks route/accessibility smoke coverage, not end-to-end claim-verification interaction. The site does not run live model inference or show a registered adapter or Ranking impact. Organizer acceptance as the equivalent is unconfirmed.

### Independent developer and ecosystem evidence

- **Femtech-web:** Supplied a same-Intent Axios version-boundary counterexample. FALSUM froze the case and added source-bound advisory/version checks. [Issue #113](https://github.com/Iniwura/falsum/issues/113) · [PR #219](https://github.com/Iniwura/falsum/pull/219), 28/28 workflows passed on its recorded exact head. No independent review of the hardened parser is claimed.
- **Truvian and Swiftbot Labs:** Maintainers checked specific stored memo/ledger fields in [public discussion #97](https://github.com/Iniwura/falsum/issues/97). These are bounded confirmations, not broad adoption or AppSec gold.
- **RealVuln:** The maintainer merged FALSUM's deterministic maximum-matching correction in [upstream PR #70](https://github.com/kolega-ai/Real-Vuln-Benchmark/pull/70). This is genuine external benchmark impact, not Telegraph ranking impact.
- **Public updates:** Four original technical updates are verified on four separate dates: [2 November](https://github.com/telegraphprotocol/bounties/issues/96#issuecomment-6571915113), [17 November](https://github.com/Iniwura/falsum/issues/38#issuecomment-6954101327), [21 November](https://github.com/Iniwura/falsum/issues/25#issuecomment-7055532404), and [24 November](https://github.com/Iniwura/falsum/issues/97#issuecomment-7126449742). GitHub is a permitted public developer channel. This supports update/distribution evidence; no organizer point total is assigned.

### Solana/Anchor source review

- [PR #234](https://github.com/Iniwura/falsum/pull/234) is merged. On pinned ResQ source commit `76ac2d3765b7d5defa403c1b141e898782b4c923`, the owner-run ProgramTest workflow executed 34/34 expected cases (31 pinned upstream tests plus three FALSUM behavior probes), with 45 host tests and 42/42 original-ID SBF runtime tests reported passing.
- The probes characterize an outside-polygon crossing accepted by `record_crossing`, a `resq-gating` attestation accepted without route-membership proof, and a delivery record accepted outside the referenced airspace policy.
- The main `resq-airspace::Permit` path is owner-authorized and checks expiry. The separate `resq-gating::AirspacePermit` registry is not linked to it; this is an integration/contract gap if gating attestations are treated as proof of access, not a demonstrated bypass of `record_crossing`.
- The 39-finding SolSec queue across 14 files has a separate **owner-side** preliminary triage of 35 contradicted, four insufficient-evidence and zero supported. All 39 remain unadjudicated by an independent reviewer. This does not establish scanner precision, recall or security clearance.
- The gating program also contains source-level anti-replay controls: signed payload binds permit ID and waypoint index, a 30-second clock window, a per-waypoint attestation PDA and checked index increment. No direct replay bypass was found in the inspected path; a dedicated exact-same-signature replay test is absent.

### Reproducible integration and current CI

- [PR #212](https://github.com/Iniwura/falsum/pull/212) passed 13/13 PR workflows, including an owner-run composite-action consumer and isolated remote-consumer component. This is compatibility evidence, not third-party adoption or a full external agent runtime.
- The immediately preceding [PR #246](https://github.com/Iniwura/falsum/pull/246) head `d367021a83bee03db6f174eb394845b3f36cbc41` passed **12/12 workflows**. This judge-guide refresh is a documentation-only follow-up; its exact-head checks are pending. Neither result measures model quality.
- [PR #245](https://github.com/Iniwura/falsum/pull/245) passed 9/9 workflows. Its benchmark result remains negative as described above.

## Official rubric, internal score and outstanding gates

The official Evaluators rubric allocates 40 points to measurement validity/baselines (technical minimum 28/40), 15 integrity, 10 reproducibility/protocol compatibility, 10 useful coverage/improvement, 5 documentation/integration and 20 organic growth. **No official organizer score has been assigned.**

The current internal sprint score is **78/100** under the fixed 19/20, 17/20, 13/20, 18/20, 11/20 rubric. The user's pre-demo gate is **90/100**, so it is not met. The earlier 96/100 internal readiness score and 84/100 judge-style audit are historical assessments, not official organizer scores or current sign-off.

Still outstanding:
1. Licensed, independently authored same-Intent response/reference material. The six-pair packet fails preflight; the 498-row Sireadell lead is excluded pending reuse permission.
2. Qualified independent AppSec adjudication of the frozen response packet and/or the 39 ResQ findings.
3. Independent ResQ fork reproduction and maintainer confirmation of intended geofence/route/delivery semantics.
4. Upstream resolution of the official Judgment versus pinned offline adapter-kit Hybrid class mismatch. A local patch proposal passed validation, but no upstream kit correction or registered adapter is verified.
5. Row-level proof that FALSUM's material is in the active Ranking snapshot or changed miner rankings.
6. A final 2–5 minute real-screen demo or accepted accessible equivalent, verified bounties-repository star, confirmed registration/showcase permissions and an official submission receipt.

**Do not claim** a 90+ internal score, independent human AppSec gold, broad model improvement, an accepted/registered adapter, Ranking impact, full third-party adoption or a completed demo. The official entry remains NOT SUBMITTED. The current form-ready source of truth is [H2_FINAL_ENTRY_DRAFT.md](H2_FINAL_ENTRY_DRAFT.md).

---

## Historical research chronology (preserved; not current form answers)

The material below preserves earlier milestones and status snapshots. Some statements are superseded by the 1 December summary above; use the current summary and final entry for submission decisions.

## What is FALSUM?

FALSUM contributes evaluation material for AI security-review quality. It checks a simple but important requirement: when a dependency version, authorization condition or runtime observation changes, the evidence-supported security conclusion must change too. Its public work uses real historical upstream source, exact model score records, safe synthetic PR executions and strict abstention for unsupported claims.

**Track contribution:** FALSUM submitted 20 AI-assisted Anjoman preference pairs. Their **Eligible status for the public Privy Wallet shown by the solo operator's signed-in dashboard was independently confirmed 20/20 by the live read-only node on November 18**. The original [bounty /submit](https://github.com/telegraphprotocol/bounties/issues/96#issuecomment-6588168396) accidentally provided a different address and its API checks therefore found **zero rows**. This wallet association rests on operator-provided screenshot evidence, not cryptographic ownership proof; **maintainer acceptance remains unresolved**. Bounty #96 was closed during migration to [mission #198](https://github.com/telegraphprotocol/bounties/issues/198), not because the contribution was accepted or rejected. This is **not** a registered scorer, an independently verified AppSec gold benchmark or an H2 entry receipt.

**November 17 network audit:** The new [public read-only probe](https://github.com/Iniwura/falsum/actions/runs/44181080455) received an **HTTP error** for the contributor-specific address, so **today's current row count is UNKNOWN**. The public Intent-wide status reports **332 Eligible rows across 10 eligible contributors**; those counts are not FALSUM-owned. This does not disprove the November 2 signed-in account screen or erase the historical November 14 zero-row API result. The mismatch remains unresolved. The status is **not** a verified contribution or award.

**Later November 17 successful recheck:** The [public readback](https://github.com/Iniwura/falsum/actions/runs/44181734533) now returned **0 rows for the published bounty-comment address** after the preceding probe's HTTP error; the overall pool still reported 332 Eligible rows across 10 eligible submitters. No address/account ownership match is established. Both dated outcomes remain in the evidence record, and neither establishes that the user-visible signed-in account's 20 rows were rejected.

**November 18 account reconciliation:** [Phase 4N real CI](https://github.com/Iniwura/falsum/actions/runs/44311491808) queried the operator-shown public **Privy Wallet address** and the distinct old /submit address: **20 total, 20 Eligible** for the actual dashboard address; **0 total** for the incorrectly submitted address. No hidden row material was exported. This independently corroborates the latest **eligible row count for that user-reported address**, not expert correctness, cryptographic user ownership or final maintainer approval. [Full read-only verification and constraints](PHASE4N_PRIVY_WALLET_RECONCILIATION.md).

## Phase 4P–4Q source-quality evidence (November 18, not independent human labels)

[Three new open-response source challenges](PHASE4P_OPEN_RESPONSE_SOURCE_REVIEW.md) use Koa, LangChain and Hono; the [dedicated upstream-source CI](https://github.com/Iniwura/falsum/actions/runs/44328799745) verified **4 real fix commits, 16 parent/fixed source and regression-test Git blobs, 18 adversarial synthetic tests**, and **6 unlabelled security-review questions**. These projects were not in the earlier FALSUM source/LoRA comparisons, but the public cases are **not a sealed model holdout**.

A separate [AI-assisted adversarial source review](PHASE4Q_AI_ADVERSARIAL_SOURCE_REVIEW.md) examined actual branch behavior and tests and flagged meaningful limitations: Koa checks host, not scheme-inclusive origin; LangChain's symlink follow-up checks resolved template suffix rather than universal directory containment; Hono tests are simulated requests rather than real browser-authenticated pings. **This is self-review generated by an AI assistant, not an independent human reviewer. It adds zero accepted expert gold labels, zero newly Eligible Anjoman rows and no model accuracy or network scorer.** An actual independent qualified reviewer must still be validated.

## Strongest new independently reproducible coverage — four REAL executed upstream regressions

**[One-page technical proof](PHASE4T_ONE_COMMAND_REAL_SOURCE_TEST_PROOF.md)** · [Koa/Hono real test run](https://github.com/Iniwura/falsum/actions/runs/44352329150) · [LangChain initial/follow-up real test run](https://github.com/Iniwura/falsum/actions/runs/44353999011) · [One authenticated proof index](../.github/workflows/phase4t-github-execution-proof.yml)

The new four-stage benchmark checks *real third-party upstream code and its own security tests*, not fabricated attack transcripts or unexecuted repository links. Across Koa, Hono and LangChain Core (two separate historical fixes), the original upstream test suite passed, the **exact upstream fixed-version security regression failed on the original vulnerable parent**, and the **identical regression passed on the fixed implementation**. The two genuine GitHub Actions runs and their archived machine-checkable SHA/provenance receipts support these four source-level claims. Phase 4T re-downloads all four receipts through GitHub Actions and independently checks the exact published parent/fix source SHA, new regression test blob, workflow run SHA/conclusion, process exit statuses and log hash, emitting a single judge-readable index.

This is **substantive new evaluation coverage**. It does **not** prove the original LoRA improved (it didn't), a public security patch is exploitable in a deployed app, a registered adapter, an independent human AppSec verdict, a private blind ML holdout, newly Eligible Anjoman rows or bounty acceptance. The earlier source-vetted A/B research has an unresolved question-overlap bias warning, so it remains barred from promotion as independent gold. A complete judge review should keep **source behavior evidence, 20 Eligible contributor submissions, source-authored reference checks, and original failed-model scores as four separate categories**.

### Test FALSUM's typed review claim gate with no account or model

[Run the seven real-source reviewer-claim examples](PHASE4U_SOURCE_REVIEW_CLAIM_GATE.md) against a **permanent authenticated public-source witness index**. The deterministic gate returns **2 source-supported, 2 source-contradicted and 3 evidence-limited abstention** results, including a deliberate wrong-hash claim. It can be invoked directly from the repository with Python only; no Telegraph network access or paid inference is required. The source facts come from the four actually executed upstream regression witnesses, not an invented “expert” label. A separate 32-case self-consistency suite is explicitly **correct by construction, not learned-model accuracy**.

## Open, source-first independent review

The **[four-stage independent reviewer guide](REVIEW_FOUR_EXECUTED_CASES.md)** and [single-case GitHub review form](https://github.com/Iniwura/falsum/issues/new?template=independent-executed-source-review.yml) let an external developer inspect Koa, Hono, LangChain initial, or LangChain symlink follow-up directly from the **original immutable parent/fixed code, upstream test and advisory**. The prompt does not provide a model preference answer. It explicitly accepts source-grounded disagreement or ABSTAIN and asks reviewers to disclose actual expertise, conflicts and tooling.

At the time this guide was prepared, [the existing public review invitation](https://github.com/Iniwura/falsum/issues/25) had **no independent reviewer replies**, and **zero independent AppSec expert gold labels were verified**. Neither the new form nor the model's own critique is evidence of external acceptance. The reviewer form is an invitation, not a completed assessment or paid adoption.

## November 19 technical addendum — expanded source evidence and real external-review intake

**New actually reproduced historical upstream source case:** [Flask's original session `Vary: Cookie` fix](PHASE4Z_FLASK_NEW_SOURCE_CASE.md) · [passing GitHub Actions original/parent/fix tests](https://github.com/Iniwura/falsum/actions/runs/44524997174). The original framework test passed, the fixed author's security regression failed on the unchanged vulnerable parent for the missing-header assertion, and the same regression passed on the fixed commit. This is one **researcher-selected public source project**, not new independent semantic ground truth or a blind-model test.

**Additional historic real-runtime coverage:** [Phase 4Y Starlette and Requests](PHASE4Y_CROSS_FAMILY_RELIABILITY.md) · [passing cross-family execution](https://github.com/Iniwura/falsum/actions/runs/44522695727). Two earlier-researched projects show controlled historical affected/fixed boundary reversals using their real installed-library methods. These are *different evidence methods* from the four author-written upstream regression witnesses. Do not report seven equivalent source regressions or seven expert-validated model predictions.

**Actual public AppSec reviewer census:** [Phase 5A protocol](PHASE5A_PUBLIC_EXECUTED_REVIEW_INTAKE.md) · [successful live GitHub review check](https://github.com/Iniwura/falsum/actions/runs/44614197855). The scanner now processes the official four-executed-case GitHub issue form, checks pinned source/test Git line links, and retains disagreement and ABSTAIN. It does not conflate the old four research cases with the newer Koa/Hono/LangChain stages. As of the November 19 live run, **0 format-valid external submissions to this specific form and 0 independently verified human AppSec labels** are reported. These are observed limitations, not missing metrics silently counted as success.

| Strict evaluation result | Current evidence |
| --- | --- |
| Original upstream-authored historical parent/fix regression stages | 4, Koa/Hono/two LangChain |
| Real earlier historical installed-library behavior comparisons | 2, Starlette and Requests |
| New researcher-selected original upstream-authored regression | 1, Flask |
| Distinct public projects across all three execution groupings | 6 |
| Real independent AppSec human gold labels | 0 confirmed |
| Genuine learned evaluator improvement on fresh, adjudicated cases | **Not demonstrated** |
| Original quarantined LoRA result | **5/8 source matches; 1/4 complete reversals; unchanged negative result** |
| Official H2 entry receipt and accepted provider/evaluator status | **Not established** |

**Judging relevance:** The additional cases strengthen repeatable *security-behavior coverage* and show how FALSUM handles authentic source receipts without inventing production impact. They do **not** prove that the current four-case deterministic checker correctly assesses unseen issues. Until a real independent source review and a separately specified new-case semantic evaluation exist, do not make model-generalization, independent-expert-approval, mission-app-adoption or registered-network-adapter claims. The [external review invitation](https://github.com/Iniwura/falsum/issues/25) and [new independent case challenge](https://github.com/Iniwura/falsum/issues/54) remain open.

## Current premium witness workbench extension (Phase 5D)

[Five-source evidence and QA specification](PHASE5D_FIVE_CASE_PREMIUM_JUDGE_WORKBENCH.md) · [Original fifth-source ZIP and reproducible CLI](PHASE5C_AUTHENTIC_FLASK_FIFTH_WITNESS.md). The existing /witness/ experience now builds **five historical source-test stages in four projects**, with **80 constructed source-bounded checks: 10 supported, 10 contradicted, 60 abstained**. The original four historical stages remain unchanged, and Flask is admitted only from the genuine Phase 4Z archived Actions ZIP. **Not model accuracy, independent AppSec adjudication, a blind holdout, network registration or deployed exploit evidence.** Verify the updated public Vercel alias before declaring the extended page live.

## 90-second judge walkthrough — actual source-test evidence

**[Start with the working real-source reviewer lab](https://falsum-evidence-lab.vercel.app/witness/)** · [Build-time Python verification](PHASE4V_REAL_SOURCE_WITNESS_WEB_LAB.md) · [Actual four-stage execution receipts](https://github.com/Iniwura/falsum/actions/runs/44356563508)

| Time | Judge action | What it proves |
| --- | --- | --- |
| **0:00–0:20** | Open `/witness/`, select Koa, choose **Vulnerable parent**, assert **The security regression passes**, then verify. | **CONTRADICTED**. The exact newly authored upstream test failed against the original parent for the expected assertion. |
| **0:20–0:35** | Change to **Fixed commit** with the same claim; verify again. | **SUPPORTED**. The same regression passed against the pinned fixed source, not a fictitious security result. |
| **0:35–0:50** | Change to **Wrong receipt**; then try **This proves a production exploit**. | Both **ABSTAIN**, for separate reasons. Forged receipt hashes cannot be promoted, and a unit test cannot prove deployed exploitation. |
| **0:50–1:15** | Inspect Hono and both LangChain repair stages; open the original source, upstream regression test and exact executed CI. | Four authentic source reversals across three independent repositories; the second LangChain fix is not miscounted as a fourth project. |
| **1:15–1:30** | Open `/compare/` and the corrected [Anjoman Privy wallet verification](https://github.com/Iniwura/falsum/actions/runs/44311491808). | The unchanged LoRA **did not improve** (5/8 and 1/4 reversal versus constant-choice 4/8). Separately, 20/20 existing contributor rows were Eligible; neither is external expert gold or final acceptance. |

The web page precomputes **64 deterministic claim/evidence combinations** using the repository's actual Python evidence checker and original Git SHA/CI receipt values. It runs no browser-time source tests, live scoring, network calls or private evaluation prompts. Source results must not be presented as ML accuracy or independent human AppSec assessment.

## Historical recorded-model and fictional-lab walkthrough (secondary)

| Time | Action | What it establishes |
| --- | --- | --- |
| 0:00–0:25 | Open [real model evidence](https://falsum-evidence-lab.vercel.app/proof/). Choose docling-core 2.48.3, then 2.48.4. | The pinned public GHSA expected answer changes A to B; the genuine original LoRA continues choosing A. |
| 0:25–0:40 | Switch to hydra-core and python-multipart. Select each fixed version. | Three separate package projects have the same model failure; these are genuine recorded f32 scores, not an animated fictional AI. |
| 0:40–1:05 | Open the [three-case review challenge](https://falsum-evidence-lab.vercel.app/), choose the weaker review on the first case, then reveal before/after results. | The local fictional code behavior is actually executed, and the legitimate control remains operational. These are *authored* review examples, not model-generated predictions. |
| 1:05–1:30 | Follow [official Foundation model CI](https://github.com/Iniwura/falsum/actions/runs/43291803205), [source verifier CI](https://github.com/Iniwura/falsum/actions/runs/43287674960) and [contributor bounty evidence](https://github.com/telegraphprotocol/bounties/issues/96#issuecomment-6588168396). | Source and score provenance, repeatable process, separately reported Anjoman contribution. Maintainer acceptance still pending. |

**One-sentence result:** The unchanged model got **3/6** public, narrow version facts right and **0/3** full affected-to-fixed reversals, no better than the constant-A or constant-B baseline (**3/6**). The source-grounded reference tool correctly handles known GHSA fact, contradiction and abstention cases **by construction**, not by improved machine learning.

## New 75-second source-revision comparison (Phase 4I)

[**Open the live four-project comparison**](https://falsum-evidence-lab.vercel.app/compare/) · [**Read the exact experiment and controls**](PHASE4I_JUDGE_COMPARISON.md) · [**View the genuine scoring CI**](https://github.com/Iniwura/falsum/actions/runs/43530363990).

- **0–15 seconds:** Read the exact result: the unchanged original LoRA matched **5/8** public source-fact interpretations, completed **1/4** proper before-to-after reversals, versus **4/8** for constant-A and constant-B controls on these *same* eight questions.
- **15–35 seconds:** Select **PyJWT** and switch its pinned parent source to the fix. The model correctly changes its preference A → B; open the actual source patch and regression test.
- **35–55 seconds:** Select **MCP Python SDK**, then **Werkzeug**. Both upstream source facts change A → B, but the original model stays with B across both revisions. The displayed float32 scores and source URLs are real, recorded and SHA-verified.
- **55–75 seconds:** Verify the permanent source manifest, original model score artifact and exact model f32 bits. Note that the source-aware **8/8** control is *correct by construction from researcher expectations*, not a trained winning evaluator.

This is a **different experiment** from the older /proof/ page's 3/6, 0/3 public GHSA version conditions. Both used the same failed research LoRA, so neither result is evidence that FALSUM trained a better model. The source-fact expected choices remain **unadjudicated by independent AppSec experts**; the original LoRA remains quarantined. The new third route is also built by the exact same zero-credential command below and produces `judge-output/compare/index.html`.

## Reproduce without an account, wallet, model or keys

Python 3.11–3.13; the clone step needs internet, but build/test does not.

~~~bash
git clone https://github.com/Iniwura/falsum.git
cd falsum
PYTHONPATH=src python3 -m falsum.phase4c_release --out-dir judge-output
PYTHONPATH=src python3 -m unittest discover -s tests -p 'test_phase4c_judge_release.py' -v
~~~

Open judge-output/index.html and judge-output/proof/index.html. The first is a static report of real executions against fictional PRs. The second replays the authentic **recorded** Foundation scores. Both reject false security certification claims; the second also binds actual float32 score bits to a source and model SHA record.

Test the independent source-bounded claim checker:

~~~bash
# First extract the JSON artifact from the Phase 3Z source-verifier CI run:
# https://github.com/Iniwura/falsum/actions/runs/43286926731

PYTHONPATH=src python3 -m falsum.phase4b_reference_judge \
  --source ./PHASE3Z-REAL-SOURCE-CATALOGUE-VERSION-REVERSALS-UNREVIEWED.json \
  --claims examples/phase4b-evidence-check-requests.json \
  --out /tmp/falsum-review-results.json
~~~

Expected five results in order: **SUPPORTED, CONTRADICTED, ABSTAIN, ABSTAIN, ABSTAIN**. A changed version outside the frozen six or a forged source digest must abstain. The checker is intentionally limited to published one-GHSA version-boundary checks; it is not an LLM or general AppSec scanner.

### Original Phase 3Q reproduction, preserved

The combined Phase 4C command above builds both public pages. To independently reproduce **only the original fictional synthetic Python challenge**, its stable historical entrypoint still works:

~~~bash
PYTHONPATH=src python -m falsum.phase3q_mission_lab --out-dir original-phase3q-only
~~~

Earlier visual releases are preserved as technical history: [Phase 3S original Firma-inspired editorial interface](PHASE3S.md) preceded the current minimal interactive Phase 3U layout. These are UI stages, not external security-review certification or additional live model capability.

## Proof directory

| Claim | Machine-checkable evidence | Limit |
| --- | --- | --- |
| Real upstream catalogue and PyPI version records | [Phase 3Z](PHASE3Z.md) · [authentic source CI](https://github.com/Iniwura/falsum/actions/runs/43287674960) · [permanent source receipt](../evidence/phase3z-2026-11-12-pinned-real-advisory-receipt.json) | Public source, no independent expert labels |
| Genuine original LoRA scoring on the new version facts | [Phase 4A](PHASE4A.md) · [real official Foundation ONNX/WASI CI](https://github.com/Iniwura/falsum/actions/runs/43291803205) · [permanent all-12 score bit ledger](../evidence/phase4a-2026-11-12-real-original-model-failure.json) | 3/6, 0/3, old model fails quality gate |
| Source-grounded reference tool | [Phase 4B](PHASE4B.md) · [successful CI](https://github.com/Iniwura/falsum/actions/runs/43297345188) · [five developer inputs](../examples/phase4b-evidence-check-requests.json) | 36 fixtures are construction checks, not trained-model accuracy |
| Real before/after Python of three fictional PRs | [Phase 3Q](PHASE3Q.md) · [public proof JSON](https://falsum-evidence-lab.vercel.app/ACTUAL-SYNTHETIC-RUNTIME-PROOF.json) | No independent H2 mission integration |
| Original researcher-trained LoRA comparison | [Phase 3K](PHASE3K.md) · [verified negative training evidence](../evidence/phase3k-2026-11-02.json) | Trained candidate made no measured source-transfer improvement |
| Anjoman material contribution status | [Historical account UI report: 20 Eligible](../evidence/phase3o-2026-11-02-20-eligible.json) · [real zero-row address readback](https://github.com/Iniwura/falsum/actions/runs/43619793133) · [original /submit](https://github.com/telegraphprotocol/bounties/issues/96#issuecomment-6588168396) | Public comment address returned zero; contributor identity mismatch unresolved; no maintainer approval |
| Independent-source review | [Reviewer issue #25](https://github.com/Iniwura/falsum/issues/25) · [review guide](REVIEW_ONE_CASE.md) | External review and developer activation currently unverified |

## Phase 4L external developer integration evidence (unscored)

An independent H2 application builder documented that a canonical security-review request was routed to an unrelated advisory feed. FALSUM's [source-locked Phase 4L check](PHASE4L_PR_GUARD_REAL_MINER_EVIDENCE.md) verifies three public paid-response captures against their pinned Git blobs for the identical input diff, including Verity #5530 (direct alternate request) and ChainSight #302 (different Intent). The contributor's own Sentinel #731001 output was **not loaded or scored**. All three captures have unresolved response-versus-receipt miner-ID differences and the Verity fixture has a different recorded receipt Intent. This is a valuable **external problem report**, but it is **not** an independent validated gold label, same-Intent model ranking, verified payment settlement or proven FALSUM adoption.

## Network and cost truth

The real Anjoman contribution used the signed contributor workflow for SECURITY_REVIEW_GENERAL. The public static website does **not** buy inference, hold wallets, submit signed transactions, access the hidden evaluation pool or register an evaluator. No live request or network earning is demonstrated by the website. All browser examples and security identities are synthetic or previously recorded from public sources.

The original and retrained checkpoints remain quarantined after authentic negative model-quality experiments. Public GHSA version-inclusion questions do not establish production exploitability or general security safety. No customer or external partner usage is claimed.

**Possible mission impact:** Security-review quality can matter for Exchange listing services, Model Economy agent tools and Web3/DeFi off-chain APIs. These are *potential* uses, not independent deployments or verified completed H2 missions.

## Risks a judge should know immediately

| Item | State | Required follow-up |
| --- | --- | --- |
| Valid source-based evaluation coverage | Verified on three new public packages | Independent expert critique and extension to more failure types |
| Registered better evaluator | **No** | New sealed, expert-reviewed test plus real validated improvement; do not present failing LoRA as released |
| Bounty acceptance | **Unconfirmed**; other contributors' claims do not invalidate this entry | Ask maintainer to review existing evidence; no fake bot acknowledgment |
| Outside AppSec reproduction or developer use | **Not verified** | Request and cite genuine feedback, including negative findings |
| Three public technical progress updates across dates | **Unverified** | Publish and preserve actual public URLs; no backdating |
| Required Telegraph bounties GitHub star | **Unverified** | Owner must verify it with the correct GitHub username |
| Official H2 registration and final entry | **Not verified/submitted** | Owner completes official H2 form; preserve real receipt |
| Real 2–5 minute screen demo | **Not yet uploaded** | Record actual website, official CI, and safe Anjoman status |

## Competition fit

Official Season II rules require working independently testable contribution, real Telegraph integration evidence, safe data handling, actual reproduction, and a star on the bounties repository. The Evaluators track may submit **evaluation material without a model adapter**. Any excellence or delivery award still requires independent judges to accept technical validity and value; neither this guide nor an Eligible badge guarantees a prize.

Official deadline: **December 1, 2026 at 23:59 UTC**. Solo-builder target: **Sunday, November 22**, contingent on valid technical and submission evidence; no downgrade for timing. The [final form draft](H2_FINAL_ENTRY_DRAFT.md) and [real video storyboard](H2_EVALUATORS_DEMO_STORYBOARD.md) are ready for the remaining owner-controlled steps.
