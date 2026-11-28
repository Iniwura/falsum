# FALSUM pre-demo scorecard — 28 November 2026

**Status: below the required pre-demo threshold. No demo or official submission is authorized.**

## Fixed internal sprint score

The five-category internal rubric remains unchanged. This is a project-readiness assessment, not Telegraph's official score.

| Internal criterion | Score |
| --- | ---: |
| Technical quality | 19/20 |
| Evaluation coverage and originality | 17/20 |
| Measured improvement | 13/20 |
| Evidence and reproducibility | 18/20 |
| Ecosystem impact and adoption | 11/20 |
| **Total** | **78/100** |

**Required pre-demo threshold: 90/100. Gap: 12 points.**

No score increase is recorded in this iteration. The RealVuln maintainer's adoption of the order-invariance correction is genuine external benchmark impact, but it does not establish Telegraph evaluator-material acceptance, Solana application adoption, or Telegraph network usage. The ResQ integration adds real Solana application compatibility, but its four measured cases are all positive, its negative controls are previously used calibration cases, and no ResQ maintainer adoption or independent reproduction is verified. The Phase 5CA corpus is authenticated but fails its frozen data-integrity gate and produced no candidate comparison. These results do not justify changing the fixed score.

Older 84/100 and 96/100 figures in historical judge-pack documents are separate historical internal assessments. They are not organizer scores and do not replace this current fixed 78/100 sprint score.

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


### Phase 5CG — live SECURITY_REVIEW class, scorer and family registry (28 November 2026)

[PR #144](https://github.com/Iniwura/falsum/pull/144) merged as [commit 69383d3f24c885564b031e3d02be50bb39147607](https://github.com/Iniwura/falsum/commit/69383d3f24c885564b031e3d02be50bb39147607). The [live read-only run](https://github.com/Iniwura/falsum/actions/runs/46155084298) and [aggregate artifact](https://github.com/Iniwura/falsum/actions/runs/46155084298/artifacts/15267142581) establish:

- `SECURITY_REVIEW_GENERAL` is currently **judgment**, family `SECURITY_REVIEW`, with 37 miners; request field `target`; response fields `verdict`, `vulnerability_count`, `issues`, `summary`.
- The resolver returns judgment, `served_by=GENERIC`, `inherited=true`, `generic_fallback=true`, `routed=true`. The `SECURITY_REVIEW` family has no current champion. Five historical registrations remain: two superseded, two rejected and one deregistered.
- Registration 93 previously scored 0.8214286 but was superseded when the Foundation Model changed. Registration 900109 was built for the old foundation hash `0a49b325…`, while the current node reports `675c4647…`. Three other registrations failed due to a 303 batch refusal or unavailable runnable endpoints. These are compatibility/availability outcomes, not evidence that a current adapter loses on hidden evaluation.
- The live registration hint is `module=evaluator_adapter`, `register_on=SECURITY_REVIEW`, `tested_as=judgment`. This is a family target hint, not proof that FALSUM has registered an adapter.
- The current [scoring-model page](https://anjoman.ai/docs/scoring/current-models) and [adapter kit](https://github.com/telegraphprotocol/telegraph-wasm-baseline) specify MiniCheck-DeBERTa-v3-Large / 512 tokens / `lora-v2` / foundation hash `675c4647…`. The separate [training guide](https://anjoman.ai/docs/scoring/train-a-scoring-adapter), updated 25 November, still describes ModernBERT / `lora-v1`. This documentation conflict is recorded; the current-model manifest and kit are the compatibility source. No stale ModernBERT package is reused.
- The original 256 KiB HTTP cap rejected the 332,133-byte resolver response; a bounded 4 MiB cap now succeeds. The exact observed payload sizes were 55,553 / 332,133 / 5,530 bytes for Intent / resolver / family reads. Thirteen deterministic contract tests cover parser, identity, response-bound and family-registry behavior.

This is genuine live protocol-configuration evidence. It resolves the earlier class ambiguity and exposes obsolete adapter history. It does **not** demonstrate miner-quality accuracy, a new trained adapter, a successful Stage 2 competition, per-row ranking use, independent reproduction, or new network adoption. It does not change the fixed internal score.

### Updated next actionable handoff — after Phase 5CG, 28 November 2026

1. Keep the VADER candidate benchmark blocked until the source owner resolves the Phase 5CA/5CB CSV/workbook integrity differences, or a separately frozen authentic paired corpus is found. Do not repair observed records or change frozen criteria after seeing results.
2. Do not use the 14-pair generated V2 packet as human gold or as a trained adapter dataset. Obtain independently authored, source-disjoint, appropriately licensed better/worse security responses, with human adjudication and provenance. The active pool has 1,379 eligible rows from 11 submitters; this clears the public five-contributor requirement, but does not prove FALSUM's 20 rows are in the active snapshot or used for ranking.
3. Treat the target as a judgment child of `SECURITY_REVIEW`. If a compatible adapter is built, use the current MiniCheck foundation manifest and `lora-v2` participant kit, and register on the `SECURITY_REVIEW` family only after data, package, executor and human-review gates pass. Do not use ModernBERT/`lora-v1`; do not register or upload without explicit authorization.
4. Use the existing [Truvian maintainer discussion #97](https://github.com/Iniwura/falsum/issues/97) for the one unresolved WETH HOLD clarification; do not classify it as a false rejection without the maintainer's response.
5. Continue independent ResQ/Solana reproduction only through the existing [FALSUM issue #113](https://github.com/Iniwura/falsum/issues/113) and [Mission 14 coordination thread #202](https://github.com/telegraphprotocol/bounties/issues/202). Owner-run CI is not adoption.
6. Keep the fixed internal score at **78/100** until independent held-out measurement, qualified outside review, or demonstrable active Telegraph material use justifies a category change. No official organizer score is assigned. No demo below 90.

The Season II deadline remains **1 December 2026, 23:59 UTC**. If the score remains below 90 at that deadline, stop hackathon-specific work and report the shortfall; do not continue without new permission.
