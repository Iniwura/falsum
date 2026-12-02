# FALSUM
**Evidence-bound security intelligence evaluation**

Telegraph Season II · Evaluators · `SECURITY_REVIEW_GENERAL` (`SECURITY_REVIEW` family)

[Public evidence workbench](https://falsum-evidence-lab.vercel.app/witness/) · [Application evidence](https://falsum-evidence-lab.vercel.app/applications/) · [Competition package](https://github.com/Iniwura/falsum/blob/63d8e031d2837d804c84b5b633916c73436d3908/docs/HANDOFF/FALSUM_FINAL_COMPETITION_PACKAGE_2026-12-02.md) · [Final judge audit](docs/H2_FINAL_WINNER_BENCHMARK_AUDIT_2026-12-02.md)

FALSUM checks whether security-review claims agree with authenticated source evidence. It separates supported claims, contradictions and insufficient evidence, rather than treating a confident answer or paid receipt as security clearance. Our entry is **evaluation material**, not a registered network scoring adapter. Twenty contribution rows were previously observed eligible in Anjoman; actual ranking use is not established.

## Start here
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
| [ACP settlement](https://github.com/Iniwura/falsum/actions/runs/46639002959) | Self-controlled job 83120; 0.010 USDC funded, 0.009 provider receipt | Base mainnet; not independent customer demand |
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

## Architecture
- Python evidence validation: bounded claim extraction, OSV and reviewed advisory version applicability, original source/receipt binding.
- Static web evidence: deterministic build with pinned, recorded data; historical synthetic cases and negative model experiments clearly separated.
- Read-only commercial verification: Solana native payment evidence and local transactional invoice binding; recorded ACP and Telegraph evidence.
- Reusable developer CI and material contribution; no registered scoring adapter or automatic money movement.

## Limits and final status

We do not claim exploitability, complete vulnerability recall, general evaluator superiority, an active network ranking effect, independent expert gold, autonomous paid customer demand or customer adoption. The final external comparison tied a baseline in its supported scope. The earlier paid-response experiment lost coverage to a stronger baseline; [negative results and residual technical findings](docs/H2_FINAL_WINNER_BENCHMARK_AUDIT_2026-12-02.md) remain public. The previous engineering assessment is an internal estimate only, not an organizer score.

The evaluator source is frozen at [`8760bdf`](https://github.com/Iniwura/falsum/commit/8760bdf222253130b47f78af5f315ecf035d9705); this presentation refresh does not change its decisions. Submission and recording are separate owner actions. See the [current handoff](docs/HANDOFF/README.md). The [historical full README](https://github.com/Iniwura/falsum/blob/8760bdf222253130b47f78af5f315ecf035d9705/README.md) preserves every earlier phase, result, command and citation. Historical status statements are not current claims.

License: MIT (see project license and individual third-party evidence terms).
