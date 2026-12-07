# Repository closeout inventory — 2026-12-07

Baseline: [fe1b7f421d8996a3744d882d970aceb1aea4d96e](https://github.com/Iniwura/falsum/commit/fe1b7f421d8996a3744d882d970aceb1aea4d96e), before this documentation-only branch. At the time of the initial inventory, 284 branches, 37 open PRs and 1,146 tracked blobs were observed. These counts exclude the new hygiene branch. The prior README had 65,319 characters; its exact content remains at the baseline commit.

## Preserve

- Frozen evaluator 8760bdf222253130b47f78af5f315ecf035d9705; frozen competition package 63d8e031d2837d804c84b5b633916c73436d3908.
- Commercial supplemental snapshot 7d020b1dcf9ff865a31469c7a4cbc4284c0db5ef, PR #271 and its head branch; the submission links to it. Do not merge it simply for cleanliness.
- Production presentation fe1b7f421d8996a3744d882d970aceb1aea4d96e, PR #272, all prior evidence, public reviewer comments and all submitted demo URLs.
- PRs with unique experiments, failures or dependency chains until their evidence and references have been reconciled.
- Historical registry snapshots, source fixtures and evidence files. The largest tracked file is the pinned PyPI pymongo registry snapshot (6,028,429 bytes); size alone is not grounds for deletion.

## Open PR inventory

The following is a point-in-time inventory, not a decision to close every row. The selected mission scope excludes #33; historical PRs #269 and #270 should be classified as withdrawn from the entry, not deleted from history. PR #270 depends on #269. Other stacked PRs also require dependency review.

| PR | Base | Head | Disposition |
|---|---|---|---|
| [#271](https://github.com/Iniwura/falsum/pull/271) | `main` | `docs/commercial-missions-execution-ledger-20261204` | Preserve — submitted evidence |
| [#270](https://github.com/Iniwura/falsum/pull/270) | `feat/mission33-soc-triage` | `fix/mission33-tokenhub-international-20261204` | Excluded mission; preserve history, candidate for closure |
| [#269](https://github.com/Iniwura/falsum/pull/269) | `main` | `feat/mission33-soc-triage` | Excluded mission; preserve history, candidate for closure |
| [#260](https://github.com/Iniwura/falsum/pull/260) | `main` | `research/season2-solana-dependency-source-review-20261201` | Retain pending reachability and link review |
| [#259](https://github.com/Iniwura/falsum/pull/259) | `feat/phase5cv-paid-response-replay-20261129` | `research/season2-scope-aligned-evaluator-20261201` | Retain pending reachability and link review |
| [#258](https://github.com/Iniwura/falsum/pull/258) | `feat/season2-solana-payment-evidence-20261201` | `feat/season2-solana-invoice-binding-20261201` | Retain pending reachability and link review |
| [#257](https://github.com/Iniwura/falsum/pull/257) | `main` | `research/season2-telegraph-signal-commitment-20261201` | Retain pending reachability and link review |
| [#256](https://github.com/Iniwura/falsum/pull/256) | `main` | `research/season2-telegraph-miner-identity-20261201` | Retain pending reachability and link review |
| [#255](https://github.com/Iniwura/falsum/pull/255) | `main` | `research/season2-realvuln-flow-evaluation-20261201` | Retain pending reachability and link review |
| [#254](https://github.com/Iniwura/falsum/pull/254) | `main` | `research/season2-realvuln-consensus-20261201` | Retain pending reachability and link review |
| [#252](https://github.com/Iniwura/falsum/pull/252) | `main` | `research/season2-acp-public-receipt-replay-20261201` | Retain pending reachability and link review |
| [#251](https://github.com/Iniwura/falsum/pull/251) | `main` | `research/season2-aacr-external-evidence-20261201` | Retain pending reachability and link review |
| [#246](https://github.com/Iniwura/falsum/pull/246) | `main` | `docs/phase5cq-results-20261201` | Retain pending reachability and link review |
| [#245](https://github.com/Iniwura/falsum/pull/245) | `main` | `feat/phase5cq-ironbee-source-anchor-20261201` | Retain pending reachability and link review |
| [#244](https://github.com/Iniwura/falsum/pull/244) | `main` | `docs/phase5eg-final-run-handoff-20261130` | Retain pending reachability and link review |
| [#231](https://github.com/Iniwura/falsum/pull/231) | `main` | `feat/phase5eb-ec-historical-count-fix-20261130` | Retain pending reachability and link review |
| [#228](https://github.com/Iniwura/falsum/pull/228) | `main` | `docs/phase5ea-resq-progress-20261130` | Retain pending reachability and link review |
| [#226](https://github.com/Iniwura/falsum/pull/226) | `main` | `docs/phase5-30nov-scorecard-update` | Retain pending reachability and link review |
| [#224](https://github.com/Iniwura/falsum/pull/224) | `main` | `docs/phase5ea-resq-owner-triage-20261130` | Retain pending reachability and link review |
| [#223](https://github.com/Iniwura/falsum/pull/223) | `main` | `feat/phase5di-v2-canonical-nvd-snapshot-20261130` | Retain pending reachability and link review |
| [#222](https://github.com/Iniwura/falsum/pull/222) | `main` | `diag/phase5di-nvd-response-envelope-20261130` | Retain pending reachability and link review |
| [#221](https://github.com/Iniwura/falsum/pull/221) | `main` | `fix/phase5ds-release-digest-lock-20261130` | Retain pending reachability and link review |
| [#217](https://github.com/Iniwura/falsum/pull/217) | `main` | `phase5ea-resq-review-queue` | Retain pending reachability and link review |
| [#215](https://github.com/Iniwura/falsum/pull/215) | `main` | `phase5be-acp-lifecycle-hardening` | Retain pending reachability and link review |
| [#212](https://github.com/Iniwura/falsum/pull/212) | `main` | `feat/agent-evidence-heartbeat-20261130` | Retain pending reachability and link review |
| [#211](https://github.com/Iniwura/falsum/pull/211) | `main` | `docs/2026-11-30-verified-checkpoint` | Retain pending reachability and link review |
| [#210](https://github.com/Iniwura/falsum/pull/210) | `main` | `fix/pypi-package-identity-20261130` | Retain pending reachability and link review |
| [#209](https://github.com/Iniwura/falsum/pull/209) | `main` | `phase5du-touchstone-provenance-20261130` | Retain pending reachability and link review |
| [#207](https://github.com/Iniwura/falsum/pull/207) | `main` | `feat/phase5dv-evalpool-status-20261130` | Retain pending reachability and link review |
| [#205](https://github.com/Iniwura/falsum/pull/205) | `main` | `docs/refresh-handoff-20261130` | Retain pending reachability and link review |
| [#204](https://github.com/Iniwura/falsum/pull/204) | `main` | `feat/phase5du-evalpool-snapshot-status-20261130` | Retain pending reachability and link review |
| [#193](https://github.com/Iniwura/falsum/pull/193) | `feat/security-review-adapter-route` | `feat/phase5e-multicluster-holdout-20261129` | Retain pending reachability and link review |
| [#192](https://github.com/Iniwura/falsum/pull/192) | `main` | `feat/security-review-adapter-route` | Retain pending reachability and link review |
| [#184](https://github.com/Iniwura/falsum/pull/184) | `main` | `phase5di-vulnrank-nvd-response-replay-20261129` | Retain pending reachability and link review |
| [#167](https://github.com/Iniwura/falsum/pull/167) | `main` | `feat/phase5cv-paid-response-replay-20261129` | Retain pending reachability and link review |
| [#160](https://github.com/Iniwura/falsum/pull/160) | `main` | `feat/phase5cq-ironbee-panel-relative-transfer` | Retain pending reachability and link review |
| [#29](https://github.com/Iniwura/falsum/pull/29) | `main` | `feat/phase4d-authentic-demo-capture` | Retain pending reachability and link review |

## Hygiene procedure

1. Verify the exact main head, all open PRs, tags, branch heads and stacked bases.
2. For each proposed branch removal, show that its exact commit is reachable from a retained ref or create a durable archive ref; verify all submission, README, CI, issue and PR links still resolve. A squash merge does not prove commit reachability.
3. Preserve unresolved/negative evidence, external reviewer attribution and source licenses. Close superseded PRs only with an explicit reason and retained evidence reference. Never rewrite history or delete unique evidence for a smaller branch count.
4. Scan locally for secrets with an approved scanner across reachable history and all retained refs; use redacted findings and never print secret values. Rotate any confirmed exposed credential rather than merely deleting a file.
5. Keep the frozen evaluator and post-cutoff supplemental evidence distinct. No new competition claims, tests presented as historical, or changes to production decisions.

## Initial findings and limits

- No tracked file paths matching obvious environment files, private-key extensions, node_modules, Python caches or video/archive extensions were found in the main tree. This is a filename-only inspection, not a content or historical secrets scan.
- Repository description is blank; set a concise factual description if an authorized repository settings tool is available.
- No branch deletions, PR closures, history rewrites or changes to code/evidence are part of this documentation cleanup. Review required before any destructive action.
- The exact original README and handoff files remain recoverable from the pinned baseline, without moving evidence or breaking historical paths.
