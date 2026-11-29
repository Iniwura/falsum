# FALSUM pre-demo scorecard — 29 November 2026

**Status: below the required pre-demo threshold. No demo or official submission is authorized.**

## Fixed internal sprint score

The five-category internal rubric remains unchanged. This is a project-readiness assessment, not Telegraph's official score.

| Internal criterion | Score |
| --- | ---: |
| Technical quality | 19/20 |
| Evaluation coverage and originality | 17/20 |
| Measured improvement | 12/20 |
| Evidence and reproducibility | 19/20 |
| Ecosystem impact and adoption | 11/20 |
| **Total** | **78/100** |

**Required pre-demo threshold: 90/100. Gap: 12 points.**

One evidence/reproducibility point is added for Phase5CP's exact reconstruction of all seven published prompts across 144 changed source files, with every prompt hash and input-shape field matching. This does not measure FALSUM accuracy or security correctness. The RealVuln maintainer's adoption of the order-invariance correction remains genuine external benchmark impact, but it does not establish Telegraph evaluator-material acceptance, Solana application adoption, or Telegraph network usage. The ResQ integration adds real Solana application compatibility, but its four measured cases are all positive, its negative controls are previously used calibration cases, and no ResQ maintainer adoption or independent reproduction is verified. The Phase 5CA corpus remains failed at its frozen data-integrity gate and produced no candidate comparison.

The separate 84/100 judge-style audit used the Evaluators-specific weighting, but it is not an organizer score and is not the active five-category sprint gate. The 96/100 readiness estimate is a historical internal assessment. Neither replaces this current fixed 78/100 sprint score.

## Official Season II Evaluators criteria — separate from the internal score

The [official rules page](https://hackathon.telegraphprotocol.com/rules) defines Evaluators as an evaluation adapter, evaluation material, or both. The repository's [Evaluators rubric extraction note](H2_EVALUATORS_RUBRIC_2026-11-27.md) records the track-specific criteria from the official client bundle:

| Official Evaluators criterion | Weight |
| --- | ---: |
| Measurement validity, quality discrimination, and baseline evidence | 40 |
| Integrity and robustness | 15 |
| Reproducibility and protocol compatibility | 10 |
| Useful evaluation coverage and demonstrated improvement | 10 |
| Documentation and integration clarity | 5 |
| Organic growth, education, and developer activation | 20 |
| **Total** | **100** |

The recorded technical minimum is **28/40** for measurement validity. The extraction note includes the bundle URL and SHA-256; the bundle was not independently re-fetched and re-hashed during this run. The visible rules page defaults to an Apps & Agents rendering, so do not substitute its 35/25/10/5/5/20 weights for the Evaluators-specific table.

**No official organizer score is available or assigned here.** The official rules' common Section 5 bar still applies: a working Evaluator contribution, real Telegraph integration, repeatable results, safe handling, accurate claims, and the required bounties-repository star. Evaluator delivery selection prioritizes distinct commercial missions, distinct H2 app workflows, independently verified missing mission-critical Intent needs, and combined technical quality. Evaluator excellence ties prefer proven measurement improvement or valuable new coverage, then validity.

The original [bounty #96](https://github.com/telegraphprotocol/bounties/issues/96) was closed on 15 November because work moved into missions #189, #198 and #202; this was not acceptance or rejection. Its earlier FALSUM `/submit` remains historical. The official [INTENTS.md](https://github.com/telegraphprotocol/bounties/blob/main/docs/INTENTS.md) maps SECURITY_REVIEW_GENERAL to the SECURITY_REVIEW judgment family. A fresh 28 November read-only contributor query confirms 20/20 eligible rows for the operator-shown Privy address and 0 for the mistaken historical bounty-comment address. A separate fresh aggregate query confirms the judgment pool is active at epoch 72 with 1,379 eligible rows and 11 eligible submitters. The live node reports a three-contributor minimum while the published contribution guide says five; 11 meets both. These reads do not identify whether FALSUM's 20 rows are in the active snapshot or used for ranking. Wallet ownership, maintainer acceptance, and live adapter registration remain unverified. See [Phase 5CF current Anjoman readback](PHASE5CF_ANJOMAN_CURRENT_READBACK_2026-11-28.md).

## New evidence since the 78/100 baseline

### ResQ Solana application compatibility

[PR #135](https://github.com/Iniwura/falsum/pull/135) merged as [commit d7c072ce155b33fcb906df55d2025f9efc167906](https://github.com/Iniwura/falsum/commit/d7c072ce155b33fcb906df55d2025f9efc167906). Its [exact-head hosted replay](https://github.com/Iniwura/falsum/actions/runs/46129715492) passed. It replays four published RustSec package/advisory pairs from a pinned ResQ Programs lockfile: FALSUM agrees with cargo-audit and semver 7.8.6 on 4/4 positive cases. There are no new negative cases in this slice. The repository is read-only to the connected integration; no ResQ maintainer adoption or independent reproduction is claimed.

### RealVuln upstream correction

FALSUM's [issue #68](https://github.com/kolega-ai/Real-Vuln-Benchmark/issues/68) is referenced by merged [upstream PR #70](https://github.com/kolega-ai/Real-Vuln-Benchmark/pull/70). The maintainer reports that v4.0.0 replayed 5,609 saved reports, recovered 90 true positives with none lost in per-report comparison, and produced identical assignments when both input lists were reversed. These are upstream-reported results, not an independent FALSUM rerun. This is external benchmark impact, not Telegraph network improvement or FALSUM adoption.

### Phase 5CA VADER corpus freeze

[Phase 5CA workflow](https://github.com/Iniwura/falsum/actions/runs/46136480080) authenticated the pinned AfterQuery/VADER source and published [the aggregate manifest and reserved roster](https://github.com/Iniwura/falsum/actions/runs/46136480080/artifacts/15260111211). It found 177 VADER rows, 173 valid graded rows, 60 malformed graded records, 159 metadata-valid matched cases, 12 source-identity mismatches, two invalid source-metadata records, four source-only IDs, and 43 reserved holdout cases across 39 repositories. The frozen readiness gate failed. No model inference, candidate training, or baseline comparison was performed. Full details and exact blockers are in [Phase 5CA corpus results](PHASE5CA_VADER_CORPUS.md).

### Phase 5CB VADER workbook cross-format audit

[PR #137](https://github.com/Iniwura/falsum/pull/137) authenticates the second immutable file, `graded.xlsx`, and compares it with the pinned CSVs. The exact workbook SHA-256 and both CSV Git blob identities were checked in [hosted run 46138606549](https://github.com/Iniwura/falsum/actions/runs/46138606549); the aggregate-only [manifest and roster artifact](https://github.com/Iniwura/falsum/actions/runs/46138606549/artifacts/15260840970) are public.

- Workbook: 174 physical data rows, 172 valid, 2 malformed (both lack a parseable CWE).
- 0 duplicate IDs, 0 incomplete six-answer records, 0 invalid score rows.
- 160 workbook/source metadata matches; 12 metadata mismatches; 5 source-only IDs.
- Public-inventory holdout: 43 cases across 39 repositories.
- XLSX/CSV common IDs: 171; all 171 common rows are byte-normalized identical. There is still 1 workbook-only and 2 CSV-only IDs.
- Candidate readiness remains **false** because of malformed workbook rows, source metadata mismatches, and cross-format unmatched IDs requiring source-owner resolution.

The workbook has fewer malformed rows than the CSV, but it is not a clean corrected source. No row was repaired or promoted to gold. No candidate inference or baseline comparison ran. The Phase 5CB result does not raise the 78/100 score. The parser/test failures found on the first PR head were fixed with a standard-library parser helper and dependency-free OOXML fixtures. All eight GitHub Actions workflows passed on exact PR head `db2d4bda4ff2a7d1ad073a9185f196236465def2`; [PR #137](https://github.com/Iniwura/falsum/pull/137) was merged as [commit `53cba9c`](https://github.com/Iniwura/falsum/commit/53cba9c22821494c4a90b8727cfe5a964a4e4146). The Vercel preview status remains rate-limited by its free-tier daily deployment cap; no paid upgrade was attempted.

### Phase 5CC AdversarialEval source-identity correction

[PR #138](https://github.com/Iniwura/falsum/pull/138) merged as [commit `2de36a27799eda951e82e76a913d449f49a833b9`](https://github.com/Iniwura/falsum/commit/2de36a27799eda951e82e76a913d449f49a833b9). The corrected protocol was frozen in [commit `19ea54b`](https://github.com/Iniwura/falsum/commit/19ea54b0966ec1bd50cc18ed61398d7cde318fae) before the implementation. [All eight GitHub Actions workflows passed](https://github.com/Iniwura/falsum/actions/runs/46139692762), and the aggregate-only [source-scope artifact](https://github.com/Iniwura/falsum/actions/runs/46139692762/artifacts/15261342075) is available. The Vercel preview status remains rate-limited by the free-tier daily deployment cap; no paid upgrade was attempted.

The audit found a real classification defect in Phase 5BW: an identifier appearing only in a candidate answer was treated as source provenance. Pair 23's declared source is CWE-601, while GHSA-RV95-896H-C2VC appears only in its rejected answer. Phase 5CC now uses only the prompt and declared provenance URL for source identity.

- 40 external pairs, 2 external authors (20 each), all AI-assisted and author-reviewed; 0 fully human-written.
- 10 source-anchored identifiers; 1 public-source-overlap pair.
- 8 public-source-disjoint candidates across 6 GHSA identifiers.
- 31 unclassified pairs.
- Pair 23 is correctly unclassified; the historical 9-candidate/30-unclassified Phase 5BW roster is superseded.
- The 8 candidates are **not blind or eligible heldout cases** because private Anjoman pool overlap remains UNKNOWN.
- External published adapter arithmetic still replays to 31/40 (77.5%); adapter inference was not rerun.

No FALSUM candidate inference, matched baseline comparison, false-acceptance/rejection, coverage, abstention, or improvement was measured. This is a source-integrity correction, not a score increase. The internal score remains **78/100**.

## Next actionable handoff

1. Keep the VADER candidate benchmark blocked until the dataset owner resolves the Phase 5CA/5CB CSV and workbook integrity differences, or a separately frozen authentic paired corpus is found. Do not repair observed records or change frozen criteria after seeing results.
2. Keep Phase 5CD's eight-pair result explicitly exploratory: FALSUM source-bound 8/8 versus context-aware SemVer 7/8, with zero observed preference-label false accepts/rejects and no abstentions versus two baseline abstentions. Seek a larger authentic paired corpus with independent source-disjoint held-out identities; resolve private Anjoman overlap before any blind-holdout claim. Do not extrapolate this eight-pair preference result to general AppSec accuracy.
3. Treat the fresh 20/20 contributor readback and 1,379-row/11-contributor active pool as separate verified facts. The public API does not expose per-row active-snapshot membership or ranking-use records. Seek one maintainer confirmation through the current [Mission 14 thread](https://github.com/telegraphprotocol/bounties/issues/202) if appropriate; do not upload, sign, or claim pool use.
4. Seek independent ResQ or other Solana-app reproduction only through an authorized genuine developer channel. Do not retry blocked write permissions or describe owner-run CI as adoption.
5. Re-score only when evidence materially changes one of the five fixed internal categories. Keep the 78/100 internal score unchanged; no official organizer score is assigned.

The Season II deadline is **1 December 2026, 23:59 UTC**. No demo below 90/100. At the threshold, record an honest 2–5 minute walkthrough only if recording capability is available; otherwise provide a runnable demo plan.


### Phase 5CD source-bound AdversarialEval replay

[Rebased PR #141](https://github.com/Iniwura/falsum/pull/141) merged as [commit 241da74cac22806a5d172a10bf8f0a519ed5b284](https://github.com/Iniwura/falsum/commit/241da74cac22806a5d172a10bf8f0a519ed5b284). It carries the frozen pre-inference protocol, source-bound replay implementation, deterministic tests, and updated evidence handoff. [Exact-head run 46150142509](https://github.com/Iniwura/falsum/actions/runs/46150142509) passed all three Python 3.11–3.13 contract jobs and the original-source replay. [Artifact 15265565678](https://github.com/Iniwura/falsum/actions/runs/46150142509/artifacts/15265565678) re-authenticated 8 pairs / 16 answers and six GitHub-reviewed advisory blobs. The original PR #139 was closed as superseded after the main branch advanced with Phase 5CE.

- Verdict-only: 6/8 author-preference pairs correct (75.0%); 1 false acceptance, 1 false rejection, 2 abstained answers.
- Context-aware exact SemVer: 7/8 (87.5%); zero false accepts/rejects, 2 abstained answers.
- FALSUM source-bound: 8/8 (100.0%); zero false accepts/rejects, zero abstentions.
- The +1 pair over the stronger baseline comes from checking the proposed minimist 1.2.5 replacement claim, not merely reading the shared NEEDS_CHANGES verdict.

This is an exploratory eight-pair result using two AI-assisted external authors' preference labels, not independent AppSec gold. The rows are disjoint only from the frozen public inventory; private Anjoman overlap remains UNKNOWN. No blind-holdout, model-inference, network-improvement, or adoption claim is made. The fixed five-category internal score remains **78/100**; no point increase is justified by this sample.


### Phase 5CD — pinned Telegraph kit diagnostic remains blocked

The [diagnostic-only data-gate run 46142396866](https://github.com/Iniwura/falsum/actions/runs/46142396866) checked pinned Telegraph V2 kit commit 5fa5d68bbcf76aaa2093c5d0578f53462bc0e36e. It did not run the official gate or submit material.

- Draft material: 12 total cases; 6 train, 4 validation, 2 holdout.
- Only 6 training pairs; the pinned kit requires at least 50 for its 2% single-negative cap.
- One rejected answer is reused in 1/6 pairs (16.7%), above the 2% limit.
- Independently reviewed: 0; identical pairs: 0; tokenizer conformance: not checked.
- Preflight clear: false; network eligible: false; model training authorized: false; official gate ran: false.
- The kit's read-only check-data command returned the expected data-quality failure. This is a diagnostic failure, not a successful official evaluation.

This is the current concrete blocker to claiming Telegraph evaluation-material impact. The eight Phase 5CD pairs do not solve it: they are AI-assisted external preference pairs, not independently reviewed training material, and private-pool overlap remains UNKNOWN. Do not pad the 50-pair requirement with constructed labels or treat the 20 eligible-row count as proof of active pool use. The fixed internal score remains 78/100.

### Phase 5CE — Truvian public memo compatibility replay

[PR #140](https://github.com/Iniwura/falsum/pull/140) merged as [commit 9c809d7ff70833e0fa6aacb6514bec4b56fd5b33](https://github.com/Iniwura/falsum/commit/9c809d7ff70833e0fa6aacb6514bec4b56fd5b33). The adapter replays seven precommitted public Truvian memos against the documented read-only memo and signature-verification API. The exact-head [Phase 5CE run 46149847413](https://github.com/Iniwura/falsum/actions/runs/46149847413) passed; all eight repository GitHub Actions workflows passed on head `995a8e25443e4746748d76b50717e4a24f04469b`. The [aggregate artifact 15265415626](https://github.com/Iniwura/falsum/actions/runs/46149847413/artifacts/15265415626) has SHA-256 `4cee77eb29c8fe74286d96f6be2196d22942cce243ae4a875aa311cdd65406d8`.

- 7/7 frozen public memos fetched; 7/7 memo signatures verified; 0 fetch/integrity failures; 16 unit tests passed.
- Exact FALSUM / Truvian security-finding agreement: 4/7.
- Unsafe clean/scan divergences: 0.
- Restrictive REVIEW divergences: 3.
- FALSUM dispositions: 7 REVIEW; Truvian security-finding dispositions: 3 CLEAN_CANDIDATE and 4 REVIEW.
- Two restrictive divergences are the previously maintainer-confirmed missing-code calibration memos. The third is the published WETH HOLD control: Truvian's security findings include a holder-concentration info finding and a `security.secure` pass, while FALSUM retains REVIEW because the recorded vulnerability count is not exactly zero. This third difference is unresolved, not a false-rejection claim.
- Source review found and fixed an unsafe fallback that treated numeric scan facts as target identity. The adapter now requires an exact token address or non-generic chain-read symbol/name in the response summary/issues; complete unbound scan facts remain REVIEW. A regression test covers that case.

This is owner-run compatibility evidence, not an accuracy benchmark, independent reproduction, adoption, or Telegraph network improvement. A valid memo signature authenticates the memo envelope, not the truth of its security claims. Vercel's separate deployment check remains rate-limited by the free-tier daily cap; this PR changed no UI and no paid upgrade was attempted. No score increase is justified.

### Updated next actionable handoff — 28 November 2026

1. Keep the VADER candidate benchmark blocked until its source owner resolves the Phase 5CA/5CB CSV/workbook integrity differences, or a separately frozen authentic paired corpus is found. Do not repair observed records or change frozen criteria after seeing results.
2. Keep the eight-pair Phase 5CD result exploratory. Private Anjoman overlap remains UNKNOWN; chosen/rejected are AI-assisted external author preferences, not independent AppSec gold. Find a larger authentic paired corpus and obtain a source-owner confirmation of private-pool non-overlap before any blind-holdout claim.
3. Keep the pinned Telegraph material gate blocked: the current 12-case draft has only 6 training pairs against the kit's 50-pair minimum, one reused rejected answer above its 2% cap, and zero independent reviews. Do not pad it with constructed labels or treat 20 eligible rows as proof of active five-contributor pool use.
4. Use the existing [Truvian maintainer discussion #97](https://github.com/Iniwura/falsum/issues/97) for one focused clarification on the unresolved WETH HOLD control (memo `63zSY25V`): whether the nonzero recorded count should keep the security response at REVIEW when the separate security finding says secure. Do not describe this as a false rejection until the maintainer clarifies it.
5. Continue seeking an independent Solana/Anchor reproduction only through the existing [developer reproduction issue #113](https://github.com/Iniwura/falsum/issues/113) or another genuine developer channel. Owner-run ResQ CI is not adoption.
6. Keep the fixed internal score at **78/100** until genuinely independent held-out evidence, qualified review, or active Telegraph material use justifies a category change. No official organizer score is assigned here. No demo below 90.

The Season II deadline remains **1 December 2026, 23:59 UTC**. If the score remains below 90 at that deadline, stop hackathon-specific work and report the shortfall; do not continue without new permission.


### Phase 5CF — fresh Anjoman contributor and active-pool readback (28 November 2026)

Two existing read-only GitHub Actions jobs were rerun against the live public node; neither signed, uploaded, registered, paid, or wrote to Telegraph.

- [Contributor readback run 44311491808](https://github.com/Iniwura/falsum/actions/runs/44311491808), observed 2026-11-28 14:01:41 UTC: the operator-shown Privy address has 20 total / 20 eligible rows; the distinct historical bounty-comment address has 0 / 0. Artifact `phase4n-anjo-two-public-wallets-aggregate`, SHA-256 `4e91b695ad7fd9905451a4f1441af87214fb5e13dd4c35fe62f6e6c83a50d1f9`. The report stores only counts and SHA-256 address fingerprints. Address ownership remains operator-reported, not cryptographically verified.
- [Aggregate pool run 46119192105](https://github.com/Iniwura/falsum/actions/runs/46119192105), observed 2026-11-28 14:02:27 UTC: 1,379 eligible rows, 44 rejected rows, 11 total / eligible submitters, live node minimum 3, current epoch 72, and latest snapshot equals active snapshot (1,379 rows / 11 submitters, activation epoch 11). Artifact `phase5bv-anjoman-pool-status`, SHA-256 `a7b6f2a1b929d654d7034e0f60773cc28467256932033effbf52945ae388ee90`.
- The public contribution guide says judgment questions require at least five contributors, while the live node response reports `min_submitters: 3`. This discrepancy is preserved; the observed 11 eligible contributors exceed both thresholds.
- The contributor endpoint returns row states, not active-snapshot membership or per-row ranking-use records. The aggregate endpoint returns snapshot totals, not row identities. Therefore FALSUM's 20 rows are confirmed currently eligible, but their inclusion in the active snapshot and actual ranking use are **not verified**. Maintainer acceptance, cryptographic wallet ownership, and canonical adapter registration are also unverified.
- Bounty #96's closure was a migration to mission issues, not a decision on FALSUM's earlier submission. Mission #202 (Web3 Native & DeFi) is the closest current coordination thread for the ResQ Solana compatibility work; [FALSUM issue #113](https://github.com/Iniwura/falsum/issues/113) remains the independent-reproduction request.

This new live readback does not change the fixed internal score: **78/100**. It improves currency of the evidence, not proof of expert labels, per-row ranking use, or outside adoption.


### Phase 5CH — typed live SECURITY_REVIEW wire contract (28 November 2026)

The exact-head [Phase 5CH run 46157461899](https://github.com/Iniwura/falsum/actions/runs/46157461899)
passed the contract tests and bounded public GET reads. Artifact
[15268750270](https://github.com/Iniwura/falsum/actions/runs/46157461899/artifacts/15268750270)
records live schema hash
`5aa601520e854dafbf822e1fda4d227a699b55423a2c189e1a5d6ef64b1aadf0`:

- Request: required `target` string; on-chain maximum 256 UTF-8 bytes.
- Response: `verdict` enum `Secure | Needs changes | Insecure`,
  `vulnerability_count` number, `issues` list, `summary` string.
- On-chain response contains only `verdict` and `vulnerability_count`;
  `issues` and `summary` are not proven on-chain.
- Intent class and resolved scorer are both `judgment`, but the live
  resolver still serves `GENERIC` with inherited fallback. The
  SECURITY_REVIEW family has no champion and its five historical entries
  remain superseded/rejected/deregistered.

This closes a protocol-description gap only. It does not train, register or
activate FALSUM, and it does not demonstrate hidden evaluation or ranking use.
The internal score remains **78/100**.

### External Solana reproduction channel — ResQ issue #102

A single, source-pinned compatibility report was opened in the actual ResQ
Programs repository:
[resq-software/programs#102](https://github.com/resq-software/programs/issues/102).
It includes the exact ResQ commit and Cargo.lock blob, RustSec database
commit, `cargo-audit 0.22.2`, four package/advisory pairs, and the FALSUM
hosted replay link. The report explicitly limits the result to package-version
compatibility and does not claim reachability, exploitability, independent
reproduction or adoption. This is a legitimate request for maintainer
correction/reproduction, not a claim that ResQ has adopted FALSUM.

### Updated next actionable handoff — 28 November 2026

1. Phase 5CH's typed contract read is complete. Phase 5CJ corrected
   the Phase 5CI accounting against the same seven frozen Truvian memos:
   4/7 purchases answered, 3/7 were not answered; among answered purchases,
   2/4 responses were valid and 2/4 invalid. Keep availability separate from
   schema conformance. The SMART_CONTRACT_AUDIT_GENERAL semantic stand-in
   remains distinct from canonical SECURITY_REVIEW_GENERAL registration.
2. Keep the independent benchmark gate blocked until a licensed,
   source-disjoint corpus supplies authentic response/reference records and
   usable adjudication. The current 8-pair Phase 5CD result remains exploratory.
3. Seek one independent ResQ reproduction through issue #102 and existing
   FALSUM issue #113; do not repeat outreach while there is no response.
4. Keep the fixed internal score at **78/100**. Phase 5CH and the ResQ
   compatibility report do not justify measured-improvement or adoption
   points. No demo below 90.


### Phase 5CI — live Telegraph response contract against Truvian same-Intent memos

[PR #147](https://github.com/Iniwura/falsum/pull/147) adds a dependency-free
request/response validator pinned to live schema hash
`5aa601520e854dafbf822e1fda4d227a699b55423a2c189e1a5d6ef64b1aadf0` and
integrates it into the seven frozen public Truvian memo replay. The exact-head
[run 46165391322](https://github.com/Iniwura/falsum/actions/runs/46165391322) passed 14 contract tests and 16 replay tests, fetched
7/7 memos and verified 7/7 signatures with zero failures. The aggregate-only
[artifact 15271163311](https://github.com/Iniwura/falsum/actions/runs/46165391322/artifacts/15271163311) is available.

The original Phase 5CI aggregate reported 2/7 valid and 5/7 invalid.
That count conflated three failed purchases (`ok: false`, `fields: null`)
with malformed successful responses. Phase 5CJ corrects that accounting
without changing the seven memo IDs, live schema hash, or security
dispositions:

- Purchases answered: 4/7; not answered: 3/7.
- Among answered purchases, off-chain responses valid and complete: 2/4.
- Among answered purchases, off-chain responses invalid: 2/4.
- On-chain projections valid among answered objects: 4/4; complete: 3/4.
- On-chain projection not applicable because no answer was returned: 3/7.
- The two invalid answered records contain a non-array `issues` field; one
  also has a non-number `vulnerability_count`.

The three `ok: false` purchases are availability outcomes, not malformed
successful responses. The 63zSY25V projection retains a valid verdict but
omits the invalid count, so it is valid-present-fields but incomplete. The
same-intent comparison remains 4/7 exact FALSUM/Truvian agreements, zero
unsafe clean divergences and three restrictive REVIEW divergences.

This remains an owner-run compatibility check, not a blind holdout, accuracy
result, live evaluator acceptance, registration, ranking use, independent
reproduction, or adoption. The earlier 5/7-invalid aggregate is superseded.
The fixed internal score remains **78/100**; this correction improves
measurement honesty but does not justify a score increase.

### Phase 5CJ — distinguish unanswered purchases from invalid responses

[PR #148](https://github.com/Iniwura/falsum/pull/148) corrected the
Phase 5CI replay accounting. On exact head
`2472fd53ec1976598bc20ad8dc10b675da0d51cd`, all eight PR workflows passed.
The dedicated [read-only replay run 46169460773](https://github.com/Iniwura/falsum/actions/runs/46169460773)
passed 14 live-contract tests and 19 Truvian replay tests, fetched and
signature-verified all 7 frozen memos, and reported zero fetch or signature
failures. Its aggregate-only
[artifact 15272796884](https://github.com/Iniwura/falsum/actions/runs/46169460773/artifacts/15272796884)
has ZIP SHA-256
`b7356864164cd4e94d863160e54e9506adb89dd3bdf57426b0fe6f21f3483b47`.

The corrected result is 4 answered purchases and 3 not answered; among the
four answered purchases, 2 are valid/complete and 2 have invalid present
field types. Four on-chain projections are applicable and valid, three are
complete, and three purchases have no projection because no answer was
returned. The live seven-memo roster contains no failed purchase with retained
fields. A constructed regression also verifies that an `ok: false` purchase
with apparently clean partial fields is not assessed as a security answer:
FALSUM returns REVIEW / NO_VALID_ANSWER. This is a fail-closed safety
invariant, not a measured live case. The corrected live comparison remains
unchanged. No accuracy, adoption, or score claim changed.

Next: prioritize authentic independently authored paired response/reference
material, independent ResQ reproduction, and actual Telegraph snapshot
membership or maintainer confirmation. Do not re-run the same seven memos
for points or claim their owner-run compatibility result as independent.



### Phase 5CK — full pinned ResQ/RustSec lockfile matrix (28 November 2026)

[PR #149](https://github.com/Iniwura/falsum/pull/149) freezes the complete
799-record crates.io package inventory from ResQ Programs commit
`76ac2d3765b7d5defa403c1b141e898782b4c923`, all 210 matching RustSec
advisory blobs at commit `c5279d0b0c9e8b70df666eb6d1edbabcfd1176bd`,
and 234 package-version/advisory pairs before candidate implementation.
The six previously used pairs are explicitly calibration; 228 are
previously unused within this project. The exact-head
[run 46177318569](https://github.com/Iniwura/falsum/actions/runs/46177318569)
passed its full source verification, four test suites, replay and artifact
upload. Aggregate artifact:
[15275758086](https://github.com/Iniwura/falsum/actions/runs/46177318569/artifacts/15275758086),
ZIP SHA-256
`42e8e69ca79a40dab757ceda7d2ed6d0a7562c3ee200828e337b85063d9f99fc`.

Of 234 pairs, 3 withdrawn and 63 informational advisories were excluded from
primary active-vulnerability metrics, leaving 168. Across all 168, cargo-audit
0.22.2 reported 4 positive and 164 negative pairs. FALSUM covered 160,
abstained on 8, and had 0 false acceptances / 164 and 0 false rejections / 4.
semver@7.8.6 was determinate on 163, with 5 reference abstentions; FALSUM
covered 160 of those and matched all 160 covered cases.

Critical negative result: the 162 previously unused primary pairs were all
negative according to both tool references. FALSUM covered 154 and abstained
on 8; it matched all 154 covered cases. False acceptance was 0/162 against
cargo-audit and 0/157 among semver-reference-known cases. False rejection is
**not estimable** on this new cohort because it contains zero positives.
All four positive cases in the full primary matrix were prior Phase5BY
calibration cases. The always-APPLICABLE citation-only control made 162 false
acceptances on the new cohort; this is a trivial control, not a credible
baseline or improvement credit.

This is a useful source-pinned Solana package/advisory replay and a reproducible
negative-case compatibility result. It is not a human AppSec benchmark,
independent source-family holdout, source reachability or exploitability
assessment, ResQ adoption, or Telegraph network improvement. The new cohort
does not demonstrate sensitivity or measured improvement. No internal score
change is justified.

The fixed internal score remains **78/100** (19/20 technical, 17/20
coverage/originality, 13/20 measured improvement, 18/20 evidence/reproducibility,
11/20 ecosystem impact/adoption). Official Evaluators scoring remains
separate; no organizer score is available. The Vercel check is a deployment
preview only and has reported free-tier daily deployment throttling; GitHub
Actions workflow success is recorded separately.

**Next handoff:** do not expand the same ResQ/RustSec negative-only matrix
for points. Seek a second independently authored Solana application's
pinned lockfile that contains genuine positive and negative advisory pairs,
or stop this line if no authentic second corpus can be found. Keep source
families disjoint, freeze before candidate execution, and compare the same
inputs with cargo-audit, semver@7.8.6 and FALSUM. Continue to seek one
independent reproduction through ResQ issue #102 / FALSUM issue #113 without
repeated outreach. Keep the VADER and authentic paired-response gates blocked
until source integrity and adjudication are resolved. No demo below 90.


### Phase 5CL — Jito-Solana lockfile and audit-policy replay (28 November 2026)

The frozen second Solana ecosystem source is the Jito-Solana validator-client codebase at
[commit 7a60412bdd4175b7d2782d3314c95ccd30190566](https://github.com/jito-foundation/jito-solana/tree/7a60412bdd4175b7d2782d3314c95ccd30190566).
The pre-candidate pair roster was frozen at
[commit 575b18c071d43c63943b98b09a048086966ceb14](https://github.com/Iniwura/falsum/commit/575b18c071d43c63943b98b09a048086966ceb14);
policy context was pinned before candidate inference at
[commit 301c64cac730a352f7b3d4942200954642ee75ef](https://github.com/Iniwura/falsum/commit/301c64cac730a352f7b3d4942200954642ee75ef).

Four exact Cargo.lock blobs contain 2,877 registry records. The frozen RustSec slice has
27 lockfile pair occurrences, 10 unique package/version/advisory identities, two prior
calibration identities and eight previously unused identities. The seven project-ignored
advisories are preserved separately from package applicability. The RSA ignore has no
matching package in these lockfiles; the crypto-bigint and curve25519 notes contain stale
version references; the Clippy configuration disallows two function-scoped URL calls.

**Final exact-head result:** [workflow run 46180400995](https://github.com/Iniwura/falsum/actions/runs/46180400995)
on `076be950b5b003216c352054355c822692ee592b`. All 19 GitHub Actions check runs passed.
The Vercel deployment status remains rate-limited and is not a code-test failure.
[Aggregate artifact](https://github.com/Iniwura/falsum/actions/runs/46180400995/artifacts/15277261703),
SHA-256 `e6ae29b5816f2a8326cfb1effdcd959d7eef7493ec1bf5211bf8b12a46ca3a46`.

| Previously unused pair metric | Result |
|---|---:|
| Pairs | 8 |
| cargo-audit positives | 2 |
| cargo-audit negatives | 6 |
| FALSUM coverage | 8/8 |
| Abstentions | 0 |
| False acceptances | 0/6 |
| False rejections | 0/2 |
| Agreement with cargo-audit | 8/8 |
| Agreement with semver@7.8.6 | 8/8 |

FALSUM ties both references. No measured improvement is demonstrated. Jito's project policy
suppresses eight lockfile finding occurrences across four unique pairs, reported separately
from version applicability. The exact-head run also passed 10 unit tests, including the
512 KiB bounded-source regression tests. The first run failed on the shared 200 KB source cap;
the Jito-specific bounded reader fixed that without weakening exact Git blob verification.

This is a real source-pinned Solana validator-client integration and application-source
holdout relative to ResQ. It uses the same RustSec advisory source family, so it is not a
fully source-family-independent security benchmark. cargo-audit and SemVer are tool
references, not human AppSec gold. Jito policy comments are maintainer context, not
independent adjudication. No Jito adoption, external reproduction, Telegraph network
improvement or ranking impact is claimed.

The fixed internal score remains **78/100**: 19/20 technical, 17/20 evaluation
coverage/originality, 13/20 measured improvement, 18/20 evidence/reproducibility,
11/20 ecosystem impact/adoption. This result does not justify a score increase.
Official Evaluators scoring remains separate; no organizer score is available.

### Phase 5CM — ReviewBench security subset ingestion (28 November 2026)

[PR #151](https://github.com/Iniwura/falsum/pull/151) merged at
[commit 2f942e3e0202c77ca5d500edeaf383bf700f79a8](https://github.com/Iniwura/falsum/commit/2f942e3e0202c77ca5d500edeaf383bf700f79a8).

The source is [ReviewBench](https://github.com/review-bench/ReviewBench), pinned at
[commit 86b8fd643e7bbcf41d1cdddd54cc450a420075d1](https://github.com/review-bench/ReviewBench/commit/86b8fd643e7bbcf41d1cdddd54cc450a420075d1).
The repository is MIT-licensed. A preregistered selection of eight PRs across eight
repositories was taken from its published 25-task test subset. Exact golden-record
paths and Git blobs are frozen in
[data/phase5cm-reviewbench-security-ingestion-protocol.json](../data/phase5cm-reviewbench-security-ingestion-protocol.json).

**Exact-head ingestion:** [workflow run 46182012810](https://github.com/Iniwura/falsum/actions/runs/46182012810)
on code/protocol head `e1f4a8e03155463092ed4180c0441d3658f9ac1f`. Four ingestion
unit tests passed; the pinned-source replay validated eight PR identities and eight
repositories. The runner also verified ReviewBench's 25-key test export and confirmed
that its 342 exported findings are TP-only gold projections without `tp_fp` or
`producer` fields. All 19 GitHub Actions check runs on this exact code/protocol head
passed. The separate Vercel deployment status remains rate-limited and is not a
code-test failure.
[Result artifact](https://github.com/Iniwura/falsum/actions/runs/46182012810/artifacts/15277943940),
ZIP SHA-256 `0456937eae678575c4fe8c67e5477550ce81369de592fabfd2a4b6791098fb47`.

| Ingested security subset | Result |
|---|---:|
| PRs / repositories | 8 / 8 |
| Security-category findings | 52 |
| TP labels | 27 |
| FP labels | 25 |
| Gold-only test export | 25 PR keys / 342 TP findings |
| Historical files name-checked | 34, zero exact matches |

This is a validated source-ingestion artifact, **not a FALSUM accuracy benchmark**.
ReviewBench's initial labels are produced by a Claude Sonnet 5 classifier and then
reviewed/corrected by humans. Its golden records are deduplicated across producers;
the published per-producer TP counts are not standalone accuracy. The official
semantic matching/unmatched-classification pipeline requires model calls; none were
made. The pinned [ReviewBench sync script](https://github.com/review-bench/ReviewBench/blob/86b8fd643e7bbcf41d1cdddd54cc450a420075d1/scripts/sync-test-set.ts)
(blob `d3c790fcd20994a404d22662c3ecae311d7f33f1`) filters the golden records to
`tp_fp === "tp"` and drops `tp_fp` and `producer`. Its
[`corpus/test/findings.json`](https://github.com/review-bench/ReviewBench/blob/86b8fd643e7bbcf41d1cdddd54cc450a420075d1/corpus/test/findings.json)
(blob `a533d5e6988058e9edbf26bdfab109e57d86a564`) is a TP-only gold projection,
not a raw candidate trace. The Phase5CM runner now verifies this generator/export
and the 25 PR keys. No complete independent raw candidate trace per producer is
published for this subset. No source code from the original PR repositories was
copied into FALSUM.

An existing [ReviewBench issue #118](https://github.com/review-bench/ReviewBench/issues/118)
reports grader/verifier concerns in a Harbor Hub public-task copy. A maintainer
acknowledged it on 20 November and said a fix was planned. The report targets a copied
task revision; its applicability to the pinned repository commit is not established.
The pinned evaluator includes candidate/golden deduplication and producer exclusion,
but no independent reproduction was performed. The connected GitHub account is
read-only on ReviewBench (`pull=true`, `push=false`), so no comment or outreach was
made.

The earlier GitHub code-search attempt returned incomplete_results=true for all eight queries; its zero hits are not evidence. The newer Phase5CN scan supersedes the 34-file exact-name check and searches the pre-roster main-history Git objects and commit messages plus searchable issue/PR titles and bodies. Exact counts and limitations are recorded below.

The fixed internal score remains **78/100**: 19/20 technical, 17/20 evaluation
coverage/originality, 13/20 measured improvement, 18/20 evidence/reproducibility,
11/20 ecosystem impact/adoption. This ingestion does not justify a score increase.
Official Evaluators scoring remains separate; no organizer score is available.

**Next handoff:** Phase5CN has completed the frozen pre-roster main-history and issue/PR-title/body audit with zero exact identity hits in scope. Treat this only as partial source-disjointness evidence. The primary benchmark blocker is still the absence of complete producer-specific candidate traces and a no-cost independent adjudication route. Obtain those under ReviewBench's terms or find a separately licensed corpus that publishes authentic paired inputs, candidate outputs and references. Do not reconstruct traces from deduplicated gold or manufacture answer pairs. Continue independent ResQ/Truvian reproduction only through existing genuine discussions, without repeated outreach. Telegraph's official guide says there is no public endpoint for per-row ranking-use records; keep FALSUM active-snapshot membership and ranking use UNKNOWN. Keep the fixed internal score at 78/100. No demo below 90.



### Phase 5CN — pre-roster ReviewBench source-disjointness audit (28 November 2026)

[PR #156](https://github.com/Iniwura/falsum/pull/156) merged as [commit e831d1612b67770cc97f4f1b5d0145aaa0216050](https://github.com/Iniwura/falsum/commit/e831d1612b67770cc97f4f1b5d0145aaa0216050). The previous code-search surface was discarded because all eight source queries returned incomplete_results=true. The replacement protocol is pinned by Git blob SHA-1 5e05d71764f96e9b69684352c7f87ff3db2ff6a8 and freezes the exact PR #151 base commit as the pre-roster cutoff.

The exact main-branch [run 46189877369](https://github.com/Iniwura/falsum/actions/runs/46189877369) completed successfully. Its aggregate-only [artifact 15281083617](https://github.com/Iniwura/falsum/actions/runs/46189877369/artifacts/15281083617) has JSON SHA-256 97a2181fc3834cabac5f37b92e5095e5ecd256a93c094a9fc4ea5bc34c308f5b.

- 527 historical commits and 3,876 reachable Git objects.
- 1,445 blobs; 1,444 eligible UTF-8 text blobs scanned; one oversized blob skipped; zero binary or non-UTF-8 blobs skipped.
- Zero exact source repository, PR, base-SHA or head-SHA matches in scanned historical blobs and commit messages.
- Eight complete searchable issue/PR title-body queries; zero hits and zero truncated results.
- Overall status: NO_EXACT_MATCHES_IN_SCANNED_PRE_FREEZE_HISTORY_OR_SEARCHABLE_ISSUES.
- complete_source_identity_proof remains false.

This materially improves the source-history audit, but it does not establish semantic independence or accuracy. Non-ancestor branches, unmerged PR refs, review/issue comments, review diffs, archived artifacts, private Anjoman material, aliases and semantic overlap remain outside scope. The one oversized blob was not scanned. The ReviewBench subset still lacks complete producer-specific candidate traces. No candidate inference, baseline comparison, independent AppSec gold labels, external reproduction, adoption, Telegraph ranking-use claim or score increase is made.

The fixed internal score is now **79/100**: 19/20 technical, 17/20 evaluation coverage/originality, 13/20 measured improvement, 19/20 evidence/reproducibility and 11/20 ecosystem impact/adoption. The single evidence point is justified by the exact seven-of-seven prompt reconstruction; no performance or adoption points were added. Official Evaluators scoring remains separate; no organizer score is assigned.


### Phase 5CO — IronBee security-response corpus ingestion (28 November 2026)

[PR #158](https://github.com/Iniwura/falsum/pull/158) adds a frozen, read-only ingestion protocol for [ironbee-ai/code-review-benchmarks](https://github.com/ironbee-ai/code-review-benchmarks), pinned to MIT-licensed commit `d7300e86b568dad527f501f50510ab5bdbff3bb5`. The exact-head [run 46193294694](https://github.com/Iniwura/falsum/actions/runs/46193294694) passed all 17 GitHub Actions workflows associated with the PR head, including Python 3.11–3.13 foundation tests and the dedicated ingestion/source-audit job. The aggregate-only [artifact 15282264877](https://github.com/Iniwura/falsum/actions/runs/46193294694/artifacts/15282264877) has ZIP SHA-256 `1a3c862685ecb53d7b847af3f80175c66f69f4f2e273d965b53243cec08d728b`.

The frozen cohort includes seven source PRs across five repositories and eleven human-checked security-category gold comments. Seven raw Claude Sonnet 5.5 / low / repeat-1 candidate traces contain 46 findings, six explicitly labelled security. The benchmark's three-model judge panel matches 9/11 security gold comments, leaves two unmatched, and identifies one security-category false-positive candidate. A literal `category == security` projection matches 6/11 golds (5 true-positive candidate findings, one false-positive candidate, five unmatched golds); three additional gold matches are found on findings not labelled security. These are descriptive baseline figures from the external benchmark, not FALSUM accuracy or independent human AppSec adjudication.

The model configuration was selected on the full 50-PR benchmark that includes these cases, and only repeat 1 is frozen; this is not a blind model-selection holdout. The source audit scanned 535 historical commits / 3,966 Git objects (1,477 eligible UTF-8 text blobs; one oversized blob skipped) and seven complete issue/PR title-body queries. It found zero exact identity hits in that bounded scope. `complete_source_identity_proof=false` remains correct: non-ancestor branches, unmerged refs, review comments/diffs, archived artifacts, private Anjoman material, aliases and semantic overlap are not covered.

This resolves the earlier absence of complete producer-specific candidate traces for this small corpus, but does not yet supply a FALSUM-vs-baseline comparison. The next gate is exact prompt reconstruction from the pinned source PRs and prompt-builder inputs, followed by a separately frozen test of whether FALSUM's source-bound file/line/context policy can be applied fairly to these same responses. If prompt reconstruction or source binding fails, preserve that negative result rather than force a score.

The fixed internal score remains **78/100**: 19/20 technical, 17/20 evaluation coverage/originality, 13/20 measured improvement, 18/20 evidence/reproducibility and 11/20 ecosystem impact/adoption. No score increase is justified by ingestion or external judge-panel results. Official Evaluators scoring remains separate; no organizer score is assigned.


### Phase 5CP — exact IronBee prompt reconstruction (28 November 2026)

[PR #159](https://github.com/Iniwura/falsum/pull/159) reconstructed the exact published candidate prompt for all seven frozen Phase5CO source PRs. Final exact-head [run 46195626407](https://github.com/Iniwura/falsum/actions/runs/46195626407) passed; its aggregate-only [artifact 15283915520](https://github.com/Iniwura/falsum/actions/runs/46195626407/artifacts/15283915520) has ZIP SHA-256 `3ca452c40fd7c375e26e1ad0d5e0c98ca4b76d72831c62b9f68d076b78002475`.

All seven prompt SHA-256 prefixes, character counts, patch-only lists, cut-patch lists and changed-file counts match the published run metadata. The audit reconstructed 144 changed source files and verified all seven immutable base/head pairs. It pins the upstream prompt builder, templates, run settings, PR metadata and dataset content-filter implementation.

The first reconstruction attempt was 6/7 because the upstream dataset ingestion deliberately omits `.lock` files from full content. That mismatch was diagnosed against the pinned `crbench/dataset.py` and corrected without using the expected patch-only list to decide what to omit. The final 7/7 run is the acceptance evidence.

This is an exact input-provenance/reproducibility result, not a FALSUM accuracy result. The candidate model configuration was selected on the full 50-PR benchmark that includes these cases, only repeat 1 is frozen, the judge panel is LLM-based, and private Anjoman overlap remains unknown. No FALSUM model inference, paid call, Telegraph eligibility claim or independent developer adoption is recorded.

The evidence/reproducibility criterion increases by one point, from 18/20 to 19/20, because the previously pinned candidate traces now have independently reconstructed exact prompts. The other four rubric categories remain unchanged. The internal score is **79/100**, still below the strict 90/100 pre-demo gate. Official organizer scoring remains separate and unassigned.


### Phase 5CQ — IronBee local-context transfer result (28 November 2026)

[PR #160](https://github.com/Iniwura/falsum/pull/160) adds a frozen, executable comparison over the seven Phase5CO/5CP IronBee cases. The exact PR-head [Phase5CQ run 46197924230](https://github.com/Iniwura/falsum/actions/runs/46197924230) completed successfully. Its aggregate-only [artifact 15283979787](https://github.com/Iniwura/falsum/actions/runs/46197924230/artifacts/15283979787) has ZIP SHA-256 `7169d6f24a6e9310f6ddc294eb5ecde9db49b59b2cd2dc606baf7bb37b39b7db`.

The result is negative for the quarantined FALSUM adapter:

| Method | Pair equivalents | Micro concordance | Macro PR concordance | Candidate coverage |
|---|---:|---:|---:|---:|
| Verdict-only category | 38/46 | 0.826087 | 0.683333 | 46/46 |
| Context-aware BM25 | 17/46 | 0.369565 | 0.275714 | 46/46 |
| FALSUM context | 17/46 | 0.369565 | 0.348333 | 45/46 |
| FALSUM answer-only ablation | 17/46 | 0.369565 | 0.393571 | 46/46 |

Five PRs contribute the 46 positive/negative pairs; two PRs have no panel-positive candidate and contribute no ranking pairs. FALSUM context abstained on one negative candidate because its rendered input was 761 tokens, exceeding the frozen 512-token cap. Only 1/6 frozen counterfactual context families was correct.

FALSUM tied BM25 on micro concordance and was substantially below the literal category-only baseline. Its context score did not beat the answer-only ablation. No false-acceptance or false-rejection rate is reported because no independent threshold was calibrated. These are panel-relative ranking metrics, not accuracy against independent human AppSec gold.

The adapter is pinned to training run 41124535661 / artifact 15283594558, but its training provenance is unverified. It was trained on 52 synthetic pairs with zero human reviews and remains quarantined and network-ineligible. The candidate model configuration was selected on the full 50-PR benchmark including these cases; this is not a blind model-selection holdout. Private Anjoman overlap remains UNKNOWN. The source-disjointness audit is bounded, not complete.

All eight GitHub Actions check runs on exact head `dd353a6c48ba65ddbb49fbaf0317ef463bf16ee9` passed, including the dedicated Phase5CQ inference workflow. The separate Vercel status failed because the free-tier deployment limit had been reached; it is not a test failure. No independent review or external reproduction is recorded. PR #160 remains draft pending independent technical review.

**Score impact: none.** The fixed internal score remains **78/100** (19 technical, 17 coverage/originality, 12 measured improvement, 19 evidence/reproducibility, 11 ecosystem impact/adoption). The Phase5CQ result is a negative measurement and does not justify an increase or a decrease to the established evidence/reproducibility point already awarded for Phase5CP's exact prompt reconstruction. Official Evaluators scoring remains separate; no organizer score is assigned.

**Next handoff:** do not tune the adapter, threshold or baseline on these seven PRs, and do not promote the adapter. Obtain genuinely human-reviewed finding-level labels or a separately frozen, appropriately licensed source-disjoint corpus with authentic candidate traces. Any future model comparison must retain the verdict-only baseline, include a stronger context-aware evidence checker, and report all failures and abstentions. Seek independent ResQ/Jito reproduction only through an existing genuine developer channel; external repositories remain read-only to the connected account. Telegraph active-snapshot membership and ranking use remain UNKNOWN.


### Phase 5CS — PR Guard fail-closed compatibility (28 November 2026)

[PR #163](https://github.com/Iniwura/falsum/pull/163) merged as [`b95ae94`](https://github.com/Iniwura/falsum/commit/b95ae94ae2beade67469b26cbbd8c09a9c3bd774). It contains a pinned, owner-run compatibility reproducer and a proposed upstream patch for the real Solana PR-review application [PR Guard](https://github.com/anvithagowda098/pr-guard).

The exact PR-head [Phase 5CS run 46200447992](https://github.com/Iniwura/falsum/actions/runs/46200447992) passed. The aggregate before/after [artifact 15285612022](https://github.com/Iniwura/falsum/actions/runs/46200447992/artifacts/15285612022) has SHA-256 `dbe66a4c9ad3b72487517989b4fe45ac5306454839a24fb499451d48ec12e0bc`. The post-merge [Phase 5CS run 46200574231](https://github.com/Iniwura/falsum/actions/runs/46200574231) also passed.

The reproducer pins PR Guard commit `f9c9c3d109fb75c1e2e7fcd61a709867883666a0`, five source blobs and three historical published response fixtures. It runs PR Guard's actual `normalize.js` and `policy.js` before and after applying the patch in a temporary checkout:

| Case | Before patch | After patch |
|---|---|---|
| Verity `uncertain`, zero findings, static-only and dependency scan not performed | `none -> SAFE` | `unknown -> CAUTION` |
| Verity SQLi fixture | 2 exact line/evidence matches; HIGH; CAUTION until local confirmation | unchanged |
| CodeWire Solidity fixture | 2 CRITICAL findings, source attribution unvalidated; CAUTION while unconfirmed | unchanged |

The first result is a fail-open interpretation: the provider explicitly says no findings do not prove the system secure, yet PR Guard's normalizer maps the indeterminate answer to `none`, which its policy maps to SAFE. The proposed patch changes only `uncertain + empty findings` to `unknown` and updates the upstream regression test.

PR Guard's complete test suite passed **161/161** after the proposed patch. Its `npm ci` reported 7 dependency advisories (2 moderate, 5 high) at the pinned upstream commit. No automatic dependency fix was attempted.

A separate metadata discrepancy is recorded without overclaiming: the two Verity fixture files are stored under `SECURITY_REVIEW_GENERAL`, but their captured request/result intent is `SECURITY_REVIEW`; receipt intents are `FACT_CHECK` and `FACT_CHECK_GENERAL`. This is not asserted to prove misbilling or a canonical-intent response.

**External limit:** the connected GitHub account has read-only access to `anvithagowda098/pr-guard`, and that repository has no existing open issue suitable for the patch. No upstream PR or issue was submitted. The patch is available in [FALSUM's proposed patch file](https://github.com/Iniwura/falsum/blob/main/patches/pr-guard-verity-uncertain-fail-closed.patch). This is an owner-run compatibility result, not independent reproduction, adoption or third-party use.

**Score impact: none.** The repository's latest fixed internal score remains **79/100** (19 technical, 17 coverage/originality, 13 measured improvement, 19 evidence/reproducibility, 11 ecosystem impact/adoption). The user-provided earlier handoff said 78; the current main scorecard had already moved to 79 on Phase5CP. Phase5CS adds no points because upstream acceptance and independent reproduction are absent. Official Evaluators scoring remains separate and unassigned.

**Next handoff:** do not claim PR Guard adoption or score improvement. The upstream patch is ready, but submission requires write access or a maintainer-owned review channel; neither is available through the connected account. Continue seeking independent ResQ/Jito reproduction only through existing genuine discussions, without repeated outreach. Telegraph per-row active-snapshot membership and ranking use remain UNKNOWN. The Phase5CQ IronBee adapter remains quarantined after its negative result; do not tune on those seven cases.


### Phase 5CT — Härtel corpus: completed task-fit gate (29 November 2026)

[PR #165](https://github.com/Iniwura/falsum/pull/165) merged as [commit b9349d49](https://github.com/Iniwura/falsum/commit/b9349d49ecd8be4a86abac1800d0f98ecdcf8069). The exact-head [Phase 5CT workflow](https://github.com/Iniwura/falsum/actions/runs/46205341642) passed its source-roster, reconciliation and bounded-history audit job. The metadata-only [artifact 15287009183](https://github.com/Iniwura/falsum/actions/runs/46205341642/artifacts/15287009183) contains the pinned manifest, roster and audit; no raw review text or diff hunks were uploaded.

- Pinned MIT source: Johannes Härtel, EASE 2025, commit `ccba5c6b67df1f51f4d7e7acbd0f43ed137526d4`; full archive preflight SHA-256 `605a44f00c9b6976ce2db1b07771b9f8d4d6b3a1f8fbfa420aaf4b185a3880d3`.
- Final JSONL: 1,298 records; paper-reported security-positive labels: 246. The complement is not silently treated as negative.
- CSV reconciliation: 1,217 rows are an exact pre-QA subset of the JSONL by identity and body hash; 81 JSON-only rows are 71 language and 10 bot exclusions. The CSV tag matches `tag_pre_qa`; 344 rows changed between pre-QA and post-QA labels. No source/body corruption was found.
- Bounded pre-roster overlap audit: 4,021 Git objects, 1,499 UTF-8 text blobs and 540 commit messages. One exact prior repository overlap, `keycloak/keycloak`, matched Phase5CO PR #37429. All 19 rows are excluded. Remaining roster: 1,279 rows (711 train / 261 validation / 307 holdout).
- The overlap scan does not cover issue/PR bodies, review comments, non-ancestor branches, archives, aliases, semantic overlap or private Anjoman material. Complete source independence is not established.

**Task-fit gate: no primary-benchmark inference.** The corpus labels whether a code-review comment discusses a potential security defect. It has no provider-answer pairs, better/worse answer pairs, per-answer correctness references or raw candidate provider traces. That is not the same target as whether a `SECURITY_REVIEW_GENERAL` provider answer is correct and complete. The published Härtel model is also excluded because its training script uses the full labeled set (`split=1.0`). The paper describes one human annotator with Claude-assisted QA, not independent multi-expert AppSec gold. This is a useful auxiliary comment-triage source only, not a primary same-intent Evaluators benchmark. No candidate inference was run.

**Score impact: none.** At the Phase5CT handoff, the fixed internal score remained **79/100** (19 technical, 17 coverage/originality, 13 measured improvement, 19 evidence/reproducibility, 11 ecosystem impact/adoption). Official Evaluators scoring remains separate and unassigned.

### Phase 5CV — frozen external paid-response replay (29 November 2026)

[Draft PR #167](https://github.com/Iniwura/falsum/pull/167) completed the pre-registered replay against 18 package/version cases across nine families and six ecosystems. The exact-head [Phase5CV run 46212866638](https://github.com/Iniwura/falsum/actions/runs/46212866638) passed; the aggregate-only [artifact 15290945829](https://github.com/Iniwura/falsum/actions/runs/46212866638/artifacts/15290945829) has ZIP SHA-256 `7346fb38f40fa9c144a9d7df070520ef265d5d47fd92dc5f6487e4daa7cc5c19` and report JSON SHA-256 `f3e2b9788ad953d81129a19d1888c3b89ce66e361fe65e4202ee68cc4bef5a96`.

- 98 OSV advisory IDs; 1,440 selected response rows; 476 HTTP-200 deliveries; 177 valid graded answers (95 correct, 82 wrong); 27 package-family × round clusters.
- Verdict-only: 30 false accepts, 0 false rejects, 100% graded-answer coverage, 0 abstentions, 83.05% selective accuracy.
- Pinned context-aware Verified Ask: 0 false accepts, 2 false rejects, 84.18% coverage, 28 abstentions, 98.66% selective accuracy.
- FALSUM source-bound: 0 false accepts, 22 false rejects, 63.84% coverage, 64 abstentions, 80.53% selective accuracy.
- All-call coverage across 1,440 rows: verdict-only 12.29%, Verified Ask 10.35%, FALSUM 7.85%.

FALSUM removes the verdict-only baseline's 30 false accepts, but Verified Ask also has zero false accepts and only two false rejects. It dominates FALSUM on selective accuracy and coverage. This is a negative matched-input result, not an improvement. The 177 answers are repeated responses over 18 package/version cases, not 177 independent cases. OSV package/version status is not exploitability or reachability. The baseline is external code and labels, not independent expert gold; both methods use the same pinned OSV cache. Exact-ID overlap with the bounded public inventory and Phase5CD is zero, but private Anjoman and model-pretraining overlap remain UNKNOWN. This is not a blind holdout.

The repository is MIT-licensed, but raw third-party miner responses are not separately licensed in the source notice. They were processed transiently; no raw answers, identities, receipts or payment data were committed, logged or uploaded. The raw-data use boundary remains unresolved, so PR #167 stays draft pending review. No Telegraph material acceptance, ranking change, external adoption or official submission is inferred.

**Score impact:** Phase5CP's exact seven-prompt reconstruction supports evidence/reproducibility 18 → 19. This negative Phase5CV result reduces measured improvement 13 → 12. Other categories are unchanged. The conservative total remains **78/100** (19 technical, 17 coverage/originality, 12 measured improvement, 19 evidence/reproducibility, 11 ecosystem impact/adoption). The 90/100 pre-demo threshold is not met.

Full method, source pins, artifact hashes, exact results and limitations: [Phase 5CV report](PHASE5CV_EXTERNAL_PAID_RESPONSE_REPLAY.md).

### Next actionable handoff — 29 November 2026

1. Do not run candidate inference on Härtel or relabel its comment-topic classes as provider-answer correctness.
2. Keep VADER blocked at its frozen integrity gate. Keep the eight-pair AdversarialEval result exploratory (private Anjoman overlap UNKNOWN). Keep the seven-case IronBee transfer quarantined after its negative result; do not tune on it.
3. Seek one independent reproduction of the existing ResQ or PR Guard compatibility result through the already-open [ResQ issue #102](https://github.com/resq-software/programs/issues/102), [FALSUM reproduction issue #113](https://github.com/Iniwura/falsum/issues/113), or an existing maintainer-owned channel. Both ResQ #102 and FALSUM #113 currently have no replies. The PR Guard patch is in [FALSUM PR #163](https://github.com/Iniwura/falsum/pull/163); upstream access is read-only, so no upstream submission or adoption is claimed.
4. A first technical progress comment to Telegraph Mission #202 was attempted but the connected GitHub integration returned HTTP 403 `Resource not accessible by integration`. No comment was posted. Do not retry through another identity; the write-permission gate requires an authorized channel.
5. Current Anjoman readback remains 20/20 eligible contributor rows and an active aggregate snapshot, but the public docs expose no per-row ranking-use endpoint. FALSUM row membership in the active snapshot and actual ranking use remain UNKNOWN. Do not claim network impact.
6. Keep the score at 78/100 until independent evidence or verified ecosystem impact justifies a category change. No demo below 90. Season II deadline: 1 December 2026, 23:59 UTC; if still below 90 then, stop hackathon-specific work unless new permission is given.


### Phase 5CX — full ResQ Solana lockfile replay (29 November 2026)

[Draft PR #169](https://github.com/Iniwura/falsum/pull/169) completed a frozen full registry-package/version × active RustSec advisory replay against the pinned ResQ Programs `Cargo.lock`. The exact PR-head [run 46214554995](https://github.com/Iniwura/falsum/actions/runs/46214554995) passed all seven PR workflows on head `133ad1ef7e4e8ec4ac896c3491494b1f1a91b46c`; aggregate artifact [15291620597](https://github.com/Iniwura/falsum/actions/runs/46214554995/artifacts/15291620597) contains the roster and report.

- 799 registry package/version tuples across 710 package names; 151 active matching RustSec advisories; 168 selected pairs.
- 160 pairs are new relative to the six Phase5BY calibration advisory IDs; eight are prior calibration.
- Pinned cargo-audit 0.22.2 reports four findings, all prior calibration.
- FALSUM: 160/168 determinate, eight abstentions, zero disagreements on covered pairs.
- On the 160 previously unused pairs, cargo-audit has **zero positives**. FALSUM covers 152/160, abstains on eight, and has zero false accepts against 160 negatives. New-positive sensitivity / false-rejection performance is **not estimable** because there are no positive references.
- semver@7.8.6 covers 155/160 previously unused pairs and abstains on five. It has three fewer abstentions than FALSUM; FALSUM abstains on the zstd / zstd-safe ranges listed in the [Phase5CX report](PHASE5CX_RESQ_FULL_LOCKFILE_SCAN.md).
- The application and RustSec source family were already used by Phase5BY. This is not a blind or independent source-family holdout. cargo-audit and semver are tool references, not human AppSec gold.

This is useful real Solana application compatibility and source-reproducibility evidence, not measured improvement. All GitHub Actions checks are owner-run; no independent developer reproduction, ResQ maintainer adoption, Telegraph material acceptance, ranking change, or network improvement is claimed. **No score increase is justified.** The fixed internal score remains 78/100; official Evaluators scoring remains separate and unassigned.

The next Cargo VersionReq improvement must not be tuned against this observed cohort. Freeze a separate grammar-conformance suite from Cargo's published semantics, then evaluate on a new source-disjoint application/advisory cohort. Continue seeking independent reproduction only through an existing genuine developer channel.
