# Assets, tools, references and design direction

This is an index of the assets already in the repository. Do not duplicate the entire source tree into the handoff folder. The Git tree at the handoff commit is the canonical portable package.

## Repository assets

## Exhaustive Git inventory

The [repository manifest](REPOSITORY_MANIFEST.json) records all **1,002 Git tree entries** present at source commit `8284214f45ade43743fc55d5ae342ab2885b2093`, including every path, mode, object type, Git SHA and available file size. It is a complete inventory of the repository tree at that commit, not a copy of file contents. The manifest excludes itself because it was generated from the preceding tree snapshot. The actual source assets remain in their original repository paths.

| Location | Contents | How to use |
|---|---|---|
| `src/falsum/` | Python package, CLI, evidence checks, source readers, evaluators and phase runners | Primary implementation. Inspect before creating another implementation. |
| `tests/` | Unit, protocol, regression, source-integrity and workflow contract tests | Required guardrails. Add focused tests beside the relevant phase. |
| `data/` | Frozen protocols, benchmark cohorts, source manifests, result JSON and registry snapshots | Treat protocol and source hashes as immutable evidence. |
| `data/snapshots/` and `data/phase5bo-registry-snapshots/` | Archived advisory/registry source snapshots and digest sidecars | Re-authenticate before use. Do not call old snapshots current feeds. |
| `evidence/` | Public-safe status snapshots and release-gate evidence | Distinguish historical readback from current network state. |
| `examples/` | Example input requests and reproducible cases | Use for docs and local demonstrations. |
| `scripts/` | Phase-specific build, replay and audit runners | Use the exact report's command. |
| `.github/workflows/` | CI, source replay, live read-only probes, browser checks | Inspect permissions and exact commit before interpreting green runs. |
| `.github/ISSUE_TEMPLATE/` | Independent review, source review and reproduction templates | Invite real outside review; never imply that a form submission occurred. |
| `patches/` | Frozen proposed source/configuration patches, including ResQ Anchor experiments | Proposals are not upstream-accepted fixes. |
| `tools/` | Project support tools | Inspect README/help before execution. |
| `docs/` | Phase reports, architecture, evidence contract, rubric, judge route, history and submission package | Phase report is source of truth for each result. |
| `vercel.json` | Vercel deployment configuration | Deployment state must be verified independently. |
| `pyproject.toml` | Python packaging and CLI entry point | Python 3.11+, package name `falsum-eval`, CLI `falsum`. |
| `README.md` | Current judge-first project overview | Start after this handoff. |

## Key code entry points

- CLI: `src/falsum/cli.py`; package command is `falsum`.
- Unified judge demo: `src/falsum/judge_demo.py`; run with `PYTHONPATH=src python -m falsum.cli judge-demo`.
- Architecture and current intended boundaries: [docs/ARCHITECTURE.md](../ARCHITECTURE.md).
- Evidence format: [docs/EVIDENCE.md](../EVIDENCE.md).
- Draft corpus limitations: [docs/CORPUS.md](../CORPUS.md).
- Historical full development log: [docs/DEVELOPMENT_HISTORY.md](../DEVELOPMENT_HISTORY.md). It was archived on 12 November and is not the latest status.
- Current scorecard: [30 November scorecard](../FALSUM_PREDEMO_SCORECARD_2026-11-30.md).

## Most useful recent evidence and phase reports

- [Phase5BP public answer-quality report](../PHASE5BP_PUBLIC_ANSWER_QUALITY.md): 18/24 integrity checks, 2/6 fully supported actions, 4/6 holds.
- [Phase5DQ VulnRank parsed-projection replay](../PHASE5DQ_VULNRANK_PROJECTION_REPLAY.md): reused 15-case projection; field-provenance compatibility finding, not a new holdout.
- [Phase5DR published-adapter comparison](../PHASE5DR_PUBLISHED_ADAPTER_BASELINE.md): eight preference pairs; bounded agreement result with substantial label and sample limitations.
- [Phase5DS official MiniCheck tokenizer replay](../PHASE5DS_OFFICIAL_MINICHECK_TOKENIZER_REPLAY.md): finite 3,040 checked-in + 3,040 generated vector compatibility per Python version.
- [Phase5DT ReviewBench security ingestion](../PHASE5DT_REVIEWBENCH_SECURITY_INGEST.md): eight previously used source identities; ingestion/provenance only, no new held-out cohort.
- [Phase5DU public EvalPool snapshot probe](https://github.com/Iniwura/falsum/pull/204): current global snapshot is active; per-row membership/use remains unproven.
- [ReviewBench duplicate-scoring regression](https://github.com/Iniwura/falsum/pull/206): merged reproducible patch proposal against the pinned MIT scorer; synthetic minimal counterexample only, no accuracy or upstream-adoption claim. Exact-head run [46355757370](https://github.com/Iniwura/falsum/actions/runs/46355757370).
- [Phase5BN corrected independent holdout](../PHASE5BN_CORRECTED_INDEPENDENT_HOLDOUT.md): 22/24 vs 24/24 external resolver.
- [Phase5BO ecosystem semantics](../PHASE5BO_ECOSYSTEM_SEMANTICS.md): 14/14 structured decision and claim/action selections; display prose is not natural-language scoring.
- [Phase5BQ Anjoman packet preparation](../PHASE5BQ_ANJOMAN_PAIR_PREPARATION.md) and [upload checklist](../PHASE5BQ_ANJOMAN_UPLOAD_CHECKLIST.md): 14 generated/unverified candidates, not submitted.
- [Phase5CY SolSec Telegraph adapter](../PHASE5CY_SOLSEC_TELEGRAPH_ADAPTER.md): safe response mapping; unadjudicated scanner results never become Secure/Insecure.
- [Phase5DF live Intent readback](../PHASE5DF_LIVE_INTENT_READBACK.md): exact live schemas and provider roster observations.
- [Phase5DG contributor row readback](../PHASE5DG_CONTRIBUTOR_ROW_READBACK.md): per-contributor state/provenance readback; historical result only.
- [Phase5CX ResQ full lockfile scan](../PHASE5CX_RESQ_FULL_LOCKFILE_SCAN.md): 160 non-calibration pairs; SemVer decided more cases than FALSUM.
- [Phase5DC ResQ source replay](../PHASE5DC_RESQ_SOLANA_SOURCE_REPLAY_RESULTS_2026-11-29.md), [Phase5DD Anchor ID audit](../PHASE5DD_ANCHOR_PROGRAM_ID_AUDIT.md), [Phase5DL workspace build](../PHASE5DL_RESQ_ANCHOR_WORKSPACE_BUILD.md), [Phase5DN RC4 build](../PHASE5DN_RESQ_ANCHOR_RC4_BUILD.md): preserve all inconclusive outcomes.
- [Phase5DI VulnRank NVD replay](https://github.com/Iniwura/falsum/blob/phase5di-vulnrank-nvd-response-replay-20261129/docs/PHASE5DI_VULNRANK_NVD_RESPONSE_REPLAY.md) remains a failed exact-raw-response replay; do not restart or relax its digest gate.

## Model and runtime artifacts that are not checked into Git

- A quarantined ModernBERT/LoRA research artifact is referenced by the historical Phase5CQ workflow and downloaded from GitHub Actions run [41124535661](https://github.com/Iniwura/falsum/actions/runs/41124535661), artifact name `QUARANTINED-FALSUM-MODEL-RESEARCH-NOT-SUBMITTABLE`.
- The historical pilot used 52 synthetic/unreviewed pairs and has zero human reviews. It is not a validated production model, not human-gold trained, and not eligible for network submission.
- The artifact is not a normal source-tree file. Do not copy it into Git or treat it as an approved evaluator. Its use in Phase5CQ was solely for a negative transfer experiment.
- Other temporary model weights, provider responses, downloaded build outputs and workflow artifacts remain outside the repository unless a phase explicitly commits a public-safe snapshot. Follow each report's exact artifact name, SHA-256 and claim boundary.

## External references

### Official Telegraph / Anjoman
- [Telegraph Season II rules](https://hackathon.telegraphprotocol.com/rules)
- [Telegraph official Intent catalogue](https://github.com/telegraphprotocol/bounties/blob/main/docs/INTENTS.md)
- [Official Evaluators bounty #96](https://github.com/telegraphprotocol/bounties/issues/96)
- [Model Economy mission #198](https://github.com/telegraphprotocol/bounties/issues/198)
- [Mission #202](https://github.com/telegraphprotocol/bounties/issues/202)
- [Anjoman evaluation-material contribution requirements](https://anjoman.ai/docs/scoring/contribute-evaluation-data)
- [Telegraph development node](https://devnode.telegraphprotocol.com/)

### Competitor and comparison references
- [AdversarialEval](https://github.com/Ritapossible/AdversarialEval)
- [VulnRank](https://github.com/Sujal-das-00/vulnrank)
- [SolSec](https://github.com/hasip-timurtas/solsec)
- [Real-Vuln-Benchmark](https://github.com/kolega-ai/Real-Vuln-Benchmark)
- [ReviewBench ingestion report](../PHASE5CM_REVIEWBENCH_SECURITY_INGESTION.md)
- [IronBee ingestion report](../PHASE5CO_IRONBEE_SECURITY_INGESTION.md)

Competitor statements on public bounty threads are self-reported unless independently reproduced. Do not copy their claims as facts about FALSUM.

### Public FALSUM surfaces
- [Repository](https://github.com/Iniwura/falsum)
- [Evidence Lab](https://falsum-evidence-lab.vercel.app/)
- [Applications view](https://falsum-evidence-lab.vercel.app/applications/)
- [Five-minute independent reviewer route](../INDEPENDENT_REVIEWER_5MIN.md)
- [Independent reviewer start page](../INDEPENDENT_REVIEWER_START_HERE.md)
- [Final judge experience](../H2_FINAL_JUDGE_EXPERIENCE_2026-11-27.md)
- [Final storyboard](../H2_FINAL_DEMO_STORYBOARD_2026-11-27.md)
- [Submission package draft](../H2_FINAL_SUBMISSION_PACKAGE_2026-11-27.md)
- [Growth evidence](../H2_VERIFIED_GROWTH_EVIDENCE.md)

## Design direction

FALSUM should look and behave like a serious evidence lab, not a generic AI dashboard.

### Product principles
- Make the evidence decision the primary experience: target, version, source identity, verdict, reason and next action.
- Show provenance and uncertainty beside the decision, not hidden behind decorative cards.
- Use a clear hierarchy, restrained palette, consistent typography and spacing, readable tables, and responsive layouts.
- Prefer a focused main column and direct drill-down over persistent side panels or crowded dashboards.
- Use explicit state labels such as `Verified`, `Unknown`, `Needs review` and `Inconclusive`. Never turn an unadjudicated result green or red as though it were truth.
- Do not invent charts, activity, user counts, rankings, network status, model confidence or testimonials.
- No AI-generated filler copy, oversized taglines, decorative badges, redundant labels or vague helper text.
- The judge should understand the purpose, evidence and limitation in seconds.

### Visual references
- [Lurais](https://lurais.framer.website/)
- [Verris](https://verris.framer.website/)
- Product-quality direction: Linear and Apple Notes, adapted to a security evidence workflow.
- These are references for clarity, typography, spacing and polish. Do not clone their branding or layouts.

### Demo design
The existing four-minute storyboard is [here](../H2_FINAL_DEMO_STORYBOARD_2026-11-27.md). It is a prepared script, not a recorded demo. The older 1080p Chromium capture PR #29 is not final. Do not spend time polishing a video until the internal score reaches 90/100 and the owner approves the demo.

## Toolchain and environment

- Required base: Python 3.11+.
- Package install: `python -m pip install -e .`.
- Main tests: `PYTHONPATH=src python -m unittest discover -s tests -v`.
- CLI: `PYTHONPATH=src python -m falsum.cli judge-demo`.
- Some phases use Node/npm, pinned `semver`, PyPI `packaging`, Rust/Cargo, Solana CLI, Anchor CLI, or a pinned third-party repository. Follow each phase's exact toolchain note; do not infer compatibility from machine defaults.
- GitHub Actions is the reproducible execution layer. Record exact workflow run IDs and commit SHAs.
- Vercel free deployment quota has previously blocked deployment attempts. A blocked deploy is not a code/test failure and should not be "fixed" by repeated deploy spam or unapproved billing changes.

## Security and licensing

- External source projects must be pinned to exact commits and license-checked before replay.
- Keep raw provider response bodies, personal addresses, wallet data, API tokens, secrets and payment metadata out of public artifacts.
- Public-safe aggregate reports are preferred.
- A patch in `patches/` is a FALSUM proposal unless an upstream maintainer accepts it.
