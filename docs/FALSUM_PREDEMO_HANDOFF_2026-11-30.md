# FALSUM — current pre-demo handoff

**Updated:** 30 November 2026, 23:03 UTC  
**Main:** [`2fd8c366f1aa418b3382a4e6b3ccb335a3fb5217`](https://github.com/Iniwura/falsum/commit/2fd8c366f1aa418b3382a4e6b3ccb335a3fb5217)  
**Competition deadline:** 1 December 2026, 23:59 UTC

## Decision

**Internal score: 78/100. Demo gate: at least 90/100. No demo.**

| Fixed internal criterion | Score |
|---|---:|
| Technical quality | 19/20 |
| Evaluation coverage / originality | 17/20 |
| Measured improvement | 13/20 |
| Evidence / reproducibility | 18/20 |
| Ecosystem impact / adoption | 11/20 |
| **Total** | **78/100** |

Official Evaluators scoring is separate. The published general competition floor is 70/100; the Evaluators-specific criteria and provenance are in the scorecard and [pinned rubric note](H2_EVALUATORS_RUBRIC_2026-11-27.md). No organizer score is assigned. The user's 90/100 gate remains unchanged.

## Verified work on current main

- [PR #236](https://github.com/Iniwura/falsum/pull/236) merged as [`de338d5`](https://github.com/Iniwura/falsum/commit/de338d5e92d8ff4ea06c8461d16d624252351ebf). Official docs, node-derived catalogue and fresh live node GET classify `SECURITY_REVIEW_GENERAL=judgment`; the pinned offline adapter kit resolves the same family as `hybrid`. [Dedicated audit run 46515083804](https://github.com/Iniwura/falsum/actions/runs/46515083804); 12/12 PR workflows passed on its exact head. **Do not build/register until Telegraph reconciles the mismatch.**
- [PR #237](https://github.com/Iniwura/falsum/pull/237) merged as [`7517cda`](https://github.com/Iniwura/falsum/commit/7517cda4b3de62aca3baf55c476e530982d38274). It adds a pinned, read-only replay of one independently authored Truvian app run. [Exact-head run 46517348807](https://github.com/Iniwura/falsum/actions/runs/46517348807) passed 10/10; [aggregate artifact 15426067261](https://github.com/Iniwura/falsum/actions/runs/46517348807/artifacts/15426067261). FALSUM and Truvian both returned REVIEW on one negative no-examination case (1/1). The response contract was invalid/incomplete; target basis was null. The existing memo signature was verified. This is not human gold, general accuracy, adoption, independent reproduction or Ranking use.
- [PR #234](https://github.com/Iniwura/falsum/pull/234) merged as [`60f243b`](https://github.com/Iniwura/falsum/commit/60f243b27fb693d35043ab84ccf1d5575ad24aaf). Pinned ResQ Solana source produced 3/3 SBF builds, 45 host tests and 42/42 original-ID SBF runtime tests. Three probes found one README/implementation geofencing mismatch and two contract/design questions. [ResQ issue #105](https://github.com/resq-software/programs/issues/105) has the evidence; no maintainer confirmation or independent replay.
- [PR #240](https://github.com/Iniwura/falsum/pull/240) merged as [`bd8a4c7`](https://github.com/Iniwura/falsum/commit/bd8a4c74446136d8f23c934f1304ca8349eab6d3). It adds a pinned, read-only replay against [PR Guard](https://github.com/anvithagowda098/pr-guard) at `f9c9c3d109fb75c1e2e7fcd61a709867883666a0`. Two routed 77003 raw responses were rejected; the pinned app `runCheck` then used captured 77010 and 5530 fallbacks. The app policy returned BLOCK on both (six HIGH package advisories; two CRITICAL code findings after local-rule corroboration). FALSUM's gate on the raw routed arrays returned REVIEW / `NO_VALID_ANSWER` 2/2, with no security clearance. [Exact-head PR workflow 46521679337](https://github.com/Iniwura/falsum/actions/runs/46521679337) and [Foundation suite 46521679403](https://github.com/Iniwura/falsum/actions/runs/46521679403) passed; aggregate artifact [15427152262](https://github.com/Iniwura/falsum/actions/runs/46521679337/artifacts/15427152262), SHA-256 `1e4113ac4e06019fb0f832303c150f39667b5c1027a77f6ba9ed52179ca915f9`. This is retrospective compatibility, not human gold, accuracy, adoption, independent reproduction or Ranking use.
- Phase5EG reporting correction: the first PR #240 aggregate used an over-strong `exact_policy_agreement` label for distinct raw-route decisions (PR Guard REJECT vs FALSUM REVIEW). Follow-up PR #243 changes the field to `both_withheld_clearance_on_raw_route` and bumps the report schema to v2. Both systems withhold raw-route clearance; this is not exact policy agreement. The direct fallback/BLOCK result remains PR Guard's own pipeline. No case result or score changed.
- [PR #243](https://github.com/Iniwura/falsum/pull/243) merged as [`2fd8c36`](https://github.com/Iniwura/falsum/commit/2fd8c366f1aa418b3382a4e6b3ccb335a3fb5217). The corrected Phase5EG report schema v2 passed [exact-head run 46523160478](https://github.com/Iniwura/falsum/actions/runs/46523160478) on `81762c9216b671ecdbda6467eda7dd5a605cb2bc`; artifact [15427074575](https://github.com/Iniwura/falsum/actions/runs/46523160478/artifacts/15427074575), SHA-256 `ec4f48ea552b982b88cd60a452deca76ffe7ac11e03375c6907950ea106186cb`. Foundation [46523160389](https://github.com/Iniwura/falsum/actions/runs/46523160389), Phase5DG [46523160326](https://github.com/Iniwura/falsum/actions/runs/46523160326), Phase5DO [46523160466](https://github.com/Iniwura/falsum/actions/runs/46523160466), Phase5E [46523160428](https://github.com/Iniwura/falsum/actions/runs/46523160428), Phase5DR [46523160348](https://github.com/Iniwura/falsum/actions/runs/46523160348), Phase5CE [46523160333](https://github.com/Iniwura/falsum/actions/runs/46523160333), Playwright [46523160473](https://github.com/Iniwura/falsum/actions/runs/46523160473), counterfactual [46523160372](https://github.com/Iniwura/falsum/actions/runs/46523160372) and official-data diagnostic [46523160572](https://github.com/Iniwura/falsum/actions/runs/46523160572) all passed. Vercel preview remained rate-limited by the free-tier build cap; no paid upgrade.
- [PR #219](https://github.com/Iniwura/falsum/pull/219) merged a source-bound Axios version-claim correction. Its 28/28 checks verify one genuine outside counterexample; they are not broad accuracy or adoption.
- [PR #233](https://github.com/Iniwura/falsum/pull/233) merged a nine-record source-disjoint VulnSage availability audit. All nine records had zero model-output coverage and no human reference answers.
- RealVuln's maintainer merged the deterministic maximum-matching correction after [issue #68](https://github.com/kolega-ai/Real-Vuln-Benchmark/issues/68) and [upstream PR #70](https://github.com/kolega-ai/Real-Vuln-Benchmark/pull/70). This is genuine external benchmark impact, not Telegraph ranking improvement.

## Negative results and limitations

- RealVuln: 26 human-authored Python targets, 51 actual reports, 1,016 normalized findings, four original order-sensitive matrices, zero candidate improvement. The candidate ties original published F3 on all 51 and beats sorted greedy in exactly one case. One missing report was excluded. Do not expand this unrelated corpus solely for points.
- Truvian: one external app negative case, exact REVIEW agreement 1/1, invalid/incomplete response schema, no target basis, no security clearance.
- ResQ: owner-run compatibility only. No independent developer reproduction or maintainer acceptance.
- PR Guard: two retrospective app fixtures only. The pinned app's own fallback pipeline works on these captures; no human reference answers or independent adjudication exist. One attempt to report the result on [official issue #187](https://github.com/telegraphprotocol/bounties/issues/187) was denied with HTTP 403 (Resource not accessible by integration); no comment was posted and no alternate identity or repeat attempt was used.
- Telegraph material: global pool counts and eligible rows do not prove FALSUM row-level Ranking use. Official docs describe Testing/Ranking separation and no public per-row use-record endpoint.
- Internal data preflight: six candidate training pairs, one reused rejected answer (16.7%, above the local 2% cap), and a local minimum of 50 pairs. Official gate did not run; model training was not authorized.
- NVD Phase5DI v1: exact raw-response replay failed all 15 digests; zero provider comparisons ran. v2 is separate and still needs an authorized manual Actions dispatch. Do not relax v1 hashes.

## Critical external gates

1. Qualified independent AppSec adjudication of the frozen 14-pair candidate packet and/or 39 ResQ source-pointer findings. Disclose prior exposure; preserve dissent and abstentions. No independent gold is established.
2. Independent Solana developer reproduction of the pinned ResQ workflow. Owner-run CI is not independent.
3. Licensed, independently authored, source-disjoint `SECURITY_REVIEW_GENERAL` responses with human reference answers. The current six-pair packet is insufficient.
4. Authoritative Telegraph reconciliation of the Judgment/Hybrid class conflict. No package build or registration beforehand.
5. Organizer/validator confirmation of actual Ranking-material use. Public aggregate endpoints do not expose row-level use.
6. External feedback on PR Guard issue #187 is permission-blocked: the connected GitHub integration returned HTTP 403 on the one permitted comment attempt. Do not retry through another identity or bypass permissions.

## Next execution order

1. Work only on tasks that can materially change a fixed rubric category. Do not repeat status audits, add isolated tests for points, or expand unrelated scanner corpora.
2. Secure and freeze the licensed paired same-Intent cohort before candidate changes. If unavailable, validate ingestion on authentic records and state the missing reference dependency.
3. Pursue independent AppSec and Solana review only through genuine existing discussions. No spam, impersonation or permission bypass. Silence is not adoption.
4. Keep the class conflict and Ranking-use limitation explicit. Off-network compatibility is not network scoring improvement.
5. Update this handoff and scorecard after substantive results. Change the score only when evidence justifies it.

## Open work to inspect

- [PR #223](https://github.com/Iniwura/falsum/pull/223) and [PR #222](https://github.com/Iniwura/falsum/pull/222): separate Phase5DI v2 capture and v1 raw-response drift diagnosis.
- [PR #217](https://github.com/Iniwura/falsum/pull/217), [PR #224](https://github.com/Iniwura/falsum/pull/224), [PR #228](https://github.com/Iniwura/falsum/pull/228): ResQ review queue and triage; findings remain unadjudicated.
- [PR #207](https://github.com/Iniwura/falsum/pull/207) and [PR #204](https://github.com/Iniwura/falsum/pull/204): EvalPool snapshot probes; aggregate status is not row-level Ranking use.
- [PR #184](https://github.com/Iniwura/falsum/pull/184): Phase5DI v1 exact NVD replay; 0/15 source digests matched.
- [PR #167](https://github.com/Iniwura/falsum/pull/167) and [PR #160](https://github.com/Iniwura/falsum/pull/160): negative benchmarks; preserve results, do not tune on holdouts.
- [PR #29](https://github.com/Iniwura/falsum/pull/29): historical demo-capture work, not a current demo.

Re-fetch open PRs and exact heads before acting. Do not merge unrelated drafts without exact-diff review and checks.

## Safety and deadline

No official submission, external demo publication, deployment, payment, paid call, wallet action, signature, transaction, secret exposure or external account-setting change is authorized. No demo below 90/100. At the 1 December 2026, 23:59 UTC deadline, if the score remains below 90, stop hackathon-specific work and report the shortfall. Do not continue beyond the deadline without new permission.

Recording has not been attempted because the threshold is unmet. If the threshold is later met and recording is unavailable, disclose that and provide a runnable walkthrough plan rather than claiming a recording exists.


### Sireadell's same-Intent evaluation-material lead — permission blocked (30 November 2026)

The Mission 14 thread records Sireadell's report of 498 `SECURITY_REVIEW_GENERAL` rows sourced from public records (GitHub Advisory Database via OSV), with no model-written answers and a source URL on every row. The contributor also published aggregate submission readbacks and adapter references. This is a promising same-Intent source lead, **not** a license grant, independent adjudication, or proof that the answer/reference text may be reused.

- Existing discussion: [Mission 14 #202](https://github.com/telegraphprotocol/bounties/issues/202) (Sireadell's 18 November Evaluators progress and submission comments).
- Public adapter repository inspected: [Sireadell/telegraph-adapters](https://github.com/Sireadell/telegraph-adapters). Its visible root contains a README and adapter files, not the underlying evaluation rows or a root LICENSE. The README describes the adapters, not a grant to reuse the EvalPool material.
- On 30 November, one narrowly scoped request for explicit permission or an applicable license, a small sanitized source-disjoint subset, attribution terms, and confirmation of rights in the reference text was attempted in the existing Mission 14 discussion. GitHub returned **HTTP 403 — Resource not accessible by integration**. No comment was posted.
- No EvalPool rows were fetched, copied, transformed, or used. No benchmark was run. Do not reuse this material unless the contributor provides clear permission/licensing and confirms they control the relevant rights, including any third-party response payloads.

**Score impact: none.** If permission becomes available, freeze source identities, inclusion rules and splits before any candidate change; compare verdict-only, a credible context-aware checker and FALSUM on identical inputs. Otherwise continue with the validated public-source ingestion harness and preserve the missing-reference blocker.


### Phase5DP official adapter-kit class patch — exact-head replay (30 November 2026)

The existing Foundation run on this handoff branch executed the frozen 18-family patch proposal against the exact pinned official sources:

- [Foundation run 46532472193](https://github.com/Iniwura/falsum/actions/runs/46532472193), Phase5DP job completed successfully.
- [Aggregate patch artifact 15431953306](https://github.com/Iniwura/falsum/actions/runs/46532472193/artifacts/15431953306), ZIP SHA-256 `90da55964f25924822acd3209fc32b452fdd376da958e48b82548a6607549f22`.
- Frozen roster: all 18 mismatches in the 31-family adapter whitelist; two correctly classified Hybrid controls preserved; 97 other on-network Judgment/Hybrid families remain outside the whitelist.
- Proposed map: 29 Judgment / 2 Hybrid, with the whitelist still 31. The patch applied to a disposable checkout; official Go catalog and adapterbuild tests passed, and `cmd/adapterbuild` built.

This remains an unadopted local patch proposal. The public official repositories are still at bounties `d0789fe004372341bf53121e9468ee66bd8bd0b2` and telegraph-wasm-baseline `a2f02cd52bff4e2969d5db01658806a2daa22cf5`; no maintainer reconciliation or upstream write is available. Do not register a FALSUM package while the live Judgment / offline Hybrid conflict persists. **Score impact: none.**

### Phase5DG source-availability audit — provider comparison still blocked (30 November 2026)

The exact-head [Phase5DG run 46532472172](https://github.com/Iniwura/falsum/actions/runs/46532472172) authenticated 15 CVEproject records and received all 15 NVD records for the frozen cohort. The aggregate result is:

- 11 KEV members; only 1 has an NVD-primary CVSS v3.1 metric (1/11, 9.09%).
- Four non-KEV controls; all four have an NVD-primary metric (4/4).
- Five of 15 records have an NVD-primary v3.1 metric; ten do not provide one.
- One NVD-versus-other-source score disagreement; four preobserved NVD controls match 4/4.
- Telegraph reference projection coverage is 5/15 (33.3%).
- Decision: `SOURCE_AUDIT_COMPLETE_PROVIDER_BENCHMARK_BLOCKED`.

[Aggregate artifact 15431669201](https://github.com/Iniwura/falsum/actions/runs/46532472172/artifacts/15431669201), ZIP SHA-256 `7fd9f11296b60238f1de3cfd1379ea197c53197f36355026a6149cb8be136049`.

This is a source-availability audit on the frozen cohort, not a new holdout, provider comparison, human reference set, or measured improvement. It explains why the exact 15-case provider benchmark cannot be completed from the retained source projection. No source hash was relaxed and no provider inference was run. **Score impact: none.**


### Second independently authored Truvian SECURITY_REVIEW_GENERAL run (30 November 2026)

The exact-head [Phase5CE replay, workflow 46532873305](https://github.com/Iniwura/falsum/actions/runs/46532873305), fetched and verified Truvian's newly published memo `KCuNceVo` from its source-pinned run at Truvian commit `27ea786b200be3784dcca29aa743d0ea306dac2e`.

- External app input: UNI on Ethereum, issuer Uniswap Labs; the app bought `SECURITY_REVIEW_GENERAL` from TxLens for $0.02 in test USDC, paid by Truvian.
- The external run recorded `security.not_examined` and chose REVIEW.
- FALSUM replay chose REVIEW; exact app/FALSUM disposition agreement: 1/1.
- The existing memo signature was verified through Truvian's documented free, non-mutating verification endpoint. FALSUM made no ask, payment, provider call, wallet action or signature.
- [Aggregate artifact 15431103457](https://github.com/Iniwura/falsum/actions/runs/46532873305/artifacts/15431103457), ZIP SHA-256 `f93a7ad22d3e23eb122669f2af60b90b077e666a593e7480ccfb6e1f926a3a7d`.

This is a second external-app compatibility case, not a human gold label, blind holdout, accuracy estimate, independent reproduction of FALSUM, adoption, or proof of Ranking use. It repeats the no-examination failure class with a different published run/provider; do not count it as broad failure-mode coverage. **Score impact: none.**

### Phase5DO real-source ingestion — provider benchmark not available

The exact-head [Phase5DO workflow 46532873322](https://github.com/Iniwura/falsum/actions/runs/46532873322) completed the frozen 15-record `VULNERABILITY_TRIAGE` source ingestion:

- CISA KEV records verified: 15/15.
- CVEproject records verified: 15/15.
- Multi-source CVSS v3.1 records verified: 15/15.
- EPSS values available: 15/15.
- Known ransomware campaign use: 1 Known, 14 Unknown.
- Decision: `NO_PROVIDER_BENCHMARK`.

[Aggregate artifact 15432258869](https://github.com/Iniwura/falsum/actions/runs/46532873322/artifacts/15432258869), ZIP SHA-256 `5e74b9d36ead2c664dec7da8f1b8d58a5780f328b4fd9467e0964722b4aeb883`.

This is real-source ingestion and provenance verification, not a new source-disjoint holdout, provider answer comparison, human adjudication, or measured improvement. It must not be confused with Phase5DG's separate NVD-primary metric coverage of 5/15; multi-source CVSS availability does not mean NVD-primary coverage. **Score impact: none.**
