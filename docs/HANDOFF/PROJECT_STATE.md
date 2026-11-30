# FALSUM project state

**Snapshot date:** 30 November 2026  
**Main head inspected:** `e97b9bdd542ddeba2dda1452ab879299375ccc36`  
**Handoff merge commit:** `810129c8d3cdb3ebc4ae5a57d1f470853d15159d` (docs-only merge; later commits only refresh handoff metadata). Always inspect live main before acting.  
**Last main commit:** `e97b9bdd542ddeba2dda1452ab879299375ccc36` — merge of PR #203 / Phase5DT

## Product and architecture

FALSUM is a Python-first evidence and evaluation lab. Its core workflow is:

1. Identify the exact ecosystem, package/program, version and target.
2. Bind the claim to immutable upstream source or advisory bytes.
3. Interpret supported version intervals with ecosystem-native semantics.
4. Validate response claims, citations, target identity and remediation actions.
5. Return a supported decision or an explicit unknown/hold when evidence is insufficient.
6. Preserve protocols, source hashes, tests, run artifacts and claim limits so another developer can reproduce the result.

Primary target: `SECURITY_REVIEW_GENERAL`. Official bounty #96 and the official Intent catalogue map this child Intent to the `SECURITY_REVIEW` judgment family. This is an Intent mapping, not proof that FALSUM has a registered adapter or maintainer acceptance.

The project includes several distinct strands:
- source-authenticated advisory/version applicability checks across package ecosystems;
- public-provider response integrity and answer-quality evaluation;
- balanced and corrected independent reference comparisons;
- Solana/Anchor and Rust source/build investigations;
- read-only Telegraph Intent, provider and evaluation-pool readbacks;
- a public evidence/judge experience and repeatable GitHub Actions workflows.

Do not collapse these into a claim that one model or one adapter has passed all of them.

## 30 November current overlay and verified status

This overlay supersedes the 29 November snapshot details below wherever they conflict. Re-fetch main, PR #204 and Actions before each new change.

- Main at this checkpoint: `e97b9bdd542ddeba2dda1452ab879299375ccc36`.
- Current implementation work: [PR #204, Phase5DU](https://github.com/Iniwura/falsum/pull/204). The latest code/test head at this checkpoint is `39ea5d35ad2c6ba6464cb6132e3e71174632b697`. [Foundation run 46345520525](https://github.com/Iniwura/falsum/actions/runs/46345520525) passed the full 1,782-test suite on Python 3.11, 3.12 and 3.13, including all 16 Phase5DU tests on each version. The preceding dedicated [Phase5DU live run 46345306436](https://github.com/Iniwura/falsum/actions/runs/46345306436) passed 14 focused tests and read the public aggregate endpoint at epoch 83; [artifact 15344081148](https://github.com/Iniwura/falsum/actions/runs/46345306436/artifacts/15344081148).
- The preceding code/test heads also passed [Phase5DU run 46343807778](https://github.com/Iniwura/falsum/actions/runs/46343807778) with 8 tests; the current c6c9 head adds the chunked IncompleteRead regression and passed all 10 tests in run 46344727440. [Foundation run 46343807804](https://github.com/Iniwura/falsum/actions/runs/46343807804) passed Python 3.11, 3.12 and 3.13. Seven automated review findings were answered and all seven inline threads were resolved. A further re-review was requested; inspect any new findings before merge.
- [Phase5DU original live snapshot run 46338250883](https://github.com/Iniwura/falsum/actions/runs/46338250883) observed HTTP 200 at epoch 83, 1,379 eligible rows, 44 rejected near-duplicates, and 11/11 eligible submitters against a minimum of 3. Latest and active snapshots matched. This is global pool state only. The public API does not expose FALSUM row membership or miner use.
- Vercel preview status is failed due to the free-tier daily deployment quota. No upgrade/payment is authorized. Branch-protection requirements could not be inspected because the GitHub integration returned 403 for the protection endpoint; do not bypass the failed status or assume it is non-required. PR #204 remains open pending exact-head broad checks and confirmation of required-check policy.
- Fixed internal score remains 78/100: 19/20 technical, 17/20 coverage/originality, 13/20 measured improvement, 18/20 evidence/reproducibility, 11/20 ecosystem impact/adoption. The official rubric is separately verified in `docs/H2_EVALUATORS_RUBRIC_2026-11-27.md`; organizer score remains unknown.

### 30 November phase updates

- **Phase5DT / PR #203:** MIT-licensed ReviewBench source ingestion: eight PRs from eight owners, 42 primary human-audited findings after excluding Semgrep-derived rows. These exact eight PR identities and 52 records were already ingested in Phase5CM. Zero new source identities; not a blind holdout, not same-intent provider responses, and no accuracy metrics were computed.
- **Phase5DS / PR #202:** current official MiniCheck tokenizer path passed 3,040 checked-in and 3,040 generated vectors under Python 3.11, 3.12 and 3.13. Finite tokenizer compatibility only; no training or model-quality result.
- **Phase5DR / PR #201:** eight preference pairs / six GHSA IDs: verdict-only 6/8, context-aware SemVer 7/8, FALSUM source-bound 8/8, published external adapter 6/8. Small, reused, author-reviewed preferences; no blind holdout, independent AppSec gold or statistically established improvement.
- **Phase5DQ / PR #200:** 15 reused CVE projections; 5/5 NVD-primary cases conform, while 10/10 cases without NVD-primary metrics emit a secondary/CNA value in the declared field. Reused cohort, not a new holdout or accuracy result.
- **Phase5DP / PR #197:** source-pinned Telegraph adapter-kit class patch proposal. 18 mismatches / 13 matches within a 31-family whitelist. Versioned source conflict, not maintainer-confirmed or upstream-adopted.
- **Phase5DU / PR #204:** public active-snapshot probe plus fail-closed transport hardening. Global active snapshot is not proof of per-row inclusion or miner use.

### Current verified status

### Internal score

The fixed internal score is **78/100**, not 90. Breakdown: technical 19/20, coverage/originality 17/20, measured improvement 13/20, evidence/reproducibility 18/20, ecosystem impact/adoption 11/20. No score increase is recorded for the recent SolSec or ResQ build investigations. Official organizer score remains unknown.

### Main branch

- Historical 29 November head: `336d36b7ed62186a088315347f1fa80a0176caf6`; current main is listed in the overlay above.
- Commit is a merge of the frozen Phase5DL workspace-member experiment and Phase5DM/5DN toolchain follow-ups.
- Latest documented ResQ/Anchor RC4 + Solana 3.1.10 arm: **INCONCLUSIVE**. No `.so` program binary was produced.
- Phase5DL and Phase5DN preserve their negative/inconclusive outcomes. They do not prove the ResQ project is unbuildable.
- The handoff snapshot was independently read from GitHub on 29 November 2026.

### Security evaluation and measurement evidence

- Phase5BJ fresh public-provider holdout: Django 3.2.0 produced 66 reported references; 38 canonical sources resolved, 27 applicable and 39 unknown/insufficient. lodash 4.18.1 returned zero references. An independently implemented version-aware baseline agreed on all 66 rows. This is source-bound replay, not human AppSec gold, recall or superiority.
- Phase5BI bounded measurement: accept-all showed 12 references including 2 known version-inapplicable; the reviewed gate showed 10 and suppressed both. Narrow historical result only.
- Phase5BN corrected independent holdout: FALSUM 22/24 versus external version resolver 24/24. Two FALSUM abstentions remain. This is not a perfect result.
- Phase5BO ecosystem-native semantics: 14/14 decisions and 14/14 structured claim/action selections against frozen snapshots. Option prose is display-only, not natural-language scoring.
- Phase5BP public answer-quality: 18/24 source-bound integrity checks, 2/6 fully supported actions, 4/6 held for review. Not human AppSec gold.
- Phase5CV external paid-response replay (open PR #167): FALSUM is dominated by the stronger context-aware Verified Ask baseline on the frozen cohort. FALSUM had zero false accepts but 22 false rejects, 63.84% graded coverage and 80.53% selective accuracy. The baseline had zero false accepts, two false rejects, 84.18% coverage and 98.66% selective accuracy. Treat as a negative result, not an improvement.
- Phase5CQ IronBee local-context transfer (open PR #160): verdict/category baseline 38/46 pair equivalents (0.826 micro concordance); FALSUM context and BM25 each 17/46 (0.370). FALSUM is below the trivial category baseline. Labels are model-panel-relative, not human gold. This is a negative result.

### Solana and ResQ work

- Phase5CY connects pinned MIT-licensed SolSec 0.2.1 to Telegraph's response contract. Both published reentrancy fixtures produced the same nine findings (four high reentrancy, five medium unchecked-account). The secure README fixture expected zero but did not match. Protocol v2 maps unadjudicated scanner output to `Needs changes`, never to Secure/Insecure. This is owner-run compatibility, not accuracy or adoption.
- Phase5CZ anchors each scanner snippet to exact source lines and fixture identity. All 18 findings passed those source bindings in the owner-run workflow. No score increase.
- Phase5DA's matched patch experiment improved one published secure fixture's reentrancy result while preserving vulnerable findings, but later full/holdout work must be checked before making claims.
- Phase5CX full ResQ lockfile replay: on 160 non-calibration pairs FALSUM decided 152/160 while SemVer decided 155/160. The positive cargo-audit references were calibration cases; no new-positive sensitivity or false-rejection rate is established. No score increase.
- Phase5DC/5DD source replay and Anchor ID audit found a likely ResQ Airspace configuration mismatch. This is a configuration finding, not a confirmed production outage or vulnerability.
- Phase5DL added three exact root-level Anchor workspace members. It did not produce a program binary.
- Phase5DN tried Anchor CLI 1.0.0-rc.4 with Solana CLI 3.1.10. It reached the CLI build stage but failed with a program-ID mismatch diagnostic before compilation; zero binaries. The cause was not established. Result remains **INCONCLUSIVE**.

## Telegraph and Anjoman state

- Official Intent readback (Phase5DF) found `SECURITY_REVIEW_GENERAL` listed with 37 Providers; `VULNERABILITY_TRIAGE_GENERAL` with 41; `CODE_PATCH_VERIFY_GENERAL` with 26; `SMART_CONTRACT_AUDIT_GENERAL` with 20 but no complete typed response schema. Provider counts are roster counts, not uptime or quality.
- Historical Anjoman readback reports 20/20 eligible rows for an operator-reported Privy address. Aggregate pool evidence showed 1,379 rows and 11 submitters at epoch 72. Public readbacks do not identify whether individual rows are in the active snapshot or used for ranking. Eligibility is not maintainer acceptance, active use or ranking.
- A separate generated 14-row V2 Anjoman candidate packet remains unsubmitted. Its provenance is generated/unverified. It has no eligibility result or human adjudication.
- No live registered FALSUM scoring adapter, maintainer acceptance or ranking uplift is verified.
- ACP is suspended and excluded from the current plan.

## Open pull requests at 30 November checkpoint

| PR | Branch / topic | State and decision |
|---|---|---|
| [#204](https://github.com/Iniwura/falsum/pull/204) | Phase5DU live EvalPool status and transport integrity | Open. Previous code/test head passed the focused 8-test workflow and Python 3.11–3.13 foundation matrix. Latest docs-only head triggered a fresh workflow set; re-check exact head and review before merge. Vercel free-tier quota is a deployment limitation, not a code-test result. |
| [#192](https://github.com/Iniwura/falsum/pull/192) | SECURITY_REVIEW adapter route | Draft. Keep blocked: official node catalogue says judgment while pinned kit says hybrid; model-quality gate failed. Do not export/register under disputed class. |
| [#193](https://github.com/Iniwura/falsum/pull/193) | Multi-repo source-owner-disjoint holdout | Draft. Dataset gate failed at 66.7% surface leakage vs 65% maximum. No training or holdout score. Preserve failure. |
| [#184](https://github.com/Iniwura/falsum/pull/184) | Exact NVD raw-response replay | Open/blocked. Zero of 15 original raw-body digests re-authenticated; zero comparisons ran. Do not weaken hashes or substitute current bytes. |
| [#167](https://github.com/Iniwura/falsum/pull/167) | Phase5CV external paid-response replay | Open. Stronger context-aware baseline dominates FALSUM. Preserve as a negative result. |
| [#160](https://github.com/Iniwura/falsum/pull/160) | Phase5CQ IronBee context transfer | Open. Category-only baseline outperforms FALSUM. Preserve as a negative result. |
| [#29](https://github.com/Iniwura/falsum/pull/29) | Phase4D demo capture | Open/draft, stale. Not a final demo; no video work below 90. |

The exact open-PR list can change. Re-fetch it before acting.

## External developer and growth evidence

- Truvian maintainer checked two stored memo fixtures field-for-field in issue #97.
- Swiftbot Labs reconciled original ledger counts.
- RealVuln maintainer merged and deployed a deterministic maximum-matching correction after FALSUM's reproduction (upstream PR #70). This is genuine external benchmark impact, not Telegraph ranking uplift.
- Independent Solana reproduction request #113 remains awaiting a developer replay.
- Do not inflate specific maintainer feedback into general adoption, accepted integration or user retention.

## Decision history

- The earlier 96/100 is historical.
- The independent judge-style 84/100 is also historical and is not the current fixed score.
- The current scorecard reset the fixed internal gate to 78/100.
- The owner requires at least 90/100 before demo.
- Do not increase the score simply because a phase, PR or CI run is green.
