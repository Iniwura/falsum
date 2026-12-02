# FALSUM — Season II final competition package
**Frozen source: 8760bdf222253130b47f78af5f315ecf035d9705 | 2 December 2026**

This supersedes all earlier submission worksheets, scores and release references. Development closed for Season II. Official entry not submitted; final recording not yet made. Working deadline: December 3, 23:59 UTC, per organizer announcement supplied by entrant (December 4, 00:59 WAT). Public rules still display the earlier deadline; use the organizer extension and signed-in official H2 submission form. No new purchases or evaluation uploads required for this package.

## 1. Submission fields — ready to copy

- Project: FALSUM — Evidence-bound security intelligence evaluation
- Track: Evaluators — evaluation material
- Intent: SECURITY_REVIEW_GENERAL; family SECURITY_REVIEW
- Repository: https://github.com/Iniwura/falsum
- Frozen release: https://github.com/Iniwura/falsum/tree/8760bdf222253130b47f78af5f315ecf035d9705
- Working public evidence experience: https://falsum-evidence-lab.vercel.app/
- Applications: https://falsum-evidence-lab.vercel.app/applications/
- Evidence workbench: https://falsum-evidence-lab.vercel.app/witness/
- Telegraph material requirements: https://anjoman.ai/docs/scoring/contribute-evaluation-data
- Intent bounty: https://github.com/telegraphprotocol/bounties/issues/96
- Team/contact, GitHub username that starred the bounties repository, demo URL, showcase and buyer-introduction permissions: entrant to supply truthfully.

### Public summary
FALSUM makes AI-generated security intelligence easier to verify before developers rely on it. It binds vulnerability claims to exact dependency versions, authenticated advisory sources and supporting evidence, distinguishing contradictions from insufficient evidence. Its SECURITY_REVIEW_GENERAL evaluation-material contribution previously showed 20 eligible rows in Anjoman. The public workbench presents reproducible security-review examples and evidence, while the released Python components support version applicability, evidence integrity, read-only Solana payment verification and local invoice replay protection.

On a retrospective Rust advisory interval cohort, reference agreement improved from 13/188 to 188/188, including appropriate unknowns. On a 21-case historical Solana dependency cohort, the paired source-review policy improved from 17/21 to 21/21. A final external source-only comparison matched safedeps on all 13 supported npm cases; superiority was not established. A public developer report identified an HTTP response resource-cleanup problem, fixed in merged PR #263. All ten PR-triggered workflows passed on the tested correction. A self-controlled paid ACP demonstration completed on Base mainnet and separate Telegraph intelligence was purchased on Base Sepolia testnet. These are not evidence of independent paying demand. Developers can reproduce the pinned source without credentials or purchases. The entry is evaluation material, not a registered scoring adapter; ranking use and customer adoption are unverified.

### What makes the contribution useful
Security answers may cite the right advisory but name the wrong package, version or root cause. FALSUM checks bounded source-backed claims and refuses to turn missing evidence into a security clearance. The primary contribution is reproducible evaluation material and validation logic, not an unrestricted autonomous security reviewer. Commercial verification examples show how the same evidence discipline applies to paid intelligence, dependency decisions and payment reconciliation.

## 2. Release and final strict assessment (internal, not promotional claims)

Original engineering rubric, excluding demo and administrative submission:
| Criterion | Nov 29 | Final | Max |
|---|---:|---:|---:|
| Technical quality | 19 | 19 | 20 |
| Coverage and originality | 17 | 19 | 20 |
| Measured improvement | 13 | 17 | 20 |
| Evidence and reproducibility | 18 | 20 | 20 |
| Ecosystem impact and adoption | 11 | 14 | 20 |
| Total | 78 | 89 | 100 |

Official-track estimate, based on the Nov 27 captured Evaluators rubric at https://github.com/Iniwura/falsum/blob/8760bdf222253130b47f78af5f315ecf035d9705/docs/H2_EVALUATORS_RUBRIC_2026-11-27.md (current public page defaults to Apps & Agents, so do not apply that track's weights):
| Criterion | Final estimate | Max |
|---|---:|---:|
| Measurement validity, discrimination, baselines | 30 | 40 |
| Integrity and robustness | 14 | 15 |
| Reproducibility and protocol compatibility | 9 | 10 |
| Useful coverage and improvement | 9 | 10 |
| Documentation and integration clarity | 4 | 5 |
| Organic growth, education and developer activation | 17 | 20 |
| Total | 83 | 100 |

Both are qualitative estimates, not official scores or qualification guarantees. Estimated measurement validity exceeds the documented 28/40 technical minimum, but judges determine eligibility and actual scores. The 95 target was not achieved; no points for fabricated adoption, repeated testing, or the cleanup fix alone. Comparative superiority, active ranking use, broad semantic accuracy, and external production adoption remain unestablished. Previous independent technical critique and accepted upstream correction already counted. Do not count the Codex-assisted reproduction as independent human review or assume reviewer organizational independence. No deductions for unrecorded demo or unsubmitted entry. Close research now.

Final source readback confirms PR #263 merged at 8760bdf222253130b47f78af5f315ecf035d9705. Tested PR head f44d61a9da523ca96cb0cf4365603c409421b49b; only two files changed from b3b22c1, and their blob hashes match the merged source: src/falsum/sources.py c12b1e4f9ce65a3568be93ea782a1c063921ac41 and tests/test_answer_claims.py 8bb69436d9349d14e4d26daaa1b8033e052610a4. All ten visible PR workflows successful; foundation run has one separately skipped job. On each of three Python versions, logs report 1,928 tests, OK (skipped=10): 1,918 non-skipped tests and no failures per version, not 5,784 distinct passing tests. Windows and Ubuntu reviewer regression jobs successful.

## 3. Judge evidence index (prior revisions explicitly labeled)

| Evidence | Verified result and scope | Link |
|---|---|---|
| Final correction | HTTPError response explicitly closed; regression checks closure; decision policy unchanged | [PR #263](https://github.com/Iniwura/falsum/pull/263) |
| Final foundation | Python 3.11/3.12/3.13: 1,928 reported per run, 10 skipped, no failures | [CI](https://github.com/Iniwura/falsum/actions/runs/46899612112) |
| Final reviewer regression | Windows and Ubuntu successful | [CI](https://github.com/Iniwura/falsum/actions/runs/46899612239) |
| Public critique | Original independent Axios boundary feedback | [Issue #113](https://github.com/Iniwura/falsum/issues/113#issuecomment-7278465789) |
| Attributable local reproduction | GIFTEDLOV: 23/23 focused tests at b3b22c1, Windows/Python 3.14.3; mocked 404 exposed cleanup issue; explicitly Codex-assisted, not independent human review; contributor relationship not independently established | [Report](https://github.com/Iniwura/falsum/issues/113#issuecomment-7347497394) |
| Closed feedback | Finding fixed and merged | [Response](https://github.com/Iniwura/falsum/issues/113#issuecomment-7348184416) |
| External upstream contribution | RealVuln deterministic matching correction merged; not customer use | [Upstream PR #70](https://github.com/kolega-ai/Real-Vuln-Benchmark/pull/70) |
| Evaluation material | Previously observed 20/20 eligible rows, not active ranking proof or registered scorer | [Intent mapping / status](https://github.com/Iniwura/falsum/blob/8760bdf222253130b47f78af5f315ecf035d9705/docs/H2_EVALUATORS_RUBRIC_2026-11-27.md) |
| Rust comparison | 13/188 to 188/188 reference agreement; 175 additional determinate results; five unknowns preserved; retrospective interval check | [Run](https://github.com/Iniwura/falsum/actions/runs/46629140614) |
| Dependency source review | 21/21 historical labels; paired prior policy 17/21; 11 listed, seven empty, three appropriate holds; source-only, previously observed cohort | [Combined candidate run](https://github.com/Iniwura/falsum/actions/runs/46787745357) |
| Final bounded external comparison | FALSUM and safedeps 13/13 each on npm; all 25 OSV queries succeeded; FALSUM held 12 PyPI cases outside this module's scope; baseline 24/25 overall; no superiority | [Closed PR #262](https://github.com/Iniwura/falsum/pull/262) / [run](https://github.com/Iniwura/falsum/actions/runs/46885034105) |
| Historical paid-response comparison | FALSUM original coverage 63.84%, accuracy 80.53% on decided; hold-only experiment 52.54%/97.85%; Verified Ask 84.18%/98.66%. Zero false accepts for each; research only | [Run](https://github.com/Iniwura/falsum/actions/runs/46761271838) |
| Negative research | RealVuln F3 decreased 20.2458 to 18.9965; AACR marginal tradeoff, not semantic superiority | [RealVuln](https://github.com/Iniwura/falsum/actions/runs/46737730499) / [AACR](https://github.com/Iniwura/falsum/actions/runs/46638583020) |
| Native SOL | Historical finalized transfer corroborated by two public RPCs; isolated remote consumer, four calls, 28 safety assertions; no new transfer | [Remote consumer](https://github.com/Iniwura/falsum/actions/runs/46787745557) |
| Invoice replay | One recorded binding, same invoice idempotent, different invoice rejected; synthetic IDs and temporary local database; not distributed replay or invoice ownership | [Run](https://github.com/Iniwura/falsum/actions/runs/46787745514) |
| Virtuals ACP | Self-controlled Base mainnet job 83120: 0.010 USDC funded; 0.009 provider receipt; actual settlement corroborated, not autonomous independent demand | [Settlement evidence](https://github.com/Iniwura/falsum/actions/runs/46639002959) |
| Telegraph purchase | Base Sepolia test USDC; signal commitment recomputed and transfer corroborated; historical Miner mapping/receipt-hash preimage unresolved | [Signal evidence](https://github.com/Iniwura/falsum/actions/runs/46740454008) |
| Production | Owner dashboard confirmed b3b22c1 production/current, four live route/viewport checks, zero automated axe violations; final 8760bdf Vercel status success (new alias not separately read back) | [Browser run](https://github.com/Iniwura/falsum/actions/runs/46787745790) / [latest deployment](https://vercel.com/iniwura-akurus-projects/falsum-evidence-lab/8K3XhePEwBewWGse6Fiw1Z5dxVLn) |

Historical artifact digests and previous scope disclosures: https://github.com/Iniwura/falsum/blob/afbe5c6dad2a55d37077b553cd7b879107f7e1e7/docs/HANDOFF/SEASON2_ENTRY_WORKSHEET_2026-12-02.md . Historical source-only replays use publicly available advisory data and may differ as sources change. The public site is a static evidence experience, not a live inference endpoint. No new full external review of 8760bdf claimed; final resource fix verified by CI. Owner-relayed 69/69 retest not counted as separately attributable proof. Protected evaluation rows, raw paid provider answers, private keys and confidential evidence are not redistributed. Third-party benchmark source repositories and licenses remain linked in their frozen protocols.

## 4. How to run — copyable reviewer instructions

Prerequisites: Git and Python 3.13 recommended. No wallet, API key or payment for deterministic tests. Run in a fresh directory.
```sh
git clone https://github.com/Iniwura/falsum.git
cd falsum
git checkout --detach 8760bdf222253130b47f78af5f315ecf035d9705
git rev-parse HEAD
```
Set PYTHONPATH: Bash `export PYTHONPATH=src`; PowerShell `$env:PYTHONPATH = "src"`.
```sh
python -m unittest discover -s tests -p test_answer_claims.py -v
python -m unittest discover -s tests -p test_solana_payment_evidence.py -v
python -m unittest discover -s tests -p test_solana_invoice_evidence.py -v
python -m unittest discover -s tests -p test_solana_dependency_source_review.py -v
```
Expected: successful tests, unsupported semantic claims held rather than accepted, mismatch and reuse rejected. Final source cleanup test closes mocked HTTP error body. Optional live historical replay (network access, no new payment):
```sh
python scripts/season2_solana_invoice_live_replay.py --out reviewer-output/invoice.json
```
Expected when RPC observations match: RECORDED_FOR_REVIEW, ALREADY_RECORDED_FOR_REVIEW, REJECT_TRANSACTION_REUSE; one persisted record. A source failure legitimately holds. Use a fresh output path on repeat. Optional 21-case dependency replay: inspect pinned third-party scoring script before executing.
```sh
git clone https://github.com/Ritapossible/AdversarialEval.git adversarial-eval
git -C adversarial-eval checkout --detach 5966140f14d02b1db601e6967e66a19ab1774b52
python scripts/season2_solana_dependency_source_replay.py --source-root adversarial-eval --out reviewer-output/dependencies.json
```
Expected historical comparison 21/21; live source drift may change the result. No target package installed or executed. No automatic payment release, install permission or security clearance. All payment history is read-only; no new spend needed.

## 5. Final recording plan (4 minutes; script, not an actual recorded demo)

Open the public site, evidence workbench, applications, eligible-material dashboard, final PR and evidence runs before recording. Hide account details, balances, credentials and protected test data. Record at 1080p if available, readable text, no music required.

**0:00–0:35 | Problem and product.** Screen: homepage then witness. Narration: "AI-generated security reviews can sound convincing while citing an incorrect package version or unsupported vulnerability. FALSUM checks what the evidence actually establishes, separates contradictions from uncertainty, and never treats missing proof as security clearance."

**0:35–1:20 | Real evaluation example.** Screen: public witness; choose a published review pair and display its source-bound evidence. Narration: "Here is a real review example. We inspect the claimed target, version and advisory evidence rather than trusting the verdict alone. An unsupported claim is held for review. This makes evaluation material more useful to a network comparing intelligence quality." Show actual UI output only; do not narrate an outcome that does not appear.

**1:20–2:05 | Telegraph contribution and measurement.** Screen: Anjoman eligible count (redact account details), Rust run, dependency run and final comparison. Narration: "Our Evaluators entry is evaluation material for SECURITY_REVIEW_GENERAL, with 20 previously eligible rows. We are not submitting a registered scoring adapter. On the Rust interval reference cohort we improved agreement from 13 to 188 out of 188. The historical dependency policy improved from 17 to 21 out of 21. In the final external npm comparison we matched safedeps at 13 out of 13; that is not a claim of general superiority."

**2:05–2:55 | Commercial evidence.** Screen: application evidence, Telegraph testnet signal run, ACP settlement and invoice replay output. Narration: "FALSUM also demonstrates evidence-backed paid intelligence. A Telegraph purchase on Base Sepolia was checked against public chain evidence. A separate self-controlled ACP service on Base mainnet completed a 0.010 USDC funded job with 0.009 USDC received by the provider. Our read-only Solana verifier demonstrates a historical finalized transfer and prevents a duplicate invoice binding within one trusted database. No independent paying customer or automatic settlement is claimed."

**2:55–3:35 | Reliability and developer feedback.** Screen: original critique, attributed reproduction, merged PR #263, foundation CI. Narration: "Developers can reproduce the source without a wallet. A published Codex-assisted reproduction found a resource-cleanup bug. We fixed it, added a regression, and merged the correction. Ten workflows succeeded; the foundation matrix reported 1,928 tests per Python version, including ten skipped and zero failures."

**3:35–4:00 | How to try.** Screen: pinned release and this package's run instructions. Narration: "FALSUM is open for inspection and reproduction. Clone the frozen release, run the targeted tests, and inspect the evidence. The goal is better-supported security intelligence, not automatic approval. This is our Telegraph Season II Evaluators entry." End on repo and working site links.

## 6. Actual submission checklist — no further engineering

- [x] Comparative experiment closed, including unfavorable results.
- [x] Production verification of prior public release and final Vercel status.
- [x] Public developer feedback and attributed reproduction documented with limitations.
- [x] Resource-cleanup fix merged and tested.
- [x] Final strict scorecard and evidence freeze at 8760bdf.
- [x] Entry text, reviewer instructions, evidence links and recording script prepared.
- [ ] Entrant records actual 2–5 minute demo (or permitted accessible equivalent), uploads it and tests reviewer access.
- [ ] Confirm official entry form, team/contact, required repo star and private reviewer access. Choose permissions personally.
- [ ] Submit via official H2 website by the announced extension, save confirmation and final submitted URLs. https://hackathon.telegraphprotocol.com/ ; official rules https://hackathon.telegraphprotocol.com/rules .

No new release tag necessary: the immutable full commit SHA defines the frozen source; this document is saved on the existing documentation branch only. No new application code, research, benchmark, deployment, outreach, expenditure or submission made during closeout. Remaining actions are recording and authorized entry submission. Do not reopen completed work or delay submission for an arbitrary internal score.
