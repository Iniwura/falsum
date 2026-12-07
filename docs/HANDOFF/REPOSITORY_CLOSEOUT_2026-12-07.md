# Repository closeout inventory — 2026-12-07

Baseline: [fe1b7f421d8996a3744d882d970aceb1aea4d96e](https://github.com/Iniwura/falsum/commit/fe1b7f421d8996a3744d882d970aceb1aea4d96e), before this documentation-only branch. At the time of the initial inventory, 284 branches, 37 open PRs and 1,146 tracked blobs were observed. These counts exclude the new hygiene branch. The prior README had 65,319 characters; its exact content remains at the baseline commit.

## Preserve

- Frozen evaluator 8760bdf222253130b47f78af5f315ecf035d9705; frozen competition package 63d8e031d2837d804c84b5b633916c73436d3908.
- Commercial supplemental snapshot 7d020b1dcf9ff865a31469c7a4cbc4284c0db5ef, PR #271 and its head branch; the submission links to it. Do not merge it simply for cleanliness.
- Production presentation fe1b7f421d8996a3744d882d970aceb1aea4d96e, PR #272, all prior evidence, public reviewer comments and all submitted demo URLs.
- PRs with unique experiments, failures or dependency chains until their evidence and references have been reconciled.
- Historical registry snapshots, source fixtures and evidence files. The largest tracked file is the pinned PyPI pymongo registry snapshot (6,028,429 bytes); size alone is not grounds for deletion.

## Open PR inventory

The following inventory records the original 37 open PRs and their subsequent disposition. Each closed PR retains its original discussion and an explicit closeout note. Every listed head and stacked base branch was checked before closure; neither deletion nor merging was performed.

| PR | Base | Head | Disposition |
|---|---|---|---|
| [#271](https://github.com/Iniwura/falsum/pull/271) | `main` | `docs/commercial-missions-execution-ledger-20261204` | Preserve — submitted evidence package; [7d020b1](https://github.com/Iniwura/falsum/commit/7d020b1dcf9ff865a31469c7a4cbc4284c0db5ef) |
| [#270](https://github.com/Iniwura/falsum/pull/270) | `feat/mission33-soc-triage` | `fix/mission33-tokenhub-international-20261204` | Closed, unmerged; excluded mission; [ef38b55](https://github.com/Iniwura/falsum/commit/ef38b558f3229e57ed9d12d6bb10f0aa6a5eec73) retained |
| [#269](https://github.com/Iniwura/falsum/pull/269) | `main` | `feat/mission33-soc-triage` | Closed, unmerged; excluded mission; [35ff7f7](https://github.com/Iniwura/falsum/commit/35ff7f78e968a9c7a0e15268ef0741c2b46a3cca) retained |
| [#260](https://github.com/Iniwura/falsum/pull/260) | `main` | `research/season2-solana-dependency-source-review-20261201` | Closed, unmerged; historical work; [e0dd828](https://github.com/Iniwura/falsum/commit/e0dd828c44ad59a593334329718fa2b416b26a11) retained |
| [#259](https://github.com/Iniwura/falsum/pull/259) | `feat/phase5cv-paid-response-replay-20261129` | `research/season2-scope-aligned-evaluator-20261201` | Closed, unmerged; historical work; [7b170d2](https://github.com/Iniwura/falsum/commit/7b170d23463a8748c20dd14d34dcd77e1f23612e) retained |
| [#258](https://github.com/Iniwura/falsum/pull/258) | `feat/season2-solana-payment-evidence-20261201` | `feat/season2-solana-invoice-binding-20261201` | Closed, unmerged; historical work; [8416a27](https://github.com/Iniwura/falsum/commit/8416a27cb9f060997bf9c9b88688e52b3ad65367) retained |
| [#257](https://github.com/Iniwura/falsum/pull/257) | `main` | `research/season2-telegraph-signal-commitment-20261201` | Closed, unmerged; historical work; [ea5807c](https://github.com/Iniwura/falsum/commit/ea5807ce352044d4ad132d76bc218be69a47d379) retained |
| [#256](https://github.com/Iniwura/falsum/pull/256) | `main` | `research/season2-telegraph-miner-identity-20261201` | Closed, unmerged; historical work; [e7903ef](https://github.com/Iniwura/falsum/commit/e7903ef033f629a5e05b49fe326539baec8cd85c) retained |
| [#255](https://github.com/Iniwura/falsum/pull/255) | `main` | `research/season2-realvuln-flow-evaluation-20261201` | Closed, unmerged; historical work; [cb85a37](https://github.com/Iniwura/falsum/commit/cb85a373b43aa08de595b67295168241610d9cba) retained |
| [#254](https://github.com/Iniwura/falsum/pull/254) | `main` | `research/season2-realvuln-consensus-20261201` | Closed, unmerged; historical work; [62f2d3c](https://github.com/Iniwura/falsum/commit/62f2d3c2559bc7028e6c66776df1a83e8e244754) retained |
| [#252](https://github.com/Iniwura/falsum/pull/252) | `main` | `research/season2-acp-public-receipt-replay-20261201` | Closed, unmerged; historical work; [a0b7093](https://github.com/Iniwura/falsum/commit/a0b7093c6ba23121237e9c97b4a198c46a030661) retained |
| [#251](https://github.com/Iniwura/falsum/pull/251) | `main` | `research/season2-aacr-external-evidence-20261201` | Closed, unmerged; historical work; [39332fd](https://github.com/Iniwura/falsum/commit/39332fd9d01621f6da01b33e3b731e8d8720033b) retained |
| [#246](https://github.com/Iniwura/falsum/pull/246) | `main` | `docs/phase5cq-results-20261201` | Closed, unmerged; historical work; [d44c5d5](https://github.com/Iniwura/falsum/commit/d44c5d526d391377c07180a1fdff24e4087d09e6) retained |
| [#245](https://github.com/Iniwura/falsum/pull/245) | `main` | `feat/phase5cq-ironbee-source-anchor-20261201` | Closed, unmerged; historical work; [a53e034](https://github.com/Iniwura/falsum/commit/a53e03416d4c565fd365151c0dfd0672d2e0eb25) retained |
| [#244](https://github.com/Iniwura/falsum/pull/244) | `main` | `docs/phase5eg-final-run-handoff-20261130` | Closed, unmerged; historical work; [4bfafd7](https://github.com/Iniwura/falsum/commit/4bfafd778ac3f70fa77b6ad263f0dca67b049428) retained |
| [#231](https://github.com/Iniwura/falsum/pull/231) | `main` | `feat/phase5eb-ec-historical-count-fix-20261130` | Closed, unmerged; historical work; [bd76bfe](https://github.com/Iniwura/falsum/commit/bd76bfe6b6b88b5c489c177432c32eb1d6e6053b) retained |
| [#228](https://github.com/Iniwura/falsum/pull/228) | `main` | `docs/phase5ea-resq-progress-20261130` | Closed, unmerged; historical work; [6c35e95](https://github.com/Iniwura/falsum/commit/6c35e9528b0c192853caf4bc4c8a8a456aac40de) retained |
| [#226](https://github.com/Iniwura/falsum/pull/226) | `main` | `docs/phase5-30nov-scorecard-update` | Closed, unmerged; historical work; [08c9a0b](https://github.com/Iniwura/falsum/commit/08c9a0b708746494a30ffff07fd9875dd8625246) retained |
| [#224](https://github.com/Iniwura/falsum/pull/224) | `main` | `docs/phase5ea-resq-owner-triage-20261130` | Closed, unmerged; historical work; [3e688f5](https://github.com/Iniwura/falsum/commit/3e688f5b3b89d7e334ff3220d69dd47ee75d16ea) retained |
| [#223](https://github.com/Iniwura/falsum/pull/223) | `main` | `feat/phase5di-v2-canonical-nvd-snapshot-20261130` | Closed, unmerged; historical work; [699299c](https://github.com/Iniwura/falsum/commit/699299ce9aecedaf236f3c9c9b8f2b4fbe169642) retained |
| [#222](https://github.com/Iniwura/falsum/pull/222) | `main` | `diag/phase5di-nvd-response-envelope-20261130` | Closed, unmerged; historical work; [7483f5a](https://github.com/Iniwura/falsum/commit/7483f5abf1b88eb6683218a4f16e7fe9c832c4a0) retained |
| [#221](https://github.com/Iniwura/falsum/pull/221) | `main` | `fix/phase5ds-release-digest-lock-20261130` | Closed, unmerged; historical work; [41c0923](https://github.com/Iniwura/falsum/commit/41c09237d2fa908e452d60e86c2ff3166c0d1847) retained |
| [#217](https://github.com/Iniwura/falsum/pull/217) | `main` | `phase5ea-resq-review-queue` | Closed, unmerged; historical work; [bf33d3c](https://github.com/Iniwura/falsum/commit/bf33d3c55596e087518d9cdde0e0e8e6923c865e) retained |
| [#215](https://github.com/Iniwura/falsum/pull/215) | `main` | `phase5be-acp-lifecycle-hardening` | Closed, unmerged; historical work; [67223eb](https://github.com/Iniwura/falsum/commit/67223eb3ec8f8880b866678c4d0216bbd31687fe) retained |
| [#212](https://github.com/Iniwura/falsum/pull/212) | `main` | `feat/agent-evidence-heartbeat-20261130` | Closed, unmerged; historical work; [aff32d1](https://github.com/Iniwura/falsum/commit/aff32d1504ea96c51c2fb011b76cf71730e701dd) retained |
| [#211](https://github.com/Iniwura/falsum/pull/211) | `main` | `docs/2026-11-30-verified-checkpoint` | Preserve — submitted evidence package; [63d8e03](https://github.com/Iniwura/falsum/commit/63d8e031d2837d804c84b5b633916c73436d3908) |
| [#210](https://github.com/Iniwura/falsum/pull/210) | `main` | `fix/pypi-package-identity-20261130` | Closed, unmerged; historical work; [c35b721](https://github.com/Iniwura/falsum/commit/c35b7211be09cec2dfcd372267a096c0643b08b7) retained |
| [#209](https://github.com/Iniwura/falsum/pull/209) | `main` | `phase5du-touchstone-provenance-20261130` | Closed, unmerged; historical work; [35847c5](https://github.com/Iniwura/falsum/commit/35847c56d14e81309f2e799c21fb7073efcfabc4) retained |
| [#207](https://github.com/Iniwura/falsum/pull/207) | `main` | `feat/phase5dv-evalpool-status-20261130` | Closed, unmerged; historical work; [36e76a7](https://github.com/Iniwura/falsum/commit/36e76a7305f04fb4210a14732f1ccfbc48426f3e) retained |
| [#205](https://github.com/Iniwura/falsum/pull/205) | `main` | `docs/refresh-handoff-20261130` | Closed, unmerged; historical work; [015a9e6](https://github.com/Iniwura/falsum/commit/015a9e65f27f1b98014e43c15126fb3a35206cbd) retained |
| [#204](https://github.com/Iniwura/falsum/pull/204) | `main` | `feat/phase5du-evalpool-snapshot-status-20261130` | Closed, unmerged; historical work; [dbd24f1](https://github.com/Iniwura/falsum/commit/dbd24f1426542cfe197b66e0b6c76f8bad5a6b63) retained |
| [#193](https://github.com/Iniwura/falsum/pull/193) | `feat/security-review-adapter-route` | `feat/phase5e-multicluster-holdout-20261129` | Closed, unmerged; historical work; [474d906](https://github.com/Iniwura/falsum/commit/474d906476aa19de1caf422d3e2b333c724c1a8b) retained |
| [#192](https://github.com/Iniwura/falsum/pull/192) | `main` | `feat/security-review-adapter-route` | Closed, unmerged; historical work; [686e476](https://github.com/Iniwura/falsum/commit/686e4767aad47e5cecb4241664a40742b5e88eaa) retained |
| [#184](https://github.com/Iniwura/falsum/pull/184) | `main` | `phase5di-vulnrank-nvd-response-replay-20261129` | Closed, unmerged; historical work; [9200b6c](https://github.com/Iniwura/falsum/commit/9200b6c44314eb7adde17060efb81813aa9c81b4) retained |
| [#167](https://github.com/Iniwura/falsum/pull/167) | `main` | `feat/phase5cv-paid-response-replay-20261129` | Closed, unmerged; historical work; [784c1ee](https://github.com/Iniwura/falsum/commit/784c1ee1a50625edcce12289d93b7e68c84e8485) retained |
| [#160](https://github.com/Iniwura/falsum/pull/160) | `main` | `feat/phase5cq-ironbee-panel-relative-transfer` | Closed, unmerged; historical work; [dd353a6](https://github.com/Iniwura/falsum/commit/dd353a6c48ba65ddbb49fbaf0317ef463bf16ee9) retained |
| [#29](https://github.com/Iniwura/falsum/pull/29) | `main` | `feat/phase4d-authentic-demo-capture` | Closed, unmerged; historical work; [7ca6cc1](https://github.com/Iniwura/falsum/commit/7ca6cc16a9a65be82d6eb8457d875a45d1300dd7) retained |

## Hygiene procedure

1. Verify the exact main head, all open PRs, tags, branch heads and stacked bases.
2. For each proposed branch removal, show that its exact commit is reachable from a retained ref or create a durable archive ref; verify all submission, README, CI, issue and PR links still resolve. A squash merge does not prove commit reachability.
3. Preserve unresolved/negative evidence, external reviewer attribution and source licenses. Close superseded PRs only with an explicit reason and retained evidence reference. Never rewrite history or delete unique evidence for a smaller branch count.
4. Scan locally for secrets with an approved scanner across reachable history and all retained refs; use redacted findings and never print secret values. Rotate any confirmed exposed credential rather than merely deleting a file.
5. Keep the frozen evaluator and post-cutoff supplemental evidence distinct. No new competition claims, tests presented as historical, or changes to production decisions.

## Initial findings and limits

- No tracked file paths matching obvious environment files, private-key extensions, node_modules, Python caches or video/archive extensions were found in the main tree. This is a filename-only inspection, not a content or historical secrets scan.
- Repository description is blank; set a concise factual description if an authorized repository settings tool is available.
- 35 historical PRs were closed without merging; their branches, commit heads, and discussion are retained. PRs #211 and #271 remain open for the pinned submission packages. PR #273 is the documentation-only hygiene review. No branch deletions, history rewrites or changes to code/evidence occurred. Review required before any destructive action.
- The exact original README and handoff files remain recoverable from the pinned baseline, without moving evidence or breaking historical paths.

## Final queue verification

At the post-closure check, 3 PRs were open (#211, #271, #273). The 285 retained branches include the new hygiene branch. Branch deletion is deferred: the available repository interface does not provide branch deletion, and each candidate must be checked for unique work and submitted links. Full content/history secret scanning is not performed. The historical README disclosure archive was restored inline after release integrity checks rejected its removal. All 16 PR workflows passed at `e9a4ac2657545e7262b1aa26735c14ca5b923e7e` before this inventory-only update.
