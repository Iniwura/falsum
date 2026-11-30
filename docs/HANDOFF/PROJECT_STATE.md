# FALSUM project state

**Snapshot date:** 30 November 2026  
**Project code/evidence snapshot:** `74d4daeb4fb32541f1078970222511702d4162df`  
**Current main head:** `74d4daeb4fb32541f1078970222511702d4162df` (includes merged PR #213). Always inspect live main before acting.  
**Last main commit:** `Merge PR #213: ResQ original-ID SBF runtime verification`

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

## Current verified status

### Internal score

The fixed internal score is **78/100**, not 90. Breakdown: technical 19/20, coverage/originality 17/20, measured improvement 13/20, evidence/reproducibility 18/20, ecosystem impact/adoption 11/20. No score increase is recorded for the recent SolSec or ResQ build investigations. Official organizer score remains unknown.

### Main branch

- Exact head: `74d4daeb4fb32541f1078970222511702d4162df`.
- PR #213 is merged. The strict Phase5DX/DY/DZ route passed on exact head `a1a5b2691d4757df424bdb0b877816464b63d0c1`: three SBF builds, 42 ProgramTest tests passed, 0 failed/ignored, and all 31 expected upstream integration tests passed exactly once. Phase5DZ ran against the compiled SBF outputs under pinned Agave ProgramTest.
- This is local SBF compilation and local SBF execution only. It does not establish public-cluster deployment, original private-key possession, security certification, independent reproduction or maintainer adoption.
- Phase5DL and Phase5DN remain valid historical negative/inconclusive outcomes for their separate build attempts; PR #213 does not retroactively change those results.
- The live main head was independently read from GitHub on 30 November 2026.

### Security evaluation and measurement evidence

- Phase5BJ fresh public-provider holdout: Django 3.2.0 produced 66 reported references; 38 canonical sources resolved, 27 applicable and 39 unknown/insufficient. lodash 4.18.1 returned zero references. An independently implemented version-aware baseline agreed on all 66 rows. This is source-bound replay, not human AppSec gold, recall or superiority.
- Phase5BI bounded measurement: accept-all showed 12 references including 2 known version-inapplicable; the reviewed gate showed 10 and suppressed both. Narrow historical result only.
- Phase5BN corrected independent holdout: FALSUM 22/24 versus external version resolver 24/24. Two FALSUM abstentions remain. This is not a perfect result.
- Phase5BO ecosystem-native semantics: 14/14 decisions and 14/14 structured claim/action selections against frozen snapshots. Option prose is display-only, not natural-language scoring.
- Phase5BP public answer-quality: 18/24 source-bound integrity checks, 2/6 fully supported actions, 4/6 held for review. Not human AppSec gold.
- Phase5DI exact NVD replay (open PR #184): v1 failed closed at the first raw-response digest mismatch; zero of 15 response digests authenticated and zero VulnRank comparisons ran. The Phase5DG artifact retained only aggregate metadata/hashes, not raw NVD response bodies, so the original exact-byte replay is not reconstructable.
- Phase5DI envelope diagnostic (open draft PR #222): one complete four-request run returned HTTP 200 for every request. All four raw body hashes and top-level NVD timestamps differed, while the canonical full-payload hash excluding only that top-level timestamp was identical across both User-Agent profiles. Two earlier runs were incomplete due to timeouts. Current `lastModified` and `vulnStatus` differ from Phase5DG, but the inspected CVSS v3.1 secondary metric remains unchanged. This is a one-CVE source diagnosis, not a 15-case provider comparison.
- Phase5DS MiniCheck tokenizer integration (open draft PR #221): 3/3 Python runtimes passed 10 release-lock regression tests and the official tokenizer gate; 3,040 checked-in and 3,040 Foundation-derived vectors per runtime had zero mismatches. This is tokenizer/toolchain compatibility only, not model quality or security accuracy.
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
- Phase5DX/DY/DZ later passed the stricter source-ID-corrected SBF build/runtime gate and were merged in PR #213. The exact report and artifact hashes are in that PR. This remains local ProgramTest evidence, not deployment or external adoption.

## Telegraph and Anjoman state

- Official Intent readback (Phase5DF) found `SECURITY_REVIEW_GENERAL` listed with 37 Providers; `VULNERABILITY_TRIAGE_GENERAL` with 41; `CODE_PATCH_VERIFY_GENERAL` with 26; `SMART_CONTRACT_AUDIT_GENERAL` with 20 but no complete typed response schema. Provider counts are roster counts, not uptime or quality.
- Historical Anjoman readback reports 20/20 eligible rows for an operator-reported Privy address. Aggregate pool evidence showed 1,379 rows and 11 submitters at epoch 72. Public readbacks do not identify whether individual rows are in the active snapshot or used for ranking. Eligibility is not maintainer acceptance, active use or ranking.
- A separate generated 14-row V2 Anjoman candidate packet remains unsubmitted. Its provenance is generated/unverified. It has no eligibility result or human adjudication.
- No live registered FALSUM scoring adapter, maintainer acceptance or ranking uplift is verified.
- ACP is suspended and excluded from the current plan.

## Open pull requests at handoff

| PR | Branch / topic | State and decision |
|---|---|---|
| [#184](https://github.com/Iniwura/falsum/pull/184) | Phase5DI exact NVD replay against VulnRank | Open/draft. v1 raw-body gate failed closed: 0/15 digests authenticated, 0 provider comparisons. Do not relax the frozen protocol. |
| [#222](https://github.com/Iniwura/falsum/pull/222) | Phase5DI NVD response-envelope diagnostic | Open/draft. Three current responses showed volatile top-level timestamp and later NVD metadata drift; fourth request timed out, and a second run timed out on its first request. No VulnRank code executed. |
| [#221](https://github.com/Iniwura/falsum/pull/221) | Phase5DS Foundation release digest lock | Open/draft. Exact-head Python 3.11/3.12/3.13 tests and official tokenizer replay passed; no score impact. |
| [#167](https://github.com/Iniwura/falsum/pull/167) | Phase5CV external paid response replay | Open. Completed negative benchmark; stronger baseline dominates. Preserve report and decide with the owner whether to merge as transparent negative evidence. |
| [#160](https://github.com/Iniwura/falsum/pull/160) | Phase5CQ IronBee context transfer | Open. Completed negative result; verdict/category baseline outperforms FALSUM. Preserve report and decide with the owner whether to merge as transparent negative evidence. |
| [#29](https://github.com/Iniwura/falsum/pull/29) | Phase4D real Chromium 1080p demo capture | Open/draft, stale. Actual capture workflow exists, but video review/subtitle/audio editing were not completed. Do not call it a final demo. |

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
