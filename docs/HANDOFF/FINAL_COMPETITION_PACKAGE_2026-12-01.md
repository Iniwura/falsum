# FALSUM | Season II final competition package
**Updated December 1, 2026. Code release merged; submission draft — NOT SUBMITTED.** Track: Evaluators. Intent: SECURITY_REVIEW_GENERAL (family SECURITY_REVIEW). Deadline recorded in project rules: December 1, 23:59 UTC. Internal target 90/100; latest provisional estimate 85/100 (not official). Owner instructed finalization despite the remaining gap; do not describe the target as achieved. This is preparation, not authorization to publish or submit.

## 1. Form-ready entry

**Project name:** FALSUM — Evidence-bound security intelligence evaluation

**Short description:** FALSUM evaluates AI security reports against authenticated evidence, exact dependency versions and request/receipt context, flagging unsupported findings and preserving uncertainty.

**Problem:** A valid vulnerability identifier, plausible remediation and confident model verdict do not establish that a report applies to the target. Applications need to distinguish verified evidence, contradictory evidence and insufficient evidence before acting on paid AI intelligence.

**Solution:** FALSUM contributes question-preference evaluation material to Telegraph's SECURITY_REVIEW_GENERAL Intent and builds a reproducible, fail-closed evidence-review layer. It checks source identity, version applicability, reported references and request/receipt binding, and supports explicit human review of narrative claims. No automatic security clearance is implied.

**Contribution:** Twenty evaluation-material rows were confirmed eligible by contributor-specific readback on November 28 and again in the owner's December 1 dashboard. FALSUM is pursuing a material-only entry; no scoring adapter is registered. Organizer acceptance and actual per-row Ranking use are not verified.

**Technical results:** On a pinned retrospective Rust advisory interval cohort, the improved resolver matched a separate SemVer-based reference on 188/188 cases, compared with 13/188 for the earlier implementation. It resolved 175 additional cases and retained five unknowns; zero determinate conflicts. This is an interval-coverage result, not general semantic accuracy. In a separate, developer-confirmed response-integrity replay, the gate admitted zero of three unsupported clean candidates, versus three of three for verdict-only and two of three for Secure-plus-zero-count. These are bounded retrospective fixtures, not independent expert gold.

**Real application demonstration:** Owner-operated Virtuals ACP job 83120 completed on Base Mainnet using distinct buyer and provider agents controlled by the same owner; 0.010 USDC funded and provider CLI balance increased to 0.009 USDC. The associated paid Telegraph request used Base Sepolia test USDC, not Mainnet Telegraph settlement. FALSUM's source comparison flagged a root-cause mismatch despite the dependency being affected. The buyer also served as evaluator; no independent customer or autonomous provider execution is claimed. Exact ACP settlement transfer/fee attribution awaits independent receipt corroboration.

**Solana evidence:** Original-ID local SBF builds/runtime and 31 pinned upstream integration tests were verified in PR #213. PR #234 adds three local ResQ behavior probes; 34 expected observations, 45 aggregate passing tests. One probe identifies a README/implementation geofence mismatch; two are design-contract questions, not confirmed exploits. No live Solana deployment or independent reviewer reproduction.

**Links:** Repository https://github.com/Iniwura/falsum ; public evidence lab https://falsum-evidence-lab.vercel.app/applications/ (historically verified deployment; current availability not rechecked here); [final corrected release](https://github.com/Iniwura/falsum/commit/bca08a3efbeeb480ea8f127ff714a26f89375a83); judge package this document on PR #211; private evaluation status at https://anjoman.ai/dashboard/eval (signed-in owner only).

## 2. Evidence index: inspect in this order

| Claim | Reproducible evidence | Limit |
|---|---|---|
| 20 eligible material rows | [Nov 28 report](https://github.com/Iniwura/falsum/blob/da02ec00ee50a5e31a7bbecbbfc65909262a68ff/docs/PHASE5CF_ANJOMAN_CURRENT_READBACK_2026-11-28.md), [run](https://github.com/Iniwura/falsum/actions/runs/44311491808), [Dec 1 UI summary](https://github.com/Iniwura/falsum/commit/be62d6c2a58d1097860f55a466d9f48d1088f915) | Eligible, not ranking use or organizer acceptance; protected content withheld |
| Rust interval improvement | [Frozen cohort run](https://github.com/Iniwura/falsum/actions/runs/46616586078), [merged release #248](https://github.com/Iniwura/falsum/pull/248), [combined cohort run](https://github.com/Iniwura/falsum/actions/runs/46629140614) | Merged; combined candidate 22/22 visible PR workflows; retrospective reference comparison |
| Independent developer critique | [Original Axios discussion](https://github.com/Iniwura/falsum/issues/113), [PR #219](https://github.com/Iniwura/falsum/pull/219) | One external counterexample; no endorsement or gold corpus |
| Independent review and retest | [Merged #249](https://github.com/Iniwura/falsum/pull/249), [Windows/Linux regression](https://github.com/Iniwura/falsum/actions/runs/46632428497), [merged #250](https://github.com/Iniwura/falsum/pull/250), [final regression](https://github.com/Iniwura/falsum/actions/runs/46635383870) | Owner-relayed independent reproduction and retest; reviewer identity/raw logs not independently authenticated; no production adoption or expert gold |
| Response integrity | [Truvian feedback](https://github.com/Iniwura/falsum/issues/97#issuecomment-7132041935), [original replay](https://github.com/Iniwura/falsum/actions/runs/45476259143) | Three missing-code controls; two maintainer-confirmed |
| Solana build and runtime | [PR #213](https://github.com/Iniwura/falsum/pull/213), [original build/runtime run](https://github.com/Iniwura/falsum/actions/runs/46418403208), [merged PR #234](https://github.com/Iniwura/falsum/pull/234), [behavior replay](https://github.com/Iniwura/falsum/actions/runs/46475902523) | Local original-source tests, not external audit or deployment |
| ACP paid workflow | [merged job 83120 evidence](https://github.com/Iniwura/falsum/blob/4a049b3fba4fdd96fc616ddef8e4f8fc019065de/docs/PHASE5BS_ACP_LIVE_JOB_83120.md), [ACP lifecycle tests](https://github.com/Iniwura/falsum/actions/runs/46629140501), [Telegraph testnet tx](https://sepolia.basescan.org/tx/0x3e452d79b21e116daf3612458cdd61ed756b23a3337db057201f798e01161611) | Same owner, mixed networks, transcript-derived history; no independent mainnet settlement proof |
| Adapter compatibility | [Pinned class patch](https://github.com/Iniwura/falsum/blob/b1488cf2b6fc8ff7bce942d5073b493718ffc745/docs/PHASE5DP_TELEGRAPH_KIT_CLASS_PATCH.md) | 18/31 class conflicts fixed locally; upstream adoption not established |
| Negative results | [Model gate #192](https://github.com/Iniwura/falsum/pull/192), [Data gate #193](https://github.com/Iniwura/falsum/pull/193), [VADER intake](https://github.com/Iniwura/falsum/commit/80b227913f5a608ad030c2a4ba47a86cf7cb47f3) | 1/8 failed model gate; 66.7% surface probe vs 65%; VADER feasibility split 19/8/2, inadequate |
| Community | [Dated growth evidence](https://github.com/Iniwura/falsum/blob/main/docs/H2_VERIFIED_GROWTH_EVIDENCE.md) | Do not infer actual external application adoption from feedback |

## 3. Five-minute no-key judge route (written accessible-equivalent draft)

1. Open the eligibility report and its aggregate Actions artifact. Confirm 20 eligible rows; do not request hidden evaluation contents in public.
2. Open cohort run 46616586078. In its cohort job logs inspect 15 advisories, 23 packages, 188 cases; compare baseline and candidate counts. Confirm 86 affected, 97 unaffected, five unknown, zero determinate conflicts. Inspect exact code on merged release #248.
3. Read the independent Axios critique and merged PRs #249 and #250. Inspect the exact reviewer counterexamples, the package-binding and bounded-version grammar protections, and their passing test runs.
4. Open PR #234 and its linked ProgramTest evidence. Distinguish the 31 upstream tests and three FALSUM probes; read the limitations before assessing the result.
5. Read ACP job history report and open the Base Sepolia purchase transaction. The Mainnet ACP CLI history is owner-provided; do not label the testnet receipt as Mainnet or the self-controlled buyer as external adoption. Check original evidence privately if authorized.

For reproducibility, use the exact commit links and existing workflows, not an arbitrary latest branch. No wallet, API credential, paid request, deployment or access to hidden evaluation questions is needed for the public review. For source-bound code re-execution see each PR's workflow and exact pinned protocol. The written route is a draft accessible equivalent, not a recorded video or organizer-approved substitute.

## 4. Recording storyboard (target 3:45; not recorded)

| Time | Visual / action | Spoken narration |
|---|---|---|
| 0:00–0:30 | FALSUM name, real application evidence lab if reachable | A confident AI security report can cite a real vulnerability and still be wrong about the code. FALSUM is built to verify the evidence behind those conclusions instead of trusting the verdict alone. |
| 0:30–1:00 | Anjoman dashboard, mask address and row identifiers | Our contribution to the Security Review Intent has twenty eligible evaluation-material submissions. This is a material contribution, not a registered scoring adapter, and eligibility does not prove ranking impact. |
| 1:00–1:45 | Cohort Actions result, reference/baseline numbers | In a frozen Rust advisory comparison, the earlier resolver matched thirteen of 188 cases. The improved resolver matched all 188, resolving 175 additional decisions and preserving five unknowns. This measures version-range agreement, not general AI security accuracy. |
| 1:45–2:15 | PRs #249 and #250, passing tests | A developer independently reproduced our workflow and reported four defects. We corrected them, and the relayed retest confirmed all four were resolved. A follow-up exposed a compound-claim gap; we now abstain on unsupported prose in the bounded version-only interface. The tests preserve the historical results. |
| 2:15–2:55 | Solana PR #234, SBF/ProgramTest evidence | The Solana work verifies real pinned source and local execution. We reproduced an inconsistency with documented geofencing and recorded two behavior questions that need maintainer clarification. We do not call these an independent audit. |
| 2:55–3:30 | ACP job report, six lifecycle events, testnet transaction | We completed a self-controlled paid ACP job on Base Mainnet. The separate Telegraph purchase was on Base Sepolia. The source comparison flagged a narrative mismatch even though the dependency was affected. This demonstrates the workflow without claiming independent demand. |
| 3:30–3:45 | Evidence index and limitations | Every result links to reproducible evidence. We retain failed model experiments and do not claim a registered adapter. FALSUM's contribution is evidence-driven evaluation, with uncertainty explicit. |

Do not expose raw Anjoman questions, answers, credentials, row identifiers or private captures. Use existing screenshots only where provenance and permission are clear. Do not simulate live payment or show unverified transactions as settled. No repeat payment required.

## 5. Submission checklist and stop conditions

- [x] Material route identified; 20 eligible observed.
- [x] Public-safe form copy, evidence index, judge route and storyboard assembled.
- [x] Negative results and limitations disclosed.
- [x] Material-only route clarified in owner-relayed Discord reply; formal acceptance/reviewer requirements remain unverified.
- [x] Consolidated code release merged and post-merge file comparison verified.
- [ ] Current signed-in competition registration and required repository star confirmed by owner.
- [ ] Actual demo video or organizer-approved accessible equivalent; reviewer access and showcase consent.
- [x] Owner-relayed independent reproduction and retest received; corrections merged and CI verified.
- [ ] Public attribution/raw logs, independent semantic benchmark, actual ranking use and 90/100 internal target (latest provisional estimate 85/100). Not an official submission prerequisite.
- [ ] Official form submitted by authorized owner and receipt recorded.

Current official rubric was pinned in [Nov 27 audit](https://github.com/Iniwura/falsum/blob/main/docs/H2_EVALUATORS_RUBRIC_2026-11-27.md): measurement 40 (technical minimum 28), integrity 15, reproducibility 10, coverage 10, documentation 5, organic growth 20. Fresh rules fetch in this continuation timed out; do not claim reverified current rules or official score.

Proceed with finalization as instructed by owner; do not claim 90/100 achieved or submit on the owner's behalf without account access and explicit authorization. Material-only eligibility is a possible route, not guaranteed competition acceptance. No further synthetic test cycle, expenditure, uploads, registration, external messages, manual deployment or official submission performed. The authorized code merge is recorded below.

## 6. Final release evidence verification addendum — December 1

- The deadline recorded in the project is December 1, 23:59 UTC (December 2, 00:59 WAT). Current official timeline and full rules have not been independently reverified in this finalization step; consult the official site before submission. The pinned November 27 rubric is the last documented rules audit.
- Corrected the ResQ behavior run link: [46475902523](https://github.com/Iniwura/falsum/actions/runs/46475902523) is the exact PR #234 head (5bee71d3781725c4933b3ed80625e9d4178945a4) local-build workflow, job 142049875317. Its original-source ProgramTest and original declared-ID SBF build steps succeeded; all nine workflows on that head succeeded. The former link 46465682937 points to a successful Windows LF workflow, not the runtime evidence. No new run or deployment was performed.
- Verified successful jobs for the frozen Rust cohort run 46616586078, original local build run 46418403208, response-integrity run 45476259143 (three Python versions), and contributor status run 44311491808. These are dated reproducibility records, not new independent executions.
- Rechecked issue #113 comments: no new independent reply after the existing follow-up. Existing genuine developer critiques and upstream RealVuln change remain credited; no new adoption claim.
- Production public URL checks from this environment failed to retrieve /applications/ and /witness/. This does not establish a site outage. Vercel project inspection returned 403 and team-consent link request returned 404; current deployment cannot be reverified here. Use the pinned GitHub evidence route as the primary judge entry, with the public site as a supplemental link only if owner verifies accessibility.
- The previous description of the Rust cohort as a SemVer-based reference is a bounded interval comparison, not an independent semantic judgment. Neither the eligible material nor ACP job is evidence of outside adoption. No automatic increment to the fixed internal score is justified without a more granular, agreed scoring rule. At that historical checkpoint the score was 78/100; see subsequent reassessment and independent-review addendum.

## 7. Material-only route clarification — December 1

Owner relayed a Discord reply to the material-only eligibility inquiry: "hey, yes, you surely can. you can do it on anjoman.ai". Treat this as user-reported confirmation that the material-only contribution route is available via Anjoman, consistent with the published rules. Speaker identity/role, message permalink, specific acceptance of FALSUM's rows, and any additional reviewer requirements were not independently verified. Existing dashboard evidence already shows 20 Eligible SECURITY_REVIEW_GENERAL submissions. Do not duplicate those submissions or claim a registered adapter. Prioritize the material-only entry; adapter development is no longer on the critical path. Check the signed-in dashboard for any required remaining entry step, and complete the separate competition submission requirements. No new registration, payment, external message, publication or official submission occurred. Internal 90/100 restriction is not an official eligibility requirement; no automatic score increase or authorization to publish is inferred from the relayed reply.

## 8. Final merged release — December 1

- [PR #248](https://github.com/Iniwura/falsum/pull/248) merged following the owner's instruction to finish. [Pinned release commit](https://github.com/Iniwura/falsum/commit/4a049b3fba4fdd96fc616ddef8e4f8fc019065de). The tested head was `31d1360968b13c4da7b5bd6b775cf091a31e9dd7` on main base `2fd8c366f1aa418b3382a4e6b3ccb335a3fb5217`. All 22 visible PR-triggered workflows passed on that exact head. Post-merge GitHub comparison shows main one commit ahead of the tested candidate, zero behind, and **no file differences**. The connector exposes PR-triggered workflow runs only; a new post-merge push run is not verified. No separate deployment was initiated or production deployment status verified.
- Consolidated evidence: [Rust cohort](https://github.com/Iniwura/falsum/actions/runs/46629140614), [narrative accounting](https://github.com/Iniwura/falsum/actions/runs/46629140429), [ACP lifecycle](https://github.com/Iniwura/falsum/actions/runs/46629140501), [reusable CI consumer](https://github.com/Iniwura/falsum/actions/runs/46629140617), [isolated remote consumer](https://github.com/Iniwura/falsum/actions/runs/46629140311). These are owner-run, not independent adoption. ACP byte-to-transcript hash verification is recorded in the merged report, but actual mainnet payout/receipt and Telegraph miner mapping are not verified.
- Stop expanding the code for this deadline unless a concrete release defect is identified. Use the immutable release and evidence links for the competition presentation. At that merge checkpoint the estimate was 78/100; see subsequent reassessment. No official score or qualification guarantee. Demo, account-specific registration/star, permissions, final submission, and receipt are not completed or verified.

## 9. Final reviewer-driven corrections and release freeze — December 1

- [Final release commit](https://github.com/Iniwura/falsum/commit/bca08a3efbeeb480ea8f127ff714a26f89375a83). Merged #249 at e09d85e86763c54c7b937af49a0f6722f81cd248 and #250 at bca08a3efbeeb480ea8f127ff714a26f89375a83. Each exact pre-merge head passed 11/11 visible PR workflows; #250 tested head d939643f1a9d502b21aa3aa2c04a163fa6377277 compares with main as one commit ahead, zero behind, no file differences. [Final original-source replay](https://github.com/Iniwura/falsum/actions/runs/46635383798), [Windows/Linux regression](https://github.com/Iniwura/falsum/actions/runs/46635383870). Separate post-merge push CI/production deployment not verified.
- Owner-relayed Windows/Python 3.13.14 independent reproduction at original revision 2fd8c366, followed by retest of e09d85e, reports original four findings resolved (target mismatch, exploitability scope, negation polarity, ecosystem case). Original source partition, 18/24 answer-quality checks and 2 block/remediate + 4 hold outcomes unchanged. #250 adds bounded full-input version grammar to abstain on further unsupported prose (SQL injection, XSS, critical severity and arbitrary additional claims); owner-run CI passes, no external retest of #250 yet. Reviewer attribution and logs not independently authenticated; no external production adoption, semantic gold or ranking impact claim.
- Internal reassessment: 82/100 after release review, provisional 85/100 after relayed independent retest. Original 90/100 aspiration not reached; no calibrated score or official qualification guarantee. New comparative semantic benchmark remains incomplete. Owner requests finalization now; freeze feature development and present actual evidence. Do not continue synthetic benchmark loops to increase score.
- Submission-ready copy and links above are drafts; actual recording, registration/account status, repository star, reviewer access, showcase permissions and submission receipt remain owner-side requirements. Do not duplicate evaluation material, spend funds, or present private content. ACP settlement receipts/payout and miner mapping remain unverified. No manual deployment or official submission performed.
