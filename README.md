# FALSUM
**Evidence-bound security intelligence and agent commerce assurance**

Telegraph Season II · Evaluators and Apps · `SECURITY_REVIEW_GENERAL` (`SECURITY_REVIEW` family)

[Public evidence workbench](https://falsum-evidence-lab.vercel.app/witness/) · [Application evidence](https://falsum-evidence-lab.vercel.app/applications/) · [Competition package](https://github.com/Iniwura/falsum/blob/63d8e031d2837d804c84b5b633916c73436d3908/docs/HANDOFF/FALSUM_FINAL_COMPETITION_PACKAGE_2026-12-02.md) · [Final judge audit](docs/H2_FINAL_WINNER_BENCHMARK_AUDIT_2026-12-02.md)

FALSUM checks whether security-review claims agree with authenticated source evidence. It separates supported claims, contradictions and insufficient evidence, rather than treating a confident answer or paid receipt as security clearance. The entry is **evaluation material**, not a registered network scoring adapter. The owner submitted 20 evaluation contribution rows and one Apps entry covering six commercial workflows on December 7, 2026 (owner-provided portal confirmations). Organizer acceptance, eligibility of supplemental work and actual ranking use are not established.

## Quick start

| Review track | Public workbench | Video | Evidence snapshot |
|---|---|---|---|
| Evaluators | [Witness](https://falsum-evidence-lab.vercel.app/witness/) | [Demo on X](https://x.com/saitama_xc/status/2129658082917745083) | [Frozen evaluator](https://github.com/Iniwura/falsum/commit/8760bdf222253130b47f78af5f315ecf035d9705) |
| Apps | [Applications](https://falsum-evidence-lab.vercel.app/applications/) | [Demo on X](https://x.com/saitama_xc/status/2129659188020400590) | [Supplemental commercial evidence](https://github.com/Iniwura/falsum/tree/7d020b1dcf9ff865a31469c7a4cbc4284c0db5ef) |

1. Open the [interactive witness](https://falsum-evidence-lab.vercel.app/witness/): change the source revision or claim and inspect the recorded evidence. These are precomputed source-backed results, not live AI inference.
2. Inspect [measured application results](https://falsum-evidence-lab.vercel.app/applications/) and the evidence links below.
3. Reproduce the bounded checks on the pinned evaluator release, without a wallet, credentials or payment.

## What is verified

| Evidence | Result | Boundary |
|---|---|---|
| [Final correction / PR #263](https://github.com/Iniwura/falsum/pull/263) | HTTP error response closed; regression added | Tested backend `8760bdf` |
| [Foundation CI](https://github.com/Iniwura/falsum/actions/runs/46899612112) | 1,928 reported tests per Python 3.11/3.12/3.13; 10 skipped, zero failures | Not independent accuracy |
| [Rust advisory intervals](https://github.com/Iniwura/falsum/actions/runs/46629140614) | 13/188 → 188/188 reference agreement | Retrospective; includes appropriate unknowns |
| [Dependency review](https://github.com/Iniwura/falsum/actions/runs/46787745357) | 17/21 → 21/21 paired source-only comparison | Observed cohort; not general semantic accuracy |
| [External npm comparison](https://github.com/Iniwura/falsum/actions/runs/46885034105) | FALSUM and safedeps both 13/13 | Tie; 12 PyPI cases held by this module |
| [Independent feedback](https://github.com/Iniwura/falsum/issues/113) | Public critique; attributable Codex-assisted 23/23 reproduction identified cleanup issue | Not independent human gold or customer adoption |
| [Telegraph signal evidence](https://github.com/Iniwura/falsum/actions/runs/46740454008) | Testnet signal commitment recomputed and payment corroborated | Base Sepolia test USDC; Miner identity mapping incomplete |
| [ACP Job 83120](docs/PHASE5BS_ACP_LIVE_JOB_83120.md) / [Mission #08 evaluator](docs/PHASE5BH_MISSION08_ACP_EVALUATOR.md) | Buyer-side evaluator accepts correct provider fulfilment, rejects incorrect delivery and holds incomplete delivery | Underlying Telegraph report is REJECT; correct provider delivery is ACCEPT; two counterfactuals; no independent customer adoption |
| [Solana developer consumer](https://github.com/Iniwura/falsum/actions/runs/46787745557) / [invoice replay](https://github.com/Iniwura/falsum/actions/runs/46787745514) | Historical transfer corroboration; duplicate signature reuse rejected | Read-only, synthetic invoices, trusted local DB |

## Install and reproduce

FALSUM is a Python 3.11+ package (`falsum-eval`) with a local CLI and a static evidence workbench. For a local demonstration, clone the repository, create a virtual environment and install the package. Run `falsum --help` or `falsum judge-demo`. The pinned evaluation reproduction below uses a detached checkout to preserve the exact competition source.


```bash
git clone https://github.com/Iniwura/falsum.git
cd falsum
git checkout --detach 8760bdf222253130b47f78af5f315ecf035d9705
python -m pip install -e .
python -m unittest discover -s tests -p test_answer_claims.py -v
python -m unittest discover -s tests -p test_solana_payment_evidence.py -v
python -m unittest discover -s tests -p test_solana_invoice_evidence.py -v
python -m unittest discover -s tests -p test_solana_dependency_source_review.py -v
```

Python 3.11+; 3.13 recommended. Install only the declared project dependencies. The tests are local; optional historical replays require public network access, not payment. The [competition package](https://github.com/Iniwura/falsum/blob/63d8e031d2837d804c84b5b633916c73436d3908/docs/HANDOFF/FALSUM_FINAL_COMPETITION_PACKAGE_2026-12-02.md) gives exact commands, source pins, artifact links and expected outputs.

## Commercial workflows (recorded evidence)

The six selected workflows are documented in [PR #271](https://github.com/Iniwura/falsum/pull/271), a separate, unmerged supplemental snapshot. Post-cutoff executions are dated and eligibility is unconfirmed. This is recorded evidence, not live paid inference.

| Mission | Recorded result | Primary boundary |
|---|---|---|
| 01 Exchange | Listing risk: REJECT_OR_ESCALATE | No listing clearance; same-slot and risk-domain evidence incomplete |
| 02 Stablecoin | Five historical purchases, three internal agents | 0.01 TEST_USDC strictly settlement-verified; 0.04 capture-HOLD |
| 08 ACP | Correct fulfillment ACCEPT, incorrect control REJECT, incomplete control HOLD | Two owner-controlled mainnet jobs; underlying intelligence REJECT; residual attribution and completion-reason bytes unresolved |
| 09 Personal Agent | HOLD_SCHEMA_INCOMPLETE; three subsequent cycles without additional paid posts | No independent customer or external agent adoption established |
| 10 Model Economy | Two matched paid answers, one advisory-level verified correct; 0.02 TEST_USDC per verified correct answer | No provider ranking or deployed applicability |
| 14 Web3 Native and DeFi | NVD severity 8.8; authorized offline applicability; HOLD, no payout | Capture incomplete; no deployed asset or automatic remediation |

[Commercial completion matrix](https://github.com/Iniwura/falsum/blob/7d020b1dcf9ff865a31469c7a4cbc4284c0db5ef/docs/HANDOFF/FALSUM_MISSION_COMPLETION_MATRIX_2026-12-05.md) · [ACP settlement evidence and limitations](https://github.com/Iniwura/falsum/blob/7d020b1dcf9ff865a31469c7a4cbc4284c0db5ef/docs/MISSION08_FINAL_ACP_EVIDENCE_CLOSURE_2026-12-05.md) · [Release evidence index](docs/COMPETITION_EVIDENCE.md)

Seven scoped Telegraph testnet purchases total 0.07 TEST_USDC (historical purchases reused across workflows are not double counted). Separately, two owner-controlled ACP Base Mainnet jobs were funded with 0.02 USDC; observed provider payouts total 0.018 USDC, with 0.002 USDC residual outflows not attributed as fees. No independent customer adoption, production profitability or automatic settlement authority is established.

## Architecture

[Architecture](docs/ARCHITECTURE.md) · [Evidence format](docs/EVIDENCE.md) · [Agent integration](docs/AGENT_EVIDENCE_HEARTBEAT.md) · [Contributing](CONTRIBUTING.md) · [Security policy](SECURITY.md)

- Python evidence validation: bounded claim extraction, OSV and reviewed advisory version applicability, original source/receipt binding.
- Static web evidence: deterministic build with pinned, recorded data; historical synthetic cases and negative model experiments clearly separated.
- Commercial verification: Solana native payment evidence and local transactional invoice binding; live self-controlled ACP Job 83120, Telegraph purchase evidence and a buyer-side Mission #08 provider-fulfillment evaluator.
- Reusable developer CI and material contribution; no registered scoring adapter or automatic money movement.

## Limits and final status

FALSUM does not claim exploitability, complete vulnerability recall, general evaluator superiority, an active network ranking effect, independent expert gold, autonomous paid customer demand or customer adoption. The final external comparison tied a baseline in its supported scope. The earlier paid-response experiment lost coverage to a stronger baseline; [negative results and residual technical findings](docs/H2_FINAL_WINNER_BENCHMARK_AUDIT_2026-12-02.md) remain public. The previous engineering assessment is an internal estimate only, not an organizer score.

The evaluator source is frozen at [`8760bdf`](https://github.com/Iniwura/falsum/commit/8760bdf222253130b47f78af5f315ecf035d9705); this presentation refresh does not change its decisions. Both submissions and public video posts were completed by the owner; no official judging result is established. The December 7 Applications presentation change is separately recorded in [PR #272](https://github.com/Iniwura/falsum/pull/272); it does not change the frozen evaluator. See the [release evidence index](docs/COMPETITION_EVIDENCE.md). The [historical full README](https://github.com/Iniwura/falsum/blob/8760bdf222253130b47f78af5f315ecf035d9705/README.md) preserves every earlier phase, result, command and citation. Historical status statements are not current claims.

## Contributing and security

See [CONTRIBUTING.md](CONTRIBUTING.md) for reproducibility and review requirements, and [SECURITY.md](SECURITY.md) for vulnerability reporting. The source code is released under the [MIT license](LICENSE); third-party fixtures and records retain their original terms.


## Historical records

The [complete pre-cleanup README](https://github.com/Iniwura/falsum/blob/fe1b7f421d8996a3744d882d970aceb1aea4d96e/README.md) preserves the full historical development record and all prior disclosures verbatim. The [repository closeout inventory](https://github.com/Iniwura/falsum/blob/fde2ad7e3beb83f1c440341a9910ef4943a25313/docs/HANDOFF/REPOSITORY_CLOSEOUT_2026-12-07.md) records hygiene findings, protected refs and safe archival criteria. No historical benchmark, evidence artifact or negative result was removed.



<details>
<summary>Historical development record, original disclosures and compliance gates (through 29 November; current status is above)</summary>

All statements below are historical checkpoints. In particular, the earlier scores, deadlines, prepare-only ACP status and paused-demo instructions do not supersede the current December 7 closeout. Original disclosure wording is retained for reproducibility and release integrity.


> **Historical development reference:** the [archived handoff](https://github.com/Iniwura/falsum/blob/fde2ad7e3beb83f1c440341a9910ef4943a25313/docs/HANDOFF/README.md) describes the original development process. Current contributor guidance is in [CONTRIBUTING.md](CONTRIBUTING.md).

## Reopened Evaluators excellence sprint — 27 November 2026

Use the [final judge experience](docs/H2_FINAL_JUDGE_EXPERIENCE_2026-11-27.md),
then the [correct Evaluators rubric and strict assessment](docs/H2_FINAL_STRICT_SCORE_2026-11-27.md)
and [submission package](docs/H2_FINAL_SUBMISSION_PACKAGE_2026-11-27.md).
The fresh public-provider holdout is reproducible with no wallet, token or
payment: it authenticates a frozen Django 3.2.0 capture and a zero-reference
lodash 4.18.1 capture selected before response inspection. The active pre-demo
gate remains the fixed five-category internal rubric at **78/100**: technical
19/20, evaluation coverage/originality 17/20, measured improvement 13/20,
evidence/reproducibility 18/20, and ecosystem impact/adoption 11/20. The
separate **84/100** judge-style audit uses the Evaluators-specific weighting;
the earlier **96/100** is a historical readiness assessment. Neither replaces
the fixed 78/100 sprint score or represents an organizer score. No official
organizer score is available. See the [current pre-demo scorecard](docs/FALSUM_PREDEMO_SCORECARD_2026-11-29.md).
Independent adoption, expert AppSec gold, current paid execution and final
owner-controlled form actions remain unverified.

The latest [Phase5DC ResQ Solana source replay](docs/PHASE5DC_RESQ_SOLANA_SOURCE_REPLAY_RESULTS_2026-11-29.md)
scanned 20 Apache-2.0 Rust source files across three real ResQ program crates.
Original and Phase5DA-patched SolSec emitted the same 39 unadjudicated findings
(30 integer_overflow, 8 missing_signer_check, 1 unchecked_account), with zero
added or removed. The run also found a static Anchor.toml / declare_id! mismatch
for resq_airspace (45-character config ID / 33 decoded bytes vs 44-character
source ID / 32 bytes); this is a likely configuration blocker, not a confirmed
production outage or security vulnerability. No external files were changed.
See [PR #174](https://github.com/Iniwura/falsum/pull/174) and
[exact-head CI](https://github.com/Iniwura/falsum/actions/runs/46227669774).
A two-line local [Anchor program-ID patch proposal](docs/PHASE5DC_RESQ_ANCHOR_ID_PATCH_PROPOSAL.md)
was separately verified on a disposable clone: the proposed config matches all
three source IDs and decodes to 32 bytes. It has not been submitted to ResQ;
no Anchor build/deployment or maintainer confirmation exists. See
[patch verification](https://github.com/Iniwura/falsum/actions/runs/46228385962).

The new [Phase5DD source-bound Anchor program-ID audit](docs/PHASE5DD_ANCHOR_PROGRAM_ID_AUDIT.md) checks seven programs across 14 localnet/devnet entries in two pinned Apache-2.0 Solana workspaces. It reproduced 12 matching entries and two mismatches for the same ResQ airspace ID; all eight RoundFinancial entries matched. Its Rust declaration lexer now ignores comment/string lookalikes and requires one plain unescaped `declare_id!` literal; 13 focused tests and all 18 PR workflows passed on the final head. The live SECURITY_REVIEW_GENERAL projection is one program-level `Needs changes` configuration finding, not a vulnerability claim. [PR #178](https://github.com/Iniwura/falsum/pull/178) · [final exact-head run 46231199019](https://github.com/Iniwura/falsum/actions/runs/46231199019) · [aggregate artifact 15298066761](https://github.com/Iniwura/falsum/actions/runs/46231199019/artifacts/15298066761). This is owner-run static configuration evidence, not independent adoption or ranking use; no score increase is claimed.

The latest [Phase5DB SolSec regression report](docs/PHASE5DB_AIOILSHIELD_SOLSEC_HELDOUT_RESULTS_2026-11-29.md)
replayed original and patched SolSec 0.2.1 on 26 source-disjoint MIT-licensed
Solana files: 20 findings were identical (12 integer_overflow, 8
unchecked_account), with zero added or removed. The corpus labels are not gold,
there are no reentrancy findings in this slice, and no accuracy or adoption
claim is made. See [PR #172](https://github.com/Iniwura/falsum/pull/172) and
[exact-head CI](https://github.com/Iniwura/falsum/actions/runs/46227035373).
Official [bounty #96](https://github.com/telegraphprotocol/bounties/issues/96)
and [INTENTS.md](https://github.com/telegraphprotocol/bounties/blob/main/docs/INTENTS.md)
map `SECURITY_REVIEW_GENERAL` to the `SECURITY_REVIEW` family. The new
[cross-source measurement audit](data/phase5bl-cross-source-measurement-discrimination.json)
adds two weaker-policy contrasts, a competent-baseline tie, and preserves the
verdict-only tie; it does not claim maintainer acceptance or adapter registration.
The historical [Phase5BM independent balanced holdout](data/phase5bm-independent-balanced-holdout-result.json)
remains preserved. The corrected [Phase5BN holdout](data/phase5bn-corrected-independent-holdout-result.json)
freezes 24 registry-backed cases and labels from `packaging==26.4` and
`semver@7.8.6` before FALSUM execution: FALSUM is 22/24 versus 24/24 for the
external resolver, with 48 meaningful competing answers and computed
index/position/token leakage checks. No paid transaction is required.

The [Phase5BO semantic audit](docs/PHASE5BO_ECOSYSTEM_SEMANTICS.md) is a
separate improvement: it resolves the legacy/prerelease abstentions with
ecosystem-native PEP 440 and SemVer rules, exercises disjoint and unsupported
ranges, retains immutable PyPI/npm registry snapshots, and evaluates complete
answer claims/actions. It covers 14 cases (12 additional unseen) with 14/14
candidate decisions and 14/14 structured claim/action selections. The option
prose is display-only and is not natural-language answer scoring. These
regression results do not
automatically add score points or establish external validation. Its hosted
[three-version replay](https://github.com/Iniwura/falsum/actions/runs/45976774179)
passed. The public
[production experience check](evidence/phase5bo-production-experience-check-2026-11-27.json)
read-only verified the witness and applications routes at HTTP 200; Phase5BO is
not claimed as deployed there. The final [hosted Playwright + axe inspection](https://github.com/Iniwura/falsum/actions/runs/45978583401)
captured desktop/mobile screenshots for both public routes with zero automated
axe violations.

The new [Phase5BP public-provider answer-quality audit](docs/PHASE5BP_PUBLIC_ANSWER_QUALITY.md)
checks actual claims, exact code evidence, remediation and uncertainty on six
authenticated public response blobs. It passes 18/24 integrity checks, fully
supports 2/6 actions and holds 4/6 for review. This is bounded static-pattern
evidence, not human AppSec gold or a replacement score; ACP remains suspended.

## Start here: a five-minute reproducible judge route

Run `PYTHONPATH=src python -m falsum.cli judge-demo` for one concise, no-network summary of the strongest current evidence, then use the **[five-minute public-provider reviewer route](docs/INDEPENDENT_REVIEWER_5MIN.md)**. The longer **[FALSUM judge guide](docs/H2_NOV24_JUDGE_START.md)** preserves the live original-source witness, no-key historical replays, actual failed-model baseline and remaining Season II obligations. The [latest measured application comparison](docs/PHASE5AK_EXTERNAL_LABEL_BASELINES.md) covers 129 externally labeled contracts and 202 historical purchase records. FALSUM avoids eight count-only vulnerable-label PASS predictions but ties verdict-only. Explore the [live application evidence](https://falsum-evidence-lab.vercel.app/applications/). [Public Gig Guard source-maintainer review](https://github.com/Iniwura/falsum/issues/97#issuecomment-7126424685) confirmed the historical counts and clarified the pre-request input-limit holds; the [implemented coverage taxonomy](docs/PHASE5AN_MAINTAINER_COVERAGE_TAXONOMY.md) passed all three Python versions. [Truvian Shield maintainer's public memo verification](https://github.com/Iniwura/falsum/issues/97#issuecomment-7132041935) confirmed two parsed responses; the [portable response-integrity gate](docs/PHASE5AR_TRUVIAN_RESPONSE_INTEGRITY_GATE.md) reduced unsupported clean candidates from 3/3 (verdict-only) to 0/3 on the three documented missing-code fixtures. The full 129-case comparison still ties verdict-only. [Source-backed Anjoman candidate packet](docs/PHASE5BQ_ANJOMAN_PAIR_PREPARATION.md) is deduplicated and explicitly not submitted. [Public growth evidence and dated updates](docs/H2_VERIFIED_GROWTH_EVIDENCE.md). Production checkpoint `52fc6557` READY; official entry **not submitted**.

## Solana / Anchor evaluation coverage

The current Anjoman candidate work is the V2, exact-schema, generated/unverified
packet described in [PHASE5BQ_ANJOMAN_PAIR_PREPARATION.md](docs/PHASE5BQ_ANJOMAN_PAIR_PREPARATION.md);
it remains explicitly not submitted.

[Verified Solana Anchor advisory material](docs/PHASE5AU_SOLANA_ANCHOR_EVIDENCE.md) authenticates three original Git sources and matches all 12 constructed target/version queries versus three for a citation-only baseline. [Original-source CI](https://github.com/Iniwura/falsum/actions/runs/45489641572) passed. A correct range-aware baseline would be equivalent. No model accuracy or Solana deployment claim. [Original upstream Rust runtime replay](https://github.com/Iniwura/falsum/actions/runs/45490186795) separately confirmed four fixed-revision passes and exactly one expected affected-revision assertion failure, with the three remaining controls passing. [Reproduce](docs/PHASE5AV_SOLANA_ANCHOR_RUNTIME.md).

## ACP Mission #08 — live self-controlled job and evaluator bridge

[Job 83120](docs/PHASE5BS_ACP_LIVE_JOB_83120.md) records the completed Base Mainnet ACP v2 lifecycle using separately registered FALSUM Buyer and FALSUM Provider agents under the same owner: 0.01 USDC escrow funded and 0.009 USDC observed at the provider. The purchased Telegraph report used 0.01 test USDC on Base Sepolia; the networks and payment legs are distinct.

[Phase5BB–Phase5BG](docs/PHASE5BB_ACP_SECURITY_ACCEPTANCE.md) provide the bounded source evaluator, buyer-history adapter, provider preparation/event handling and strict Telegraph-to-ACP evidence binding. [Phase5BH](docs/PHASE5BH_MISSION08_ACP_EVALUATOR.md) adds the buyer-side job-fulfillment decision: the underlying Telegraph report is REJECT, but FALSUM Provider's accurate delivery is ACCEPT; an incorrect provider submission is REJECT and an incomplete submission is HOLD. The correct case reuses the supplied live provider deliverable; incorrect and incomplete cases are counterfactuals, not extra paid jobs. The evaluator is pinned to one advisory and is not a general-purpose due-diligence semantic auditor.

The live-capture verifier must be run against the owner's original evidence directory to regenerate the replay artifact and preserve the historical deliverable bytes. This is a self-controlled demonstration, not independent customer adoption or an autonomous production service. No new wallet, signer, payment, Telegraph purchase, ACP job or escrow funding is required for the replay.

## What FALSUM does, and does not yet do

FALSUM publishes reproducible **security-review evaluation material**: immutable source/review evidence, benchmark cases, negative model results, and bounded advisory-reference checks. The original lodash `4.17.15` six-advisory verifier is a **fixed historical snapshot**. A newer, separate per-reference evaluator adds authenticated Axios/Rack evidence across npm and RubyGems. Neither is a comprehensive package scanner, a validated general-purpose security evaluator, or an approved network scoring service. Broader generalization and expert validation remain [tracked in Issue #89](https://github.com/Iniwura/falsum/issues/89).

**Windows reviewer correction (Phase 5AE):** the repository enforces LF working-tree bytes via [`.gitattributes`](.gitattributes), because the pinned Git blob hashes must reproduce even with Git for Windows `core.autocrlf=true`. The [Windows Git checkout regression](.github/workflows/windows-lf-original-source-replay.yml) and [technical response](docs/PHASE5AE_WINDOWS_EXTERNAL_REPRODUCIBILITY.md) test the originally reported failure without weakening original byte-identity verification. Author-run CI is not an independent developer review.

## Phase 5AG: reviewed per-reference decisions across two package ecosystems

[Source-backed multi-ecosystem evaluator](docs/PHASE5AG_MULTIECOSYSTEM_REVIEWED_REFERENCE_EVALUATOR.md) adds a **separate**, offline classification mode for npm/axios and RubyGems/rack using **three complete GitHub-reviewed advisory blobs** authenticated against exact original Git identities. Its source roster and **13 constructed expected cases** were frozen before implementation. The new engine returns `VERIFIED_APPLICABLE`, `VERIFIED_INAPPLICABLE`, `UNKNOWN_SOURCE` or `INSUFFICIENT_EVIDENCE` per reference. It handles multiple numerical version intervals and CVE aliases, and fails closed on unsupported prerelease comparisons, tampering, ambiguous duplicates and missing evidence. Linux Python 3.11–3.13 and Windows reproducibility are CI-gated.

Run from the repository root after setting `PYTHONPATH=src`:

```bash
python -m falsum.cli review-verified-references --ecosystem npm --package axios --version 1.5.0 --reference GHSA-wf5p-g6vw-rhxx --out my-reviewed-reference.json
```

**This expands authenticated source coverage, not independent accuracy or deployment claims.** The 13 labels are constructed, no new real Miner result was evaluated, the upstream snapshots are not a current complete advisory feed, and no security clearance, human AppSec gold, external adoption or improved Telegraph ranking is proved.

## Phase 5AF: challenge the evidence rather than merely re-run it

The [public reviewer guide](docs/INDEPENDENT_REVIEWER_START_HERE.md) now provides executable direct-vs-routed and single-byte source-tamper counterexamples. Critical reviewer CI actions are pinned to immutable SHAs; source dependency changes trigger the replay check. The Windows hash failure originally reported by an outside reviewer remains fixed.

## Phase 5AD: a developer challenged source routing — fix the real defect

A technical review supplied by a developer outside FALSUM correctly identified an important **future-input** bug: a canonical request body plus matching receipt Intent can be sent via either Telegraph's network-routed `/engine/v1/ask` **or** direct `/engine/v1/ask/{minerId}` endpoint. The original Phase 5AB logic classified only by body+receipt. [Phase 5AD](docs/PHASE5AD_EXTERNAL_REVIEW_TRANSPORT_AND_IDENTITY.md) now validates the **exact Git-authenticated original capture's recorded URL** before allowing a routed label, and separately records receipt's onchain registration ID vs. the response's Miner ID without inventing an identity mapping.

The original twelve upstream captures record **two general-route URLs and ten direct Miner URLs**. Their 2/2/6/2 request/receipt partition and zero comparable same-request multi-Miner pairs remain intact. The reviewer did not perform a public independent fork Actions run, so none is claimed. Historical data authenticity is not independent proof of actual HTTP transport, onchain settlement, expert security gold or a live network ranking. Arbitrary-package/advisory evaluation remains outside the fixed six-advisory historical filter.

## Independent developer reproduction (no keys or paid requests)

The [independent reviewer start page](docs/INDEPENDENT_REVIEWER_START_HERE.md) includes a **fork-and-run public GitHub Action**, a local Python 3.11+ command sequence, expected original-source counts, a deliberately constructed application-filter example, and an [evidence-first issue form](https://github.com/Iniwura/falsum/issues/new?template=independent-public-reproduction.yml) for technical counterexamples, failures or genuine outside integration. The Action re-authenticates 12 original public receipt captures, six historical GitHub-reviewed GHSA sources and three separately frozen npm/RubyGems reviewed source blobs, including constructed cross-version uncertainty checks. It uploads only public-safe summaries and verifies that the constructed local response **does not** inherit genuine outside Miner provenance.

**Independent use is not yet verified.** Running this first-party CI or posting the issue form does not establish independent reviewer adoption, AppSec gold, a new Telegraph network evaluator, a fair Miner ranking or current advisory completeness. The project is a Telegraph Season II prize entry and encourages uncompensated, critical reproduction.

## Phase 5AB: do not rank incomparable original paid security responses

A new [original Git-source-verified receipt comparability census](docs/PHASE5AB_EXTERNAL_RECEIPT_COMPARABILITY.md) checks **12 independently published third-party security-review captures**, not just their directory names or reported paid flags. Two are explicit `SECURITY_REVIEW_GENERAL` routed requests with matching receipts, two are direct provider requests with a canonical receipt, six HTTP 200 records have **different actual receipt Intents**, and two failed requests have no successful receipt. The original set contains **zero pairs** of distinct reported Miners responding to the same exact canonical routed request. The audit therefore publishes **no same-Intent Miner leaderboard**.

Reproduce with `falsum audit-receipt-comparability --out original-receipts.json`. This audits original pinned Git bytes, not new paid requests. Receipt classifications are **not** expert security-accuracy labels, onchain settlement proof, registered network scoring, independent adoption or a fair Miner ranking.

## Phase 5AA: offline evidence-bound security-reference integration

FALSUM now supports **offline application filtering using the original six Git-blob-authenticated historical advisory source files**, without making a GitHub source request on every local decision. Run `falsum bundle-reviewed-advisories --out reviewed-sources.json` once to fetch and authenticate the exact pinned source bytes; then call `falsum filter-security-references --role direct_deps_dev_ghsa --request-json request.json --response-json response.json --reviewed-bundle reviewed-sources.json --out safe-display.json` with no network dependency for the review step. [Offline integration, trust contract and adversarial reproduction](docs/PHASE5AA_OFFLINE_REVIEWED_SOURCE_BUNDLE.md).

The historical source bundle **does not include original external Miner responses**. Offline local inputs never inherit original-Miner provenance or a current-advisory-freshness claim. This is a developer integration improvement, **not new independent adoption, a broader arbitrary-package scanner, expert AppSec gold or a registered Telegraph evaluator**. Source-bundle replay is validated in the existing Phase 5Z CI workflow.

## Phase 5Z: actionable security-intelligence consumption gate

An external application can now use FALSUM to **filter original public paid-status security Miner references before display** using independently GitHub-reviewed exact npm package/version ranges. The [actual original proof](docs/PHASE5Z_REAL_APP_ADVISORY_CONSUMPTION.md) checked **3 authenticated outside provider source captures and 6 separately maintained reviewed advisory Git files**: one generic 100-GHSA feed denied, two target-bound six-reference outputs sanitized to **five display-only references and one suppressed inapplicable reference each**. The two suppressed references point to the **same one unique GHSA**; no new security vulnerability is claimed.

[Original four-job CI verification](https://github.com/Iniwura/falsum/actions/runs/44906868471) · [Immutable original output digest and provenance](evidence/phase5z-2026-11-21-genuine-miner-advisory-consumption-output.json).

Reproduce with `falsum filter-security-references --out reviewed-advisory-display.json`. Developers can also supply local `--role`, `--request-json`, and `--response-json`, but such inputs are explicitly **not** reported as authenticated original external Miner captures.

**Scope:** This is a reusable **display-only** reference implementation with a fixed known public target. It does not approve package security, prove independent expert judgement, give a fair same-Intent Miner leaderboard, register a network evaluator, demonstrate outside adoption, or submit the hackathon entry.


## Phase 5Y: independently reviewed version ranges expose an original paid Miner false positive

[**Six immutable GitHub-reviewed security advisory records**](docs/PHASE5Y_INDEPENDENT_GHSA_VERSION_APPLICABILITY.md) were cross-checked against the **12 real advisory references** in two separately published reported-paid Miner outputs for **npm lodash 4.17.15**. Both reported Miner **190048** and Miner **77010** included **CVE-2026-2950 / GHSA-f23m-r3pf-42rh** despite the independently reviewed advisory affecting the exact **lodash** package only from **4.17.23**. Other separately named lodash subpackages have different ranges and must not contaminate the answer.

**Observed version applicability: 5/6 per original Miner, 10/12 total; 1 unique version-inapplicable advisory repeated across both.** A basic paid-success policy would display all 12. FALSUM's verified source/version filter denies the two inapplicable references and allows displaying ten other original reported references as **unverified**, not approved security guarantees.

[Original live 4/4 GitHub Actions evidence](https://github.com/Iniwura/falsum/actions/runs/44905080530) · [Six independent reviewed Git source proofs, original two outside Miner sources, and immutable artifact checksums](evidence/phase5y-2026-11-21-actual-reviewed-ghsa-version-inapplicable-miner-references.json).

**Limits:** This is meaningful **external semantic reference validity**, not complete vulnerability recall, qualified expert gold, independently confirmed payment settlement, a fair same-canonical-Intent Miner ranking comparison, network leaderboard improvement, independent FALSUM adoption or a registered scoring adapter. Both original requests were direct SECURITY_REVIEW-family GETs with slightly different payloads. No new paid Telegraph requests, demo or official submission.


## Phase 5X: three real outside Miner responses, one package target, one rejected feed

[**Three original third-party, paid-flagged public Telegraph capture records**](docs/PHASE5X_ORIGINAL_THREE_MINER_LODASH_TARGET_EVIDENCE.md) target **npm lodash 4.17.15**. FALSUM authenticated all three original public Git blobs and original receipt/signal structures. The real routed **Miner 77003** response comprised 100 unrelated GHSA records and was **rejected**; direct **Miners 190048 and 77010** returned six package/version-bound advisory references each, permitted for **unverified reference display only**. A naïve HTTP 200 / paid-status rule would accept all three. All 12 constructed identity/target tampering controls denied.

[Actual 4/4 successful original-source CI run](https://github.com/Iniwura/falsum/actions/runs/44904439815) · [Immutable original evidence artifact and Git SHA provenance](evidence/phase5x-2026-11-21-original-three-miner-target-relevance.json).

**Important:** These were the **same semantic package/version but different transport Intents**: one routed `SECURITY_REVIEW_GENERAL` and two direct `SECURITY_REVIEW` requests. This is a genuine **application target-relevance** finding, not a fair same-Intent Miner leaderboard comparison, independent advisory gold, real network ranking improvement, confirmed crypto-settled payments or proof of external FALSUM adoption.


## Phase 5W: independently published model fails original source-reasoning test

The [**real published Qwen2.5-0.5B evaluation on four new authenticated upstream security-fix projects**](docs/PHASE5W_REAL_PUBLISHED_MODEL_NEW_SECURITY_SOURCE.md) completed 24 original model forward passes on unchanged preregistered input, with the original publisher model SHA-256 verified. **The model answered ABSTAIN on all 24 prompts**: 8/24 matches to public researcher-derived references, **0/16** source-present questions correct, **0/4** complete source-and-position reversals. The disclosed synthetic source-blind baseline matched 16/24 but also 0/4 reversals.

[Original successful inference run](https://github.com/Iniwura/falsum/actions/runs/44903712350) · [Permanent original raw output and diagnostic archive SHA digests](evidence/phase5w-2026-11-21-real-qwen-new-security-source-failure.json).

These are genuine **negative model results**, not proof of improved model accuracy or Telegraph rankings. FALSUM detects the source-blind and over-abstention failure; it has not trained a superior model, gathered independent expert AppSec gold, or registered a network evaluator. The four original affected/fixed source vulnerabilities were separately reproduced under focused local historical Node execution in Phase 5V.


## Phase 5U: four new verified upstream security-fix projects

FALSUM now has [**new, project-disjoint security-review evaluation material**](docs/PHASE5U_NEW_PROJECT_DISJOINT_SOURCE_COVERAGE.md) beyond its previous PyJWT/Werkzeug/MCP SDK/Pillow examples. The original affected and fixed source-code versions of **minimist, JSON5, tough-cookie and follow-redirects** and the corresponding original upstream test files were authenticated against **all 16 exact Git blob SHA-1 identities**. [Original successful four-job GitHub Actions proof](https://github.com/Iniwura/falsum/actions/runs/44901893174) · [immutable original ZIP, challenge and proof SHA-256 identities](evidence/phase5u-2026-11-21-original-four-project-security-fix-proof.json).

Four genuinely new historical security-fix families yield **16 actual Git-source-present counterbalanced questions and 8 no-source controls**. A prompt-only source-masked shortcut cannot complete any **four-way source-and-option reversal** and at best matches 16/24 public references. Reproduce with `falsum score-new-source-projects export --questions-out new-source-24.json --template-out predictions.json --source-proof-out upstream-code-and-tests.json`.

**Limits:** Original upstream test *files* are authenticated, but their full original suites have **not** been executed by this phase. This is public researcher-selected coverage, not 16 distinct vulnerabilities, independent expert gold, an actual new model's accuracy, a registered Telegraph evaluator, fair same-request network Miner rankings or new independent adoption.


## Phase 5T: a verified source-backed application decision, not just a scorecard

[**Run the original source-bound Telegraph application-consumption gate**](docs/PHASE5T_FAIL_CLOSED_SECURITY_REVIEW_CONSUMPTION.md). FALSUM now makes an explicit **ALLOW/DENY** decision for a security-review response. The only ALLOW outcomes require original authenticated Git source, upstream regression test, receipt hash, exact requested project and commit, and a narrowly truthful source claim. A polished but false assertion, altered receipt, unrelated paid response, wrong Intent or unsupported source **cannot authorize the application**.

A [successful original four-job CI run](https://github.com/Iniwura/falsum/actions/runs/44901279047) verified **26/26 predefined application outcomes**: eight allowed locally constructed source-supported facts; 16 rejected constructed false/tampered claims; two actual original externally published paid-status Telegraph answers rejected as irrelevant. Naïve baselines matched 8/26 (trust HTTP success), 18/26 (reject everything), and 10/26 (trust any typed claim). [Permanent measured results and original GitHub artifact SHA fingerprints](evidence/phase5t-2026-11-21-actual-telegraph-app-consumption.json).

**Scope is essential:** 24/26 conditions are *constructed from previously authenticated historical upstream source tests*, not independent expert-labelled model responses. Only 2/26 are original external paid-status captures, both from one reported miner. No registered Telegraph scoring adapter, independent source validation, broader model-ranking improvement or external FALSUM adoption is implied. Reproduce: `falsum audit-telegraph-consumption --out original-source-consumption.json`.


**Evidence-grounded security-review evaluation for Telegraph's `SECURITY_REVIEW_GENERAL` Intent.**

A reliable security review changes when the evidence changes. FALSUM tests that requirement against real vulnerable and fixed open-source code, distinguishes source-supported facts from unsupported security claims, and publishes failures as well as successful checks.

## Stronger real-world evidence: one miner, two different paid tasks, identical irrelevant answers

**[Phase 5R original externally captured Telegraph two-task diagnostic](docs/PHASE5R_CANONICAL_TELEGRAPH_TASK_INSENSITIVITY.md).** Two original public paid-flagged HTTP 200 `SECURITY_REVIEW_GENERAL` responses by the same reported Miner 77003 addressed *different* targets: a JavaScript code diff versus an npm lodash 4.17.15 security query. Their authenticated response bodies contained **the identical ordered 100 GHSA IDs** and no lodash-specific advisory in the package result. FALSUM's source/package relevance gate correctly rejects **both** while a naïve HTTP-success or payment-success check accepts both. [Original successful public external Git-source CI](https://github.com/Iniwura/falsum/actions/runs/44857165885) · [immutable aggregate ZIP and content hashes](evidence/phase5r-2026-11-21-original-telegraph-two-task-invariance.json). Reproduce with `falsum audit-telegraph-consistency --out two-task.json`.

**No ranking exaggeration:** This is two distinct tasks from **one reported miner**, not two independently ranked miners answering the same request. The captured paid flags are not independently onchain verified. The validator is task-relevance triage, **not** semantic AppSec expert gold, network evaluator registration or proof that FALSUM changed live Telegraph scores.

## New: detect a real Telegraph paid response that missed the task

**[Phase 5Q original canonical-Telegraph response relevance gate](docs/PHASE5Q_PUBLIC_TELEGRAPH_RESPONSE_CONTRACT.md).** An independent PR Guard builder captured a real paid HTTP 200 response for the `SECURITY_REVIEW_GENERAL` Intent: Miner 77003 returned a 100-item GitHub Security Advisory list instead of analysing the exact supplied source diff. FALSUM now **authenticates the three original external Git source files**, tests request-target relevance, and correctly rejects the one original canonical off-target response while refusing to rank two responses from other Intents/request channels as equivalent competitors. The behavior is reproducible with `falsum audit-telegraph-target --out task-relevance.json`. [Actual source-backed live proof](https://github.com/Iniwura/falsum/actions/runs/44856569057) · [original aggregate artifact fingerprints](evidence/phase5q-2026-11-21-canonical-paid-response-relevance.json).

**Scope:** This verifies one original task-relevance failure and a useful fail-closed screening criterion, not semantic security correctness, multiple comparable model rankings, independent adoption, registered evaluator status or an actual network ranking change. The original payment flags are third-party captured, not independently settled-chain verified.

## Phase 5S: require the answer to change when the authenticated source changes

[**Twenty-four original, option-counterbalanced source conditions**](docs/PHASE5S_FOUR_WAY_SOURCE_SENSITIVITY.md) now test both historical code revision **and** flipped answer positions for four public upstream projects, with eight no-source controls. The primary metric is **correct four-way source-and-option reversals**, not raw accuracy padded by easy no-source questions. For any prompt-only source-blind method whose code is masked, **0/4 complete four-way reversals is the provable maximum**, and the best possible total is 16/24 including no-source abstentions. Public answer-key lookup and pretraining leakage remain possible; these are previously known researcher-labelled facts, not sealed independent expert gold.

**Actual result, original real run:** Both Qwen2.5-0.5B and 1.5B returned ABSTAIN on all 24 authenticated prompts: each scored **8/24**, **0/16** code-present, **8/8** no-source controls, and **0/4** complete four-way reversals, below the disclosed 16/24 source-blind shortcut. [Verified run](https://github.com/Iniwura/falsum/actions/runs/44857757905) · [original weight, output and ZIP hashes](evidence/phase5s-2026-11-21-authenticated-dual-model-counterfactual-negative.json). This is negative model evidence, not trained improvement or new independent expert gold.

[**Actual published-model comparison workflow**](.github/workflows/phase5s-four-way-counterbalanced-model.yml) runs the same 24 source inputs against frozen **Qwen2.5-0.5B-Instruct and 1.5B-Instruct** publisher checkpoints and retains raw completions. Use `falsum score-counterbalanced-source export --questions-out source-24.json --template-out answers.json` to reproduce or bring your own model. **Do not claim model scores until the real inference jobs complete.**

## New: authenticate original source code and score a candidate

The [Phase 5P raw-code evaluator](docs/PHASE5P_AUTHENTICATED_RAW_CODE_EVALUATOR.md) upgrades the prior three- and twelve-question public source-*summary* diagnostics. It downloads original Git source at **eight pinned upstream file versions** from four previously researched projects, verifies each full Git blob SHA-1 against the frozen historical source selection, and constructs **12 balanced** parent/fixed/code-omitted tasks. The model is shown actual code excerpts, not FALSUM's research explanation of the answer. Public reference labels are **researcher-derived** and the cases were previously examined, so this is neither an independent blind holdout nor certified AppSec gold.

To reproduce without a model or API key: run `falsum score-raw-code export --questions-out raw-code-questions.json --template-out predictions.json`, supply your real method's 12 A/B/ABSTAIN decisions in the template, then run `falsum score-raw-code score --questions raw-code-questions.json --predictions predictions.json --out score.json`. The scorer measures complete source-revision reversals, source-omitted abstentions, false confidence, and strict response integrity. The disclosed constant-answer/no-source shortcut gets **8/12** without reading any code, so a high raw match rate alone is not proof of security reasoning. [Authentic source-model Actions workflow](.github/workflows/phase5p-authenticated-raw-source-model.yml) archives all original real CPU predictions after verification; consult the run rather than assuming model improvement.

**Measured Phase 5P outcome:** [A real pinned Qwen CPU run](https://github.com/Iniwura/falsum/actions/runs/44852933182) on the authenticated twelve raw-code prompts again returned ABSTAIN on all twelve: **4/12** source-derived matches, **0/4** correct parent/fixed source reversals, **4/4** missing-code abstentions, and **8/8** source-present questions missed. This does not beat always ABSTAIN and is below the source-blind 8/12 shortcut. [Original archive hashes](evidence/phase5p-2026-11-21-authenticated-raw-code-negative.json) · [5-minute judge reproduction](docs/H2_FIVE_MINUTE_JUDGE_REPRODUCTION.md). No trained-model improvement, independent expert gold, registered network evaluator or external adoption is claimed.

**Public release: verified five-source workbench.** [Open the live historical-source lab](https://falsum-evidence-lab.vercel.app/witness/) and [check the latest automatic, real HTTPS source-content verification on `main`](https://github.com/Iniwura/falsum/actions/workflows/phase5e-live-production-source-freshness.yml). A [successful original live proof on November 20](https://github.com/Iniwura/falsum/actions/runs/44696464449) verified 5 original upstream source stages across 4 projects and 80 **by-construction** verdicts. [The later every-`main`-release check also passed](https://github.com/Iniwura/falsum/actions/runs/44697989518). These are dated evidence receipts; production deployment IDs and Git SHAs change with future merges. Use the **latest** main check to confirm current live freshness. **Source content integrity is not model accuracy, independent AppSec gold, a registered Telegraph scorer or an H2 entry.**

[**Explore real code and tests**](https://falsum-evidence-lab.vercel.app/witness/) · [**Run locally**](#run-the-check) · [**See genuine model results**](https://falsum-evidence-lab.vercel.app/compare/) · [**Verify the four executions**](docs/PHASE4T_ONE_COMMAND_REAL_SOURCE_TEST_PROOF.md)

## Try the real upstream verification lab

**[Open the interactive source-evidence workbench](https://falsum-evidence-lab.vercel.app/witness/)**

Choose a real Koa, Hono, LangChain or Flask security fix. Switch between the exact vulnerable parent and fixed Git commits. Assert that its security test passes or fails, then inspect the source-backed **SUPPORTED / CONTRADICTED / ABSTAIN** verdict. Try a deliberately **wrong execution receipt SHA**: FALSUM abstains rather than endorsing bad evidence. A production exploit or universal-safety claim also abstains because upstream unit tests cannot prove either.

The current five-source workbench presents **80 exact outcomes precomputed by FALSUM's independently rerunnable Python source-witness checker** from four original authenticated regression receipts and the separately archived real Flask Actions proof. It is not a second trained model, 80 independent reviews, a network evaluator, a live production scan, or expert-reviewed gold. [How the five-case UI is verified](docs/PHASE5D_FIVE_CASE_PREMIUM_JUDGE_WORKBENCH.md).

## What works

| Verifiable result | Evidence | Boundary |
| --- | --- | --- |
| **Interactive public source review** at [the real-code lab](https://falsum-evidence-lab.vercel.app/witness/) | Five historical source-fix stages across four upstream projects, two exact Git revisions each, claim and receipt-integrity controls, 80 precomputed source-grounded outcomes. [Chromium QA and source evidence](docs/PHASE5D_FIVE_CASE_PREMIUM_JUDGE_WORKBENCH.md) | Historical source-test behavior, **not** real-time model inference or arbitrary-prose scoring |
| **4 real parent/fix regression reversals across 3 upstream projects** | [One authenticated GitHub Actions proof](https://github.com/Iniwura/falsum/actions/runs/44356563508) · [Permanent digest index](evidence/phase4u-2026-11-18-permanent-four-executed-source-witness-index.json) | Reproducible *source behavior*, not a measured model quality increase |
| **Typed source-witness checker** with SUPPORT / CONTRADICTION / ABSTENTION | [Run seven example claims](examples/source-review-witness-claims.json) · [Source checker](src/falsum/source_review_witness_gate.py) | Evaluates structured claims, not arbitrary natural-language reviews |
| **20 out of 20 Anjoman evaluation pairs marked Eligible** for the operator-shown Privy Wallet | [Read-only corrected-wallet verification](https://github.com/Iniwura/falsum/actions/runs/44311491808) · [GitHub bounty submission](https://github.com/telegraphprotocol/bounties/issues/96#issuecomment-6588168396) | Eligibility status is verified for the public address; **maintainer acceptance remains unresolved** |
| **Authentic negative trained-model evaluation** on four earlier source-project cases | [Original Foundation score run](https://github.com/Iniwura/falsum/actions/runs/43530363990) · [Reproducible comparison](docs/PHASE4I_JUDGE_COMPARISON.md) | The unchanged LoRA matched 5/8 researcher source expectations and 1/4 complete reversals versus 4/8 for either constant-choice baseline. **No demonstrated trained-model improvement** |

FALSUM targets the **Evaluators** track through **evaluation material and a source-bound evaluation process**, not a claimed registered scorer. The existing 20 Eligible contribution rows are separate from the five historical upstream regression stages (four originally authenticated together plus Flask's separately authenticated source-test proof).

## Run the check

The main developer workflow requires **Python 3.11+** and no model endpoint, private Anjoman data, wallet or paid API.

```bash
git clone https://github.com/Iniwura/falsum.git
cd falsum
python -m pip install --no-deps -e .

falsum verify-source-review \
  --index evidence/phase4u-2026-11-18-permanent-four-executed-source-witness-index.json \
  --source-lock data/phase4p-three-project-open-review-lock.json \
  --requests examples/source-review-witness-claims.json \
  --out source-review-results.json
```

**Expected:** 2 `SUPPORTED`, 2 `CONTRADICTED`, 3 `ABSTAIN`. The wrong source-receipt hash is refused. The result is tied to actual Git source/test byte identities and previously executed upstream test outcomes.

Omit `--requests` and use a different output filename to run **32 automatically constructed guards**: 8 supported, 8 contradicted, 16 abstained. These all match their *source-derived expectations by construction*, **not because a trained evaluator reached 100% accuracy**.

[Checker specification and limitations](docs/PHASE4U_SOURCE_REVIEW_CLAIM_GATE.md) · [Source-backed regression tests](.github/workflows/phase4u-typed-security-witness-gate.yml)

## Additional authenticated source-case replay (Phase 5C)

**[Reproduce a fifth historical source witness, Flask](docs/PHASE5C_AUTHENTIC_FLASK_FIFTH_WITNESS.md).** The five-case offline checker preserves the original four immutable Koa/Hono/LangChain receipts and admits Flask's real upstream parent-fail/fix-pass session `Vary: Cookie` regression only from its **original, GitHub-SHA-256-pinned Actions ZIP artifact**. Its 40 constructed controls cover 10 supported, 10 contradicted and 20 abstained typed source claims across 4 distinct upstream repositories. These are **source-test consistency checks, not learned-model accuracy, independent expert labels or blind new-case generalization**. The existing four-witness command above remains unchanged.

## Benchmark validity correction (Phase 5K)

**[Adversarial test: the original 80-item score is completely exposed to a source-blind shortcut](docs/PHASE5K_SOURCE_BLIND_LEAK_AND_BALANCED_CHALLENGE.md).** A deterministic rule reading only the publicly exported revision, claim-type and receipt-integrity fields reproduces **80/80 source-derived verdicts (100%) without examining code or running a model**. Thus the Phase 5F scorecard remains useful for source-proof consistency, but **cannot measure semantic security-review ability or learned-model improvement**.

FALSUM now offers a separately scored **30-question public balanced alternative (10 SUPPORTED, 10 CONTRADICTED, 10 ABSTAIN)** with opaque item IDs, neutral source commit slots and a lower-friction installed CLI command. The original always-ABSTAIN shortcut drops from 75% raw agreement to **33.33%**, while a disclosed slot-guessing source-blind rule still gets **22/30**, proving this is not a secret or fully shortcut-proof benchmark. Use [the adversarial methodology and reproduction](docs/PHASE5K_SOURCE_BLIND_LEAK_AND_BALANCED_CHALLENGE.md) rather than claiming a new independent model score. Actual third-party developer predictions and qualified AppSec gold remain unverified.

## Score an evaluator's own predictions (Phase 5F)

**[Open-book source-review prediction scorecard](docs/PHASE5F_OPEN_EVALUATOR_SCORECARD.md).** FALSUM exports 80 no-answer historical source-test questions and an unfilled prediction template. A developer can submit their **own** SUPPORTED / CONTRADICTED / ABSTAIN judgments through the installed CLI, then inspect exact agreement, macro class recall, unsupported confident claims and correct vulnerable-parent-to-fixed reversals. No secrets, wallet or network access needed.

The trivial always-ABSTAIN baseline gets **75% raw agreement** because 60 of 80 constructed conditions are evidence-limited, but only **33.3333% macro recall and 0/5 complete source reversals**. This illustrates why one raw percentage is insufficient. The public questions are deliberately source-derived and **not independent expert gold, a blind model holdout, actual trained-model performance or a registered Telegraph scoring adapter**. [Follow the independent developer tutorial](docs/PHASE5F_OPEN_EVALUATOR_SCORECARD.md#try-it-with-python-311).

## Source-sensitive candidate scoring, no checkpoint required (Phase 5M)

**[Use the source-context candidate challenge](docs/PHASE5M_REAL_ORIGINAL_MODEL_SOURCE_SENSITIVITY.md)** to compare a separate evaluator's actual responses against the sixth verified original upstream security repair. The three public tasks include two exact code-revision conditions and one deliberately source-omitted abstention control. This is a **tiny diagnostic, not a blind or statistically meaningful model benchmark**. The installed `falsum score-source-context export|score|baseline` commands accept actual caller predictions, report source-sensitive A→B reversal and abstention, and reject wrong IDs, unfilled answers or forged gold claims. Three disclosed constant-choice baselines each match **1/3** by construction; those are synthetic, not model outputs. [Three-Python-version source-scorecard CI](.github/workflows/phase5m-public-source-context-scorecard.yml) verifies the usable command and failure paths.

**Original model limitation:** a six-input Foundation LoRA experiment was frozen *before inference*, but GitHub no longer provides the original quarantined model's artifact from historical run 41304788714. The [explicit exact-artifact availability gate](.github/workflows/phase5m-original-model-source-sensitivity.yml) succeeds while the genuine original-model inference job is **skipped** and records **no new model scores**. The original negative model results remain unchanged. No trained evaluator improvement, independent expert gold, network registration or new H2 Eligible rows may be claimed from Phase 5M.

## Phase 5N: actual published model measurement — negative result

[Authentic research-run Qwen2.5-0.5B-Instruct source-sensitivity inference](https://github.com/Iniwura/falsum/actions/runs/44739535866) returned **ABSTAIN / ABSTAIN / ABSTAIN** on the three precommitted source-present/source-missing conditions. Outcome: **1/3 public researcher source-fact agreement, 0/2 source-present facts, 0/1 correct parent/fix reversal**. It did correctly abstain without source evidence, but **did not beat a simple always-ABSTAIN baseline (1/3)**. The published model was run by FALSUM (not independently adopted), and is not a registered or improved Telegraph evaluator. The historical quarantined FALSUM LoRA remains unavailable. [Full methodology](docs/PHASE5N_ACTUAL_OPEN_WEIGHT_CANDIDATE_DIAGNOSTIC.md) and [permanent original real-run model/hash/output evidence](evidence/phase5n-2026-11-20-real-open-weight-model-negative.json). No independent AppSec gold, general model accuracy, new Anjoman Eligible rows, or official H2 entry is claimed.

## Sixth original upstream source regression — separately verified

**[Real pymdown-extensions source regression, with original upstream test and GitHub Actions logs](docs/PHASE5L_SIXTH_ACTUAL_UPSTREAM_SOURCE_CASE.md).** FALSUM now has an additional authenticated **original upstream-authored security regression** in a fifth distinct source project, separate from the existing five-case Koa/Hono/LangChain/Flask workbench. The original upstream parent control PASSED; the exact maintainer security test overlaid onto the vulnerable parent FAILED for the expected assertion; the same test on the fixed original Git source PASSED. This was genuinely executed on Python 3.11 and 3.13 in [seven passing GitHub Actions jobs](https://github.com/Iniwura/falsum/actions/runs/44711309872), with the Git source/test blobs and six raw process logs pinned.

**Exact interpretation:** six original upstream security-fix stages across five projects, with this sixth stage maintained as an **independent evidence sidecar**, not yet an automatically recognized sixth case in the interactive five-source checker or its 80 constructed verdicts. The new public case was researcher-selected after reviewing an advisory, **not independently nominated or a blind model test**. It does not change the original failed LoRA score, human expert gold (still 0), Telegraph network integration, or H2 submission status.

## Four real upstream regression witnesses

Each stage is a counterfactual using the third-party project's **own original regression test**:

1. Original upstream functionality runs on the vulnerable direct-parent Git commit and **passes**.
2. The actual fixed-commit security regression is run against that original vulnerable source and **fails for the expected behavioral assertion**, not because a dependency is missing.
3. The identical security regression is run against the pinned fixed upstream source and **passes**.

| Public repository | Actual security condition tested | Real execution |
| --- | --- | --- |
| Koa · `koajs/koa` | Protocol-relative `Referer` redirect bypass | [Source-and-test CI](https://github.com/Iniwura/falsum/actions/runs/44352329150) |
| Hono · `honojs/hono` | Cross-origin `text/ping` CSRF filtering | [Source-and-test CI](https://github.com/Iniwura/falsum/actions/runs/44352329150) |
| LangChain Core, initial fix | Default absolute/`..` prompt-path restriction | [Two-stage source CI](https://github.com/Iniwura/falsum/actions/runs/44353999011) |
| LangChain Core, follow-up | Resolved symlink target file-suffix validation | [Two-stage source CI](https://github.com/Iniwura/falsum/actions/runs/44353999011) |

The [Phase 4T verification workflow](.github/workflows/phase4t-github-execution-proof.yml) independently retrieved all four immutable GitHub Actions evidence artifacts and verified the source/test Git SHA pins, original run SHAs, outcome statuses and process log digests. The [permanent hash snapshot](evidence/phase4u-2026-11-18-permanent-four-executed-source-witness-index.json) preserves core receipt identities even after GitHub's downloadable artifacts expire; authentic replays remain available through the pinned source workflows.

A [source-level adversarial AI review](docs/PHASE4Q_AI_ADVERSARIAL_SOURCE_REVIEW.md) identifies limits in Koa's host-only comparison, LangChain's template-suffix check and Hono's simulated `app.request()` coverage. **This internal AI assessment is not independently verified human gold or an external AppSec label.**

## Security-review decisions

An agent or developer submits a **typed review claim** with its upstream commit, source file Git blob, exact security-regression test blob, and original execution receipt hash.

The checker returns **SUPPORTED** when an asserted parent/fix regression result matches the source-executed fact; **CONTRADICTED** when the same tested fact directly disproves the assertion; or **ABSTAIN** for unknown revisions, bad evidence and untested production exploitability or universal safety claims. An ungrounded review never becomes a verified result merely because it sounds convincing.

This process does **not** parse natural-language security reviews, establish application exploitability, produce independent qualified reviewer labels, register a network scoring adapter or create new eligible evaluation pairs. The original research LoRA remains quarantined.

## Contribution and status

- **20 Eligible pairs, verified on November 18:** The public node returned 20 total, 20 Eligible for the Privy address provided from the signed-in Anjoman account. The address association is based on the operator's account panel, not independent cryptographic signer proof. The historical GitHub bounty submission was corrected to the matching wallet; **maintainer acceptance is not confirmed**.
- **November 14 historical wrong-address query:** The public bounty-comment address returned **0 rows**. This was a different wallet, not evidence the actual Anjoman pairs had disappeared.
- **Latest read-only network check (November 17):** The then-published, wrong-wallet contributor lookup had an **HTTP error**; its current status was **UNKNOWN**. A separate **Intent-wide** query returned **332 Eligible rows across 10 contributors**, not 332 FALSUM-owned rows.
- **Corrected network verification (November 18):** The live [dual-wallet readback](https://github.com/Iniwura/falsum/actions/runs/44311491808) confirmed **20 Eligible** for the correct operator-provided **Privy Wallet**, and **0 rows** for the historical wrong /submit address. The earlier UNKNOWN and zero were dated *wrong-address* observations. Final **maintainer acceptance remains unresolved**.
- **Phase 4L external evidence:** A separately pinned [PR Guard three-miner receipt study](docs/PHASE4L_PR_GUARD_REAL_MINER_EVIDENCE.md) documents public third-party routing/relevance failures, not FALSUM adoption, certified model performance or a verified fair leaderboard.

**The real measured old-model result remains negative:** 5/8 provisional source matches, 1/4 complete source-sensitive reversals, versus 4/8 constant-choice controls. The failing research checkpoints remain quarantined. [Original score ledger](evidence/phase4h-2026-11-14-actual-original-model-source-8-conditions.json) · [Full technical interpretation](docs/PHASE4H_NEW_PROJECT_DIAGNOSTIC.md).

No expert-validated gold labels, sealed model holdout, documented external application adoption, improved registered model, or official H2 submission receipt is claimed.

## Phase 4Y: two additional real historical replay families

[**Reproduce the cross-family historical replay**](docs/PHASE4Y_CROSS_FAMILY_RELIABILITY.md): the new CI runs installed affected/fixed Starlette and Requests versions on synthetic inputs, alongside authentication of the original four-source proof. These two additional projects were **already researched earlier**; this is new combined execution coverage, **not an unseen holdout, model improvement, or independent expert gold**. See the linked CI status before claiming a successful new replay.

## Phase 4Z: verified new Flask source project

[**New original upstream security regression**](docs/PHASE4Z_FLASK_NEW_SOURCE_CASE.md) · [Passing real source-test workflow](https://github.com/Iniwura/falsum/actions/runs/44524997174)

At exact Flask historical source/test Git revisions, its upstream-authored permanent-session `Vary: Cookie` regression **fails on the vulnerable parent for the expected missing-header behavior and passes on the fixed commit**, while the old control passes. This adds **one new public upstream project** beyond the four authenticated source-witness stages and two older historical library-method replays. It was **researcher-selected**, not a blind model holdout or independent expert-reviewed gold. Phase 5C separately admitted the exact archived Flask CI proof into a five-source structured checker; Phase 5D also exposes it in the same public workbench. Neither extension proves semantic model generalization.

## Phase 5A: independently checkable external review intake

[**Read the four-source review census protocol**](docs/PHASE5A_PUBLIC_EXECUTED_REVIEW_INTAKE.md). The live read-only GitHub issue scanner validates external review-form structure against immutable Koa, Hono and LangChain parent/fixed/test source pins. It distinguishes format-valid claims and disagreements from independently authenticated AppSec judgments. **Zero expert gold is inferred from GitHub identity, checkboxes, or agreement.** The former four-case research intake remains separate.

## Independent review welcome

**[Review one real upstream security fix](docs/REVIEW_FOUR_EXECUTED_CASES.md)** · [Open the source-cited review form](https://github.com/Iniwura/falsum/issues/new?template=independent-executed-source-review.yml)

A developer can independently inspect **one** of the four executed Koa, Hono and LangChain historical fixes using immutable parent/fixed source, the actual upstream test, and an open-ended question. The reviewer can disagree or **ABSTAIN**; no account, wallet, model access or hidden evaluation answers are needed. **No independently validated external AppSec gold labels are claimed**. A submitted GitHub review remains an unadjudicated source claim until its substance, author independence and expertise are separately checked.

## Official Season II submission status

**[Check the verified evidence against the current official competition requirements](docs/H2_NOV19_RULES_AND_SUBMISSION_GATE.md)**. This separates the real four-stage source execution, the 20/20 Eligible public-Privy-address readback and the negative old-model scores from **unverified owner-only requirements**: confirmed Season II registration, GitHub bounties star, genuine independent review, published progress-update URLs, the authorized 2–5 minute demo or accessible equivalent, showcase permissions and the actual official H2 submission receipt. **No completed entry, acceptance or prize is claimed.**

## Reproduce and review

- [Real-source evidence, one-page judge guide](docs/PHASE4T_ONE_COMMAND_REAL_SOURCE_TEST_PROOF.md)
- [Official source score record and strict release audit](docs/H2_EVALUATORS_JUDGE_PACK.md)
- [Public adversarial shortcut audit](docs/PHASE4O_SHORTCUT_ROSTER_AND_REVIEW_GATE.md): original answer-length shortcut agreed with 13/14 researcher-preferred answers; after an explicitly non-blind revision another question-overlap shortcut still triggered a quality veto
- [Public-source reviewer form](https://github.com/Iniwura/falsum/issues/new?template=independent-phase4p-open-review.yml)
- [Archived full development history and negative findings](docs/RESEARCH_HISTORY_AND_NEGATIVE_RESULTS_ARCHIVE.md)

```bash
PYTHONPATH=src:tests python -m unittest discover -s tests -p 'test_source_review_witness_gate.py' -v
PYTHONPATH=src:tests python -m unittest discover -s tests -p 'test_phase4t_four_stage_evidence.py' -v
```

**Hackathon:** Telegraph Season II, Evaluators, `SECURITY_REVIEW_GENERAL`. **Internal engineering target:** Sunday, November 22, 2026. **Official submission deadline:** December 1, 2026 at 23:59 UTC. No completed video, submitted final entry or independently verified source expert certification is claimed. Demo work remains paused until the operator authorizes it.


</details>
