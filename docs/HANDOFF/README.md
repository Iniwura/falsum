# FALSUM — complete account-transfer handoff

**Latest verified continuation checkpoint (30 November 2026):** [read before continuing](2026-11-30-VERIFIED-CHECKPOINT.md). It supersedes the 29 November Phase5DI next-step assumptions below. For new independent developer reproduction, use the [source-only reviewer route](../INDEPENDENT_REVIEWER_SOURCE_ONLY.md), not the historical raw-provider replay while response-data permissions remain unresolved.

**Prepared:** 29 November 2026  
**Repository:** [Iniwura/falsum](https://github.com/Iniwura/falsum)  
**Default branch at handoff:** `main`  
**Project code/evidence snapshot inspected:** `336d36b7ed62186a088315347f1fa80a0176caf6`  
**Handoff merge commit now on main:** `810129c8d3cdb3ebc4ae5a57d1f470853d15159d` (documentation only; the project code snapshot is unchanged)  
**Hackathon:** Telegraph Season II, Evaluators  
**Official deadline:** 1 December 2026, 23:59 UTC  
**Latest internal score:** 78/100  
**Owner's pre-demo gate:** 90/100  
**Current state:** not demo-ready; not officially submitted.

This folder is the portable project memory for a new ChatGPT/Codex session. It records the project purpose, decisions, design direction, resources, current results, open work and exact continuation point. The source code, tests, protocols, datasets, source snapshots, evidence, workflows and historical phase reports already live in the repository. This handoff indexes them instead of copying or forking their contents.

## Read in this order

1. [Project state and decisions](PROJECT_STATE.md)
2. [Exact next steps](NEXT_STEPS.md)
3. [Code, data, evidence and external resources](ASSETS_AND_REFERENCES.md)
4. [Agent roles and ready-to-use prompts](AGENTS.md)
5. [Repository-wide agent rules](../../AGENTS.md)

## The project in one paragraph

FALSUM is an evidence-grounded security-review evaluation project for Telegraph's `SECURITY_REVIEW_GENERAL` child Intent, mapped by the official catalogue to the `SECURITY_REVIEW` judgment family. It focuses on source identity, package/version applicability, immutable advisory evidence, complete response claims and actions, and fail-closed uncertainty. The honest current contribution claim is evaluation material and reproducible research. Do not describe FALSUM as a registered live scoring adapter, security-clearance product, general vulnerability scanner, expert-validated model or adopted production integration.

## What to do first in the new account

- Clone this public repository and open it in the coding workspace.
- Read the four handoff files above before prompting an agent.
- Confirm GitHub write access. Public visibility allows cloning, not pushing. The repository owner must grant collaborator access or the new account must work in a fork and submit PRs.
- Inspect the current `main` head and open PRs. The exact continuation point is documented in [NEXT_STEPS.md](NEXT_STEPS.md).
- Keep all work in a branch and PR. Do not merge, sign, upload or submit without the owner's explicit approval.

## Current score and truth boundary

The current fixed internal score is **78/100**:

| Category | Score |
|---|---:|
| Technical quality | 19/20 |
| Evaluation coverage / originality | 17/20 |
| Measured improvement | 13/20 |
| Evidence / reproducibility | 18/20 |
| Ecosystem impact / adoption | 11/20 |
| **Total** | **78/100** |

This is an internal project score, not an organizer score. The official Evaluators rubric is separately documented as 40/15/10/10/5/20, with a 28/40 technical minimum and 70/100 published overall threshold. No official score has been assigned. The owner's 90/100 gate is stricter and independent.

The latest scorecard is [FALSUM_PREDEMO_SCORECARD_2026-11-29.md](../FALSUM_PREDEMO_SCORECARD_2026-11-29.md). Do not reuse the historical 96/100 or judge-style 84/100 as the current score.

## Important operational boundaries

- ACP is suspended.
- The 14-row Anjoman V2 packet is generated candidate material, not submitted, human-adjudicated or eligible.
- Historical readback of 20/20 eligible rows for the operator-reported address is separate from the new 14-row packet. Do not merge those claims.
- Never store wallet secrets, seed phrases, API keys, signatures, personal addresses or GitHub tokens in the repository.
- No signing, upload, payment, purchase, transaction, signer change, public demo, final submission or merge without explicit owner approval for that specific action.
- Do not claim a background process is running. Work only when the user is actively authorizing and the tools actually execute.

## Fast setup

```bash
git clone https://github.com/Iniwura/falsum.git
cd falsum
python -m pip install -e .
PYTHONPATH=src python -m unittest discover -s tests -v
PYTHONPATH=src python -m falsum.cli judge-demo
```

Python 3.11+ is required. Some research workflows have additional pinned Node, Rust, Solana, Anchor or model dependencies. Install only what the selected phase requires; do not install the entire toolchain by default.

The public evidence site is [falsum-evidence-lab.vercel.app](https://falsum-evidence-lab.vercel.app/). A successful local build or a prior HTTP 200 check is not proof that the latest repository head is deployed.

## Transfer is complete when

- The new session has read the handoff.
- The friend has repository write access or a fork workflow.
- The new session has independently inspected current main and open PRs.
- Work resumes from the specific blocker in [NEXT_STEPS.md](NEXT_STEPS.md), rather than restarting old phases.
