# Phase5E multi-cluster source-disjoint holdout

Status: frozen cohort and implementation in a draft stacked PR. This is an
internal adapter diagnostic, not a provider-response benchmark and not
Anjoman-eligible evaluation material.

## Frozen source cohort

The protocol was committed before the builder or model replay changes:

- Protocol: [phase5e-expanded-source-disjoint-protocol.json](../data/phase5e-expanded-source-disjoint-protocol.json)
- Frozen at: 2026-11-29 18:54:25 UTC
- Publisher: [kolega-ai/Real-Vuln-Benchmark](https://github.com/kolega-ai/Real-Vuln-Benchmark)
- Benchmark commit: `d376b96b64337de19e01e17a51ddb2f54814f432`
- Benchmark version: 4.0.0
- Ground-truth version: 3.1.1
- Ground-truth content hash: `sha256:a5160afd5c02dbaf8185e64c322fec88552ffefd723e7b491d84e530bbafc754`
- License at the pinned benchmark commit: Apache-2.0

The frozen cohort contains 26 manifest-declared human-authored Python
repositories owned by 18 GitHub accounts. Their pinned manual-review ledger
contains 679 scored findings: 555 vulnerable findings and 124 false-positive
traps. The builder caps selection at 16 findings per repository, alternates
false-positive traps and vulnerable findings in the source's stored order,
and refuses a frozen repository that yields no preference pair.

This is not publisher-independent: every case label comes from the same
RealVuln benchmark publisher. The source-owner split prevents repository-owner
overlap across train, validation and holdout, but it does not create a second
independent adjudication authority.

## Frozen split

| Split | Repositories | Distinct target owners |
|---|---:|---:|
| Train | 18 | 10 |
| Validation | 4 | 4 |
| Holdout | 4 | 4 |
| Total | 26 | 18 |

The validation and holdout owners are disjoint from each other and from the
training owners. The exact identities and commit SHAs are in the frozen
protocol. The builder verifies the manifest's dataset hash, each repository
URL and commit, language, authorship, and the per-repository manual-review
counts before generating rows.

## What is and is not being evaluated

The source cases are human-authored and manually reviewed. The answer surfaces
are not: FALSUM generates two source-analysis candidates
(`dataflow` and `keyword_surface`) and the external manual-review record is
applied afterwards to compare their claims, evidence anchors and remediation
actions. Reference labels remain in separate `reference_*.jsonl` files and
never enter trainer prompts.

Consequently:

- `human_authored_answers=false`
- `provider_responses=false`
- `eligible_for_anjoman=false`
- no provider false-acceptance/false-rejection rate is claimed
- no Telegraph ranking improvement or network impact is claimed

The official MiniCheck kit is pinned to
[`a2f02cd52bff4e2969d5db01658806a2daa22cf5`](https://github.com/telegraphprotocol/telegraph-wasm-baseline/commit/a2f02cd52bff4e2969d5db01658806a2daa22cf5).
The registered `SECURITY_REVIEW` family resolves to the `hybrid` package
class. The model replay uses the kit's default hyperparameters, fixed seed,
512-token template and source-disjoint holdout. No holdout tuning is permitted.

## Reproduction

From a fresh checkout:

```bash
python -m venv .venv
. .venv/bin/activate
pip install -e .
PYTHONPATH=src python -m unittest tests.test_phase5e_current_adapter_data -v
PYTHONPATH=src python scripts/phase5e_build_multicluster_realvuln_adapter_data.py --out-dir .phase5e-multicluster
```

The final command requires read-only access to the pinned public RealVuln
manifest, ground-truth records and target source commits. Generated prompt and
answer rows are temporary; the CI artifact contains aggregate provenance,
dataset-gate output, model metrics and package hashes only. It does not upload
the generated dataset, source snippets, checkpoint or adapter package.

## Decision rule

A dataset-gate pass is necessary but not sufficient. The official adapter
evaluation gate must also pass on the frozen holdout. The resulting local
package must pass the pinned kit's real hybrid-class parser and released
foundation scoring. Even then, this is only a reproducible local package
result: it does not establish an active registration, eligible material,
provider ranking improvement, independent adoption or official acceptance.


## First full replay result — 29 November 2026

The first exact-head full replay completed on commit `0c615fd628b492ef547308e129b46ba5509b4b6f` in [workflow run 46300159102](https://github.com/Iniwura/falsum/actions/runs/46300159102). The source cohort and owner-disjoint split tests passed. The generated dataset contained 156 pairs across all 26 frozen repositories and 18 owners:

| Split | Pairs |
|---|---:|
| Train | 103 |
| Validation | 34 |
| Holdout | 19 |
| Total | 156 |

The source-owner audit reported no owner shared between train, validation and holdout. The official MiniCheck dataset gate then failed closed on the training split:

- Surface probe: **66.7%**, above the pinned 65% maximum. A bag-of-words probe could identify the chosen answer from the rejected answer without seeing the prompt.
- Unique rejected answers: 100%.
- Length shortcut: 50%.
- Held-out leakage: 0%.
- The separate corpus audit also reported `unique_prompts=false`; this is retained as a warning, not silently deduplicated.

No adapter training, validation scoring, holdout evaluation or package export ran. The 66.7% result is a dataset-quality failure, not a model score. Do not weaken the official threshold, change the frozen source split, or tune against the holdout to force a pass.

The same run exposed a workflow evidence-path bug: `EVIDENCE_DIR` was relative, but the gate step changes its working directory to the pinned adapter kit before copying the log. The copy therefore failed, and the first aggregate artifact did not contain the full dataset-gate log. [Commit d0f2e83](https://github.com/Iniwura/falsum/commit/d0f2e83bf565dc0b00ead760234dd34822783542) changes the evidence directory to an absolute runner-temp path and uploads the entire aggregate evidence directory, with missing artifacts treated as an error. The corrected workflow rerun must preserve the gate log even if the dataset remains blocked.

This negative result reinforces the existing limitations: the answers are FALSUM-generated rather than human-authored or provider responses, the labels come from one publisher, and the corpus is not Anjoman-eligible. **No score increase is warranted.**


## Corrected evidence-path replay — verified (29 November 2026)

[Workflow run 46302205408](https://github.com/Iniwura/falsum/actions/runs/46302205408) ran on exact head `ccafa90d03dd03ebe5d5e0284d2df604fe8fedd3`. The absolute runner-temp evidence directory was exported by the first shell step. The workflow then staged the evidence in a non-hidden workspace directory, and the aggregate artifact uploaded successfully:

- [Artifact 15326726385](https://github.com/Iniwura/falsum/actions/runs/46302205408/artifacts/15326726385)
- Artifact SHA-256: `c5b5265dafb343b910c6709f0164861ac1e8234b0d7c0b24ba1fbe96e15eb0b5`
- Contents: `data-manifest.json`, `dataset-gate.log`, `replay-summary.json` only (8,990 uncompressed bytes). No prompts, source snippets, checkpoints or model packages.

The exact-head job completed with the intended negative outcome:

- Frozen cohort construction and source-owner split tests: passed.
- Official kit Go tests and adapter-validator build: passed.
- Dataset gate: failed, exit code 1. The captured log confirms 103 train, 34 validation and 19 holdout pairs; surface probe **66.7%** against the pinned 65% maximum. Unique rejected answers 100%, length shortcut 50%, held-out leakage 0%, and mean answer length 386/386 characters.
- Training, foundation download, adapter export and package validation: correctly skipped after the dataset gate failed.
- Final enforcement: failed only because the dataset gate did not pass.

This verifies the artifact-path correction and fail-closed workflow. It does not change the dataset-quality result. The source-owner split is genuinely disjoint, but the answers remain FALSUM-generated, prompts are not unique, labels come from one publisher, and the cohort is not eligible for Anjoman submission. **No adapter score, provider accuracy, Telegraph ranking improvement or internal-score increase is claimed.**
