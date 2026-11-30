# FALSUM — verified continuation checkpoint

**Date:** 30 November 2026  
**Repository:** [Iniwura/falsum](https://github.com/Iniwura/falsum)  
**Main SHA inspected:** \`37affe9362a5030a8a38c61d89d606ec6ffc0d5a\`  
**Deadline:** 1 December 2026, 23:59 UTC  
**Internal score:** 78/100  
**Mandatory pre-demo gate:** 90/100

This checkpoint supersedes the earlier handoff's assumption that Phase5DI raw replay might be recoverable by inspecting the digest method. It records verified outcomes, limits, and next actions. It does not authorize merges, submissions, deployments, maintainer contact, uploads of candidate material, payments, wallet actions, or external writes.

## 1. Current FALSUM PR status

| PR | Exact head | State | Verified disposition |
|---|---|---|---|
| [#209](https://github.com/Iniwura/falsum/pull/209) | \`35847c56d14e81309f2e799c21fb7073efcfabc4\` | Open, draft | Nine exact-head GitHub Actions workflows passed. Touchstone provenance hardening; no raw answer reuse. |
| [#207](https://github.com/Iniwura/falsum/pull/207) | `36e76a7305f04fb4210a14732f1ccfbc48426f3e` | Open, not draft | Ten exact-head workflows passed; aggregate-only live EvalPool snapshot, no per-row usage proof; Vercel preview gate unresolved. |
| [#210](https://github.com/Iniwura/falsum/pull/210) | \`c35b7211be09cec2dfcd372267a096c0643b08b7\` | Open, draft | All ten exact-head pull-request workflows passed on final head. Implements PEP 503 PyPI normalization, exact-case Go module identity, and malformed-identity fail-closed tests. |
| [#184](https://github.com/Iniwura/falsum/pull/184) | \`9200b6c44314eb7adde17060efb81813aa9c81b4\` | Open, draft | Exact NVD raw replay failed closed; unrecoverable from retained evidence. |
| [#200](https://github.com/Iniwura/falsum/pull/200) | \`9eb06478ca84d7c24c2b8bc2b3020b6afc072465\` | Closed, merged | Phase5DQ parsed-projection replay; compatibility evidence only. |
| [#202](https://github.com/Iniwura/falsum/pull/202) | \`a3706ee8c2210ed42bf3bcebd3c7447cb274fd69\` | Closed, merged | Phase5DS official MiniCheck tokenizer integration. |
| [#167](https://github.com/Iniwura/falsum/pull/167) | \`784c1ee1a50625edcce12289d93b7e68c84e8485\` | Open, draft | Negative Phase5CV benchmark; response-payload rights unresolved. |
| [#160](https://github.com/Iniwura/falsum/pull/160) | \`dd353a6c48ba65ddbb49fbaf0317ef463bf16ee9\` | Open, draft | Negative Phase5CQ panel-relative transfer experiment. |
| [#192](https://github.com/Iniwura/falsum/pull/192) | \`686e4767aad47e5cecb4241664a40742b5e88eaa\` | Open, draft | Adapter work blocked by unresolved official class conflict and failed model-quality gate. |

The current main SHA and open PR list were re-fetched before this checkpoint. PR #209 and #210 are still based on main \`37affe9362a5030a8a38c61d89d606ec6ffc0d5a\`. No PR was merged or closed in this work.

## 2. Phase5DS — final CI and artifact inspection

PR #202 was merged at \`4ad97ab0d5a06518ba94ca8141b9674e439867b9\`. Final-head workflow [46332082346](https://github.com/Iniwura/falsum/actions/runs/46332082346) completed all 11 GitHub Actions workflows successfully. The dedicated official trainer tokenizer gate passed on Python 3.11, 3.12, and 3.13.

All three aggregate-only artifacts were downloaded and inspected:

| Runtime | Artifact | ZIP SHA-256 | Checked-in vectors | Generated vectors | Mismatches |
|---|---:|---|---:|---:|---:|
| Python 3.11 | [15338810524](https://github.com/Iniwura/falsum/actions/runs/46332082346/artifacts/15338810524) | \`8340a746cf9a4e2cf7a85fca09a6441bd84da3910a68fa08e937cef6816772c1\` | 3,040 | 3,040 | 0 |
| Python 3.12 | [15338576105](https://github.com/Iniwura/falsum/actions/runs/46332082346/artifacts/15338576105) | \`c59413f1e60c8aa37f2e73f4a95d6610b504d5f3f8e29216de23592d09a9336d\` | 3,040 | 3,040 | 0 |
| Python 3.13 | [15338830205](https://github.com/Iniwura/falsum/actions/runs/46332082346/artifacts/15338830205) | \`788fb7d3e92a8ba1488fb44c604c42ebb4b2950a106da8f15f9fc1565fb07376\` | 3,040 | 3,040 | 0 |

Each ZIP contains one JSON aggregate report, not raw test text or tokenizer/model assets. All three reports say \`PASS\`, use the same Foundation tokenizer SHA-256 \`8bfb874b90f3b3ea9481289bf351eef77462f0935f526ea107f53789708cc5d4\`, and record 3,000 seeded random plus 40 fixed/long probes in the generated set. This establishes the tested tokenizer compatibility gate only; it does not establish model quality, security-answer accuracy, universal tokenizer equivalence, adoption, ranking or independent reproduction.

The separate Vercel preview failed on the free-tier daily deployment quota. It is not counted as a code-test failure. No upgrade or payment was attempted.

## 2A. Phase5DV — public EvalPool snapshot readback

Open PR [#207](https://github.com/Iniwura/falsum/pull/207) reads only the documented public aggregate endpoint `/api/evalpool/status?intent_id=SECURITY_REVIEW_GENERAL`. Its exact-head run [46362673384](https://github.com/Iniwura/falsum/actions/runs/46362673384) returned HTTP 200 at 2026-11-30 05:54:26 UTC; all ten GitHub Actions workflows on head `36e76a7305f04fb4210a14732f1ccfbc48426f3e` passed.

The downloaded aggregate artifact [15350443073](https://github.com/Iniwura/falsum/actions/runs/46362673384/artifacts/15350443073) was inspected. ZIP SHA-256: `62967730154367b01a9744bb87893fdf2d475b6eed1ab88c6cbaa3c5e75480ec`; JSON SHA-256: `62165315ad27373ef57d706df94265ad36115d35ae67803923d4ebbe01aee867`. It contains only allow-listed aggregate state:

- Epoch 84; latest snapshot equals active snapshot.
- Corpus `e08f9e9d3077c4f3939a7f9c6267d3fcf512078063fd111892656bcec86efb9c`: 1,379 rows, 11 submitters.
- 1,379 eligible rows; 44 rejected as `near_duplicate`; 11 eligible submitters.
- Runtime `min_submitters=3`, while the published guide states five contributors for question material. The mismatch is reported, not called a confirmed defect.
- `per_row_usage_proven=false`: the public endpoint cannot show whether any specific FALSUM row was assigned to the Ranking half or affected a miner score.

The artifact does not include contributor addresses, row IDs, row hashes, response bodies or per-row assignments. This proves only an active global aggregate snapshot, not FALSUM row membership, use, ranking, adoption or miner-score impact.

The PR remains open and not draft. Its Vercel status is failed due to the free-tier daily deployment quota; the GitHub integration returned 403 when checking branch-protection requirements. Do not bypass or merge while the required-check gate is unresolved. A compatibility comment to the existing Mission 14 discussion was prepared but not posted because the integration returned 403; no alternate account or channel was used, and no outreach should be retried.

## 3. Phase5DI — exact raw NVD replay cannot be recovered

PR #184 exact-head workflow [46250796401](https://github.com/Iniwura/falsum/actions/runs/46250796401) failed closed on the first CVE:

- CVE: \`CVE-2026-136716\`
- Frozen raw-response SHA-256: \`ff6aefe0fe857dab805495f9dff1633476c70ca66960a81cf299ad42638a3ca3\`
- Re-fetched raw-response SHA-256: \`3e2a6729af62e992bd1e40c76a57f11bc1b2eba5860f2e7e4c94d70e6a5cddf3\`
- Matching raw responses: 0/15
- Provider comparisons executed: 0

The source inspection resolves the open question. Phase5DG's \`_fetch_nvd_case\` reads the HTTP body, parses it, and returns its SHA-256; the raw response bytes are not written to the report. The Phase5DG artifact [15302544801](https://github.com/Iniwura/falsum/actions/runs/46243692539/artifacts/15302544801) was downloaded and inspected. Its sole JSON member contains per-CVE response digests, timestamps, CVSS metrics and provenance, but no raw NVD response bodies.

Therefore the old raw bytes cannot be re-authenticated. It is not possible to distinguish true source-content drift from serialization/envelope variation using the retained evidence. Do not relax the hash, substitute a current NVD response, or describe the raw replay as passed. Preserve PR #184's failed result unchanged.

### Phase5DQ is a different, validly bounded result

Merged PR #200 replays the pinned VulnRank code against the sanitized parsed projection from Phase5DG. Final exact-head workflow [46317448220](https://github.com/Iniwura/falsum/actions/runs/46317448220) passed.

The report records:
- 5/5 cases with NVD-primary v3.1 metrics conform to the declared field.
- 10/10 cases without an NVD-primary metric emit a secondary/CNA value in the manifest field described as NVD-primary.
- Numeric score is invariant across all tested metric permutations in 15/15 cases.
- One case is source/type ambiguous after permutation because original metric ordering was not retained.

This is a parsed-projection field-contract compatibility result. It is not exact raw-response replay, provider accuracy, a blind holdout, or a live Telegraph response.

## 4. Official Telegraph class conflict — still unresolved

The authoritative public source heads were re-fetched:

- Node-derived catalogue: \`telegraphprotocol/bounties@d0789fe004372341bf53121e9468ee66bd8bd0b2\`.
- Offline adapter kit: \`telegraphprotocol/telegraph-wasm-baseline@a2f02cd52bff4e2969d5db01658806a2daa22cf5\`.

The bounties repository's \`CONTRIBUTING.md\` says the catalogue and \`tb intent\` output are generated from the node and show the kind the network scores. It says every Intent has the same kind as its family. The node-derived catalogue and live readback classify \`SECURITY_REVIEW\` / \`SECURITY_REVIEW_GENERAL\` as \`judgment\`.

The official adapter kit's \`ResolveClass\` uses a DB-loaded class only when loaded in-process; otherwise it uses its compiled class map. The builder normally runs offline. \`compiledClassOf\` resolves \`*_GENERAL\` IDs by stripping the suffix. The compiled hybrid map explicitly contains \`SECURITY_REVIEW\`, so the offline kit resolves \`SECURITY_REVIEW_GENERAL\` to \`hybrid\`.

This is a real source-version conflict: node-derived \`judgment\` versus offline kit \`hybrid\`. The latest official source heads have not changed since the frozen audit. The live Phase5DW child detail also reports \`evaluation.via=generic\`; this is a separate evaluator-route field and does not identify a family-level adapter or prove row use.

**Decision:** keep PR #192 and stacked PR #193 draft. Do not build or register a package as hybrid while the source conflict remains. The connected Telegraph repositories are read-only; no maintainer confirmation or upstream write is claimed.

## 5. Negative benchmark dispositions

### PR #167 — Phase5CV

Exact-head workflow [46212866638](https://github.com/Iniwura/falsum/actions/runs/46212866638) passed its source replay, but the result is negative relative to the stronger baseline:

| Method | False accepts | False rejects | Coverage | Abstentions | Selective accuracy |
|---|---:|---:|---:|---:|---:|
| Verdict-only | 30 | 0 | 100.00% | 0 | 83.05% |
| Verified Ask | 0 | 2 | 84.18% | 28 | 98.66% |
| FALSUM source-bound | 0 | 22 | 63.84% | 64 | 80.53% |

The 177 graded answers are repeated observations over 18 package/version cases, nine package families and three rounds, forming 27 family-by-round clusters. They are not 177 independent security cases. Verified Ask labels are not independent expert gold. The external repository is MIT-licensed, but the raw third-party miner response payloads are not separately licensed in its notice. Keep the PR draft; do not reuse or redistribute raw responses and do not tune thresholds on this cohort.

### PR #160 — Phase5CQ

Exact-head workflow [46197924230](https://github.com/Iniwura/falsum/actions/runs/46197924230) passed. The frozen panel-relative experiment reports 17/46 pair equivalents for FALSUM context and 38/46 for the literal category-only baseline. FALSUM scored 45/46 candidates; one was abstained on at the 512-token cap. The reference is a published three-model LLM panel, not independent human AppSec finding-level gold. The quarantined adapter was trained on 52 synthetic, unreviewed pairs with zero human reviews. Keep the negative result and model quarantine; do not tune or claim transfer improvement.

Neither negative PR should be edited to improve its frozen result. Any new evaluation requires a separately frozen, licensed cohort and defensible independent references.

## 6. Touchstone same-Intent and data-rights boundary

PR #209's source-pinned audit authenticates the Touchstone commit and files. It found 238 published labels overall and 30 \`VULNERABILITY_TRIAGE_GENERAL\` records across 11 parameter groups (16 \`correct\`, 14 \`empty\`). FALSUM's primary mission is \`SECURITY_REVIEW_GENERAL\`; the Intent schemas and task/reference contracts differ. Touchstone is therefore not a same-Intent corpus for the primary task.

The Touchstone repository declares MIT, but the third-party provider-answer payloads in its raw answer log have no separate license grant in the audited notice. Raw answer reuse remains blocked. The CVSS audit must also keep NVD-primary v3.1 distinct from secondary/CNA values: 9/11 cases have NVD-primary v3.1; two do not; two authority-score disagreements are recorded, one of which is cross-version. This is provenance evidence only, not human AppSec gold or a blind holdout.

## 7. Same-Intent candidate found: PR Guard (not licensed)

A read-only metadata search found a potentially relevant source in [anvithagowda098/pr-guard](https://github.com/anvithagowda098/pr-guard) at exact public main commit `f9c9c3d109fb75c1e2e7fcd61a709867883666a0`:

- The repository README says it uses `SECURITY_REVIEW_GENERAL` for package-version security checks.
- Its `docs/MINERS.md` says miner answers from paid calls are retained as test fixtures; `docs/SUBMISSION.md` says the fixture records include payment proof and receipts.
- The directory `test/fixtures/miner-responses/SECURITY_REVIEW_GENERAL/` at tree SHA `b0481d8550cd7b25f91d75f992072a7ac0b8ae8b` contains 10 named fixture files (eight filenames marked `200-paid`, two marked `500-paid`). The directory tree and filenames were inspected only; no fixture bodies, receipts, transaction hashes, or response payloads were opened, copied, or uploaded.
- The repository API metadata reports `license: null`, and a root `LICENSE` file is absent (404). This means no explicit repository-level reuse license was found for the response fixtures, generated evaluation pairs, or other repository content. The underlying CISA/EPSS/CIRCL sources have their own terms, but those terms do not by themselves license PR Guard's constructed pair dataset. Public visibility is not a reuse license.

This is a plausible same-Intent response-log candidate, but not a licensed corpus. The filenames suggest eight successful HTTP 200 captures and two HTTP 500 captures; this is filename metadata, not a content or quality assessment. The fixture files are not independent gold labels; the public docs do not establish independent human AppSec adjudication for each response. Do not inspect or reuse their raw bodies until the repository owner grants explicit rights and reference-label provenance is independently established.

The separate `evaluation/vulnerability-triage/` directory contains 80 deterministically generated preference pairs for `VULNERABILITY_TRIAGE_GENERAL`, not `SECURITY_REVIEW_GENERAL` provider responses. Its README says the pairs are generated by a deterministic script from a frozen snapshot, with CISA KEV (public domain), FIRST EPSS (free with attribution), and CIRCL/CVE Program data terms as sources. They are not provider-response logs and must not be misclassified as same-Intent security-review evidence.

A wider read-only GitHub search did not establish another licensed, source-disjoint `SECURITY_REVIEW_GENERAL` response/reference corpus. This is a search result, not proof that no such corpus exists.

**Disposition:** keep the PR Guard response fixtures excluded. Revisit only after explicit data-use permission, source/reference terms, and independent adjudication are available. No owner contact or external request was made.

## 7. Verified implementation progress

PR #209 (Touchstone hardening) remains draft at exact head \`35847c56d14e81309f2e799c21fb7073efcfabc4\`; all nine exact-head GitHub Actions workflows passed. It adds immutable source checkout, license-file blob verification, CVE identity checks, strict CVSS family/version validation and separate metric source/type/version reporting.

PR #210 remains draft at exact head \`c35b7211be09cec2dfcd372267a096c0643b08b7\`; all ten exact-head pull-request workflows passed on this final head. The Go case-sensitivity change was implemented in predecessor \`ddbe9490740c1e0b23d1afa84cf71013a4be0703\`; the final commit only clarified the helper docstring. The final-head Foundation matrix ran 1,772 tests on each of Python 3.11, 3.12 and 3.13, and five focused package-identity regression methods passed in each runtime, including Go module path case sensitivity. This is deterministic source-contract correctness, not a measured benchmark improvement.

## 8. Next actions and stop rules

1. Keep PRs #209 and #210 available for owner review; do not merge without explicit owner approval.
2. Do not rerun Phase5DI against mutable current NVD responses. Reopen only if the original raw HTTP bodies are recovered from an authenticated archive.
3. Secure explicit response-data rights and a genuinely same-Intent \`SECURITY_REVIEW_GENERAL\` response/reference cohort before any new benchmark. Public repository code licensing alone is not enough.
4. Obtain genuine independent developer reproduction and human AppSec review through an authorized path. Automated owner-run CI is not human review.
5. Obtain authoritative maintainer reconciliation of the node/kit class conflict before adapter build/export/registration. Current connector access is read-only.
6. Preserve PR #167 and #160 as negative research. Do not modify their protocols, tune on their cohorts, or present their labels as independent human gold.
7. Do not spend the remaining window polishing a demo while the 90/100 gate is unmet.

No merge, external issue, maintainer contact, submission, material upload, wallet action, payment, deployment or demo publication was performed. No independent human review, adoption, ranking change, official acceptance or score increase is claimed.

**Score remains 78/100. The 90/100 demo gate is not met.**
