# FALSUM — current project handoff

**Prepared:** 30 November 2026  
**Repository:** [Iniwura/falsum](https://github.com/Iniwura/falsum)  
**Current main:** `e0de8c8a9ac77a9f89ce2c93de94f359fc89fcb7`  
**Open continuation PR:** [#204 Phase5DU](https://github.com/Iniwura/falsum/pull/204), head `dbd24f1426542cfe197b66e0b6c76f8bad5a6b63`  
**Hackathon:** Telegraph Season II, Evaluators  
**Official deadline:** 1 December 2026, 23:59 UTC  
**Internal score:** 78/100  
**Owner's pre-demo gate:** 90/100  
**State:** not demo-ready; not officially submitted.

## Read in this order

1. [Project state](PROJECT_STATE.md)
2. [Exact next steps](NEXT_STEPS.md)
3. [Assets and references](ASSETS_AND_REFERENCES.md)
4. [Agent roles and prompts](AGENTS.md)
5. [Repository-wide rules](../../AGENTS.md)

## Project in one paragraph

FALSUM is an evidence-grounded security-review evaluation project for Telegraph's `SECURITY_REVIEW_GENERAL` child Intent, mapped by the official catalogue to the `SECURITY_REVIEW` judgment family. It focuses on source identity, package/version applicability, immutable advisory evidence, complete response claims and actions, and fail-closed uncertainty. The defensible current contribution is reproducible research and evaluation material. Do not describe FALSUM as a registered live scoring adapter, production security-clearance product, expert-validated model, or adopted application integration.

## Current continuation point

- PRs [#200](https://github.com/Iniwura/falsum/pull/200), [#201](https://github.com/Iniwura/falsum/pull/201), [#202](https://github.com/Iniwura/falsum/pull/202), [#203](https://github.com/Iniwura/falsum/pull/203) and [#206](https://github.com/Iniwura/falsum/pull/206) are merged.
- PR #206 carries a reproducible duplicate-scoring patch proposal against ReviewBench's pinned MIT scorer. Its exact-head Actions passed, but the case is a synthetic minimal counterexample; it is not a security-accuracy benchmark and was not submitted upstream because the connected ReviewBench permission is read-only.
- [PR #204](https://github.com/Iniwura/falsum/pull/204) adds a bounded, read-only public EvalPool snapshot probe. Its exact head has 11/11 GitHub Actions workflow runs successful. Vercel reports a failed deployment status at 03:15:29 UTC due to the free-tier daily deployment limit. The connected GitHub integration returned 403 for branch-protection settings, so whether that status is required is unknown. Do not merge or bypass it until the gate is resolved.
- The latest live public read at 03:15:41 UTC confirmed an active global `SECURITY_REVIEW_GENERAL` snapshot at epoch 83, with 11 eligible submitters against a minimum of 3. It does not prove that a FALSUM row is in the active snapshot or was used in a miner score.
- The fixed internal score remains 78/100. See the [30 November scorecard](../FALSUM_PREDEMO_SCORECARD_2026-11-30.md).

## First action

Read [NEXT_STEPS.md](NEXT_STEPS.md). Do not restart Phase5DI, repeat unchanged status checks, expand RealVuln for points, or add isolated diagnostics. PR #204 remains open with its Vercel deployment check failed by the free-tier daily quota and branch-protection requirements still unknown; do not bypass or merge it. PR #206 is merged, but its controlled synthetic scorer reproducer does not raise the score or prove upstream adoption. The highest-value work remains a licensed, source-disjoint, same-Intent provider-response/reference cohort and independent reproduction.

## Operational boundaries

- Keep ACP suspended.
- Never store wallet secrets, seed phrases, API keys, signatures, personal addresses, private response bodies or GitHub tokens in Git, issues, CI artifacts or prompts.
- No signing, upload, payment, purchase, transaction, signer change, official submission or external demo publication.
- Do not publish the Steady static finding; its policy requires private disclosure, and the connected repository integration is read-only.
- Do not claim registration, eligibility, active-snapshot use, ranking, adoption, maintainer acceptance, human AppSec gold, accuracy or deployment without the exact external evidence.
- Work only through the connected account's permitted access. Do not use another identity to bypass a permission error.
- Do not claim background work. Report only actions actually completed and verified.

## Fast setup

```bash
git clone https://github.com/Iniwura/falsum.git
cd falsum
python -m pip install -e .
PYTHONPATH=src python -m unittest discover -s tests -v
PYTHONPATH=src python -m falsum.cli judge-demo
```

Python 3.11+ is required. Install extra Node, Rust, Solana, Anchor or model dependencies only for the selected phase.

## Stop condition

If the internal score is still below 90/100 at 1 December 2026, 23:59 UTC, stop hackathon-specific work unless the owner grants new permission. No demo below 90.
