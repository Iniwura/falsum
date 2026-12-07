# FALSUM
**Evidence-bound security intelligence and agent commerce assurance**

Telegraph Season II · Evaluators and Apps · `SECURITY_REVIEW_GENERAL` (`SECURITY_REVIEW` family)

[Public evidence workbench](https://falsum-evidence-lab.vercel.app/witness/) · [Application evidence](https://falsum-evidence-lab.vercel.app/applications/) · [Competition package](https://github.com/Iniwura/falsum/blob/63d8e031d2837d804c84b5b633916c73436d3908/docs/HANDOFF/FALSUM_FINAL_COMPETITION_PACKAGE_2026-12-02.md) · [Final judge audit](docs/H2_FINAL_WINNER_BENCHMARK_AUDIT_2026-12-02.md)

FALSUM checks whether security-review claims agree with authenticated source evidence. It separates supported claims, contradictions and insufficient evidence, rather than treating a confident answer or paid receipt as security clearance. The entry is **evaluation material**, not a registered network scoring adapter. The owner submitted 20 evaluation contribution rows and one Apps entry covering six commercial workflows on December 7, 2026 (owner-provided portal confirmations). Organizer acceptance, eligibility of supplemental work and actual ranking use are not established.

## Start here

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

## Reproduce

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

[Commercial completion matrix](https://github.com/Iniwura/falsum/blob/7d020b1dcf9ff865a31469c7a4cbc4284c0db5ef/docs/HANDOFF/FALSUM_MISSION_COMPLETION_MATRIX_2026-12-05.md) · [ACP settlement evidence and limitations](https://github.com/Iniwura/falsum/blob/7d020b1dcf9ff865a31469c7a4cbc4284c0db5ef/docs/MISSION08_FINAL_ACP_EVIDENCE_CLOSURE_2026-12-05.md) · [Reviewer closeout](docs/HANDOFF/README.md)

Seven scoped Telegraph testnet purchases total 0.07 TEST_USDC (historical purchases reused across workflows are not double counted). Separately, two owner-controlled ACP Base Mainnet jobs were funded with 0.02 USDC; observed provider payouts total 0.018 USDC, with 0.002 USDC residual outflows not attributed as fees. No independent customer adoption, production profitability or automatic settlement authority is established.

## Architecture
- Python evidence validation: bounded claim extraction, OSV and reviewed advisory version applicability, original source/receipt binding.
- Static web evidence: deterministic build with pinned, recorded data; historical synthetic cases and negative model experiments clearly separated.
- Commercial verification: Solana native payment evidence and local transactional invoice binding; live self-controlled ACP Job 83120, Telegraph purchase evidence and a buyer-side Mission #08 provider-fulfillment evaluator.
- Reusable developer CI and material contribution; no registered scoring adapter or automatic money movement.

## Limits and final status

FALSUM does not claim exploitability, complete vulnerability recall, general evaluator superiority, an active network ranking effect, independent expert gold, autonomous paid customer demand or customer adoption. The final external comparison tied a baseline in its supported scope. The earlier paid-response experiment lost coverage to a stronger baseline; [negative results and residual technical findings](docs/H2_FINAL_WINNER_BENCHMARK_AUDIT_2026-12-02.md) remain public. The previous engineering assessment is an internal estimate only, not an organizer score.

The evaluator source is frozen at [`8760bdf`](https://github.com/Iniwura/falsum/commit/8760bdf222253130b47f78af5f315ecf035d9705); this presentation refresh does not change its decisions. Both submissions and public video posts were completed by the owner; no official judging result is established. The December 7 Applications presentation change is separately recorded in [PR #272](https://github.com/Iniwura/falsum/pull/272); it does not change the frozen evaluator. See the [current handoff](docs/HANDOFF/README.md). The [historical full README](https://github.com/Iniwura/falsum/blob/8760bdf222253130b47f78af5f315ecf035d9705/README.md) preserves every earlier phase, result, command and citation. Historical status statements are not current claims.

License: MIT (see project license and individual third-party evidence terms).


## Historical records

The [complete pre-cleanup README](https://github.com/Iniwura/falsum/blob/fe1b7f421d8996a3744d882d970aceb1aea4d96e/README.md) preserves the full historical development record and all prior disclosures verbatim. The [repository closeout inventory](docs/HANDOFF/REPOSITORY_CLOSEOUT_2026-12-07.md) records hygiene findings, protected refs and safe archival criteria. No historical benchmark, evidence artifact or negative result was removed.
