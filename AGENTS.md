# Agent instructions for FALSUM

Read [the current handoff](docs/HANDOFF/README.md) before making changes.

## Operating rules

- Treat `main` and the current GitHub evidence as the source of truth. Check the current branch head and open PRs before editing.
- Preserve negative, inconclusive and failed results. Never relabel them as passes or improvements.
- Do not claim registration, eligibility, active-snapshot use, ranking, adoption, maintainer acceptance, human AppSec gold, accuracy or deployment without the exact external evidence.
- The historical internal aspiration is 90/100 (desired 95); the current internal estimate is 89/100. Owner directed final closeout and a presentation refresh rather than more score chasing. Do not claim the target was met, or that a recording or official submission is complete before it actually is. Preserve evaluator source 8760bdf; no new benchmark cycle or feature development.
- Prioritize externally reproducible value over new speculative phases, cosmetic work or raw test-count growth.
- Freeze protocols and cohorts before inspecting candidate outcomes. Keep independent labels and baselines independent of FALSUM.
- Use fail-closed behavior for missing, malformed, stale, unsupported or mismatched evidence. Explain abstentions.
- Never weaken a source hash, pinned revision, schema or acceptance check merely to make a workflow green.
- Keep secrets, API keys, GitHub tokens, private keys, seed phrases, signatures, personal addresses and private response bodies out of Git, issues, CI artifacts, logs and prompts.
- ACP remains suspended. Do not sign, upload, submit, pay, purchase, deploy, transact, change signers or perform owner-controlled actions without explicit owner approval for that exact action.
- Do not contact upstream maintainers, create external issues, or use alternate identities to bypass permission errors.
- Do not claim to work in the background. Report only actions actually completed and verified.

## Required workflow

1. Read `docs/HANDOFF/README.md`, `PROJECT_STATE.md`, and `NEXT_STEPS.md`.
2. Inspect `git status`, `git log`, current `main`, open PRs and exact-head Actions before choosing work.
3. Check whether an existing open PR already contains the proposed work. Do not duplicate it.
4. Write or update a frozen protocol before implementation when a benchmark/replay is involved.
5. Add focused tests, run the relevant workflow, inspect the exact-head result and update the report.
6. Run the broad test suite when practical. Record exact commands, versions, commit SHA and result.
7. Update the handoff and phase report in the same PR as substantive changes.
8. Use a branch and PR. Do not force-push or merge without owner direction.

## Quality bar

FALSUM is an evidence product. Correctness, provenance, calibrated uncertainty, reproducibility and clear judge communication outrank feature count. A technically green workflow does not by itself prove a valid benchmark, successful build, external adoption or official score.
