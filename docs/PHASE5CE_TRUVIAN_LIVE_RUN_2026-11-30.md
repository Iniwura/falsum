# Phase5CE — Truvian live Security Review run replay (30 November 2026)

**Status: exact-head replay passed; one negative-case compatibility result.** This is a new published application run, not one of the seven historical Phase5CE memo-roster fixtures.

## External application evidence

Source: [mrnetwork0001/Truvian commit `27ea786b200be3784dcca29aa743d0ea306dac2e`](https://github.com/mrnetwork0001/Truvian/commit/27ea786b200be3784dcca29aa743d0ea306dac2e)

Pinned run log:

`integrations/agents/examples/runs/mcp-demo-2026-11-30T13-47-48-525Z.json`

Git blob: `dbf2c6b574902b229053e84158057811f99e82ac`

At 2026-11-30 13:47:48 UTC, Truvian's listing-review application used `SECURITY_REVIEW_GENERAL` for a UNI-on-Ethereum listing. Its published run record shows:

- Security miner: **TxLens**
- Security request cost: **$0.02 test USDC**
- Signal hash: `0x4355945af5660436b349897b51184f093873105ce62cf97b9d2eb24df22a04a8`
- Receipt hash: `0x677c7955641e8c4e8acba123ed61aed9e6e1d05c91de6c28780afc51bd3ff966`
- Application decision: **REVIEW**
- Security finding: `security.not_examined`, severity `review`
- Signed memo: `KCuNceVo`, SHA-256 `3a0a74a51ea4885aa86e43e86cbb8879c38adde5188b7aa11607baba67b01279`

The run log includes the memo signer/signature and a verification step. The pinned Truvian source confirms that its preflight logic calls `notExamined(summary, issues)` and emits `security.not_examined` when the security response did not examine the contract.

This is an actual external application run and an actual miner request. The request was paid by Truvian's own test agent in test USDC. It is not a FALSUM request, an independent customer purchase, a human adjudication, or evidence that FALSUM is adopted.

## Reproducible FALSUM integration

The new replay:

1. Checks out the exact Truvian commit and verifies all pinned Git blobs.
2. Parses the exact published run log without executing its code.
3. Fetches the existing public memo using `GET /api/memo/KCuNceVo`.
4. Verifies the existing memo with Truvian's documented free, non-mutating `POST /api/memo/verify`.
5. Reuses the verified envelope in FALSUM's existing Phase5CE response-integrity and target-binding logic, avoiding a second GET or verification POST.
6. Compares the FALSUM disposition with Truvian's recorded security finding and emits only an aggregate report.

Pinned external source files:

- `docs/INTEGRATE.md`: documents the memo verification endpoint as free.
- `src/shield/server.ts`: exposes GET of an existing memo and a free verification route explicitly documented as making no Telegraph request.
- `src/shield/memo.ts`: implements digest recomputation and signer recovery.
- `src/shield/preflight.ts`: implements the target-examination check and `security.not_examined` finding.
- `src/shield/public/docs/pages/limits.html`: identifies Telegraph devnode purchases as test USDC on Ethereum Sepolia.

## Run locally

Check out Truvian at the pinned commit and run:

```bash
PYTHONPATH=src python -m unittest discover -s tests -p 'test_phase5ce_truvian_live_run.py' -v
PYTHONPATH=src python scripts/phase5ce_verify_truvian_live_run.py \
  --protocol data/phase5ce-truvian-live-run-2026-11-30.json \
  --truvian-root /path/to/Truvian \
  --out phase5ce-truvian-live-run-report.json
```

The command performs one GET of the existing memo and one free, non-mutating signature-verification POST. It does not call `/api/preflight`, `/engine/ask`, any miner, or a payment endpoint. It creates no memo and performs no wallet or signing action. The uploaded artifact contains aggregate dispositions and integrity metadata only; it omits the raw memo and response text.

Hosted verification: [workflow `phase5ce-truvian-live-run`](../.github/workflows/phase5ce-truvian-live-run.yml).

### Exact-head result

The pinned run replay passed on PR #237 head `83372eb8212348cff0d4ca98657e73b0a128613c`:

- [Exact-head workflow 46517105762](https://github.com/Iniwura/falsum/actions/runs/46517105762)
- [Aggregate-only artifact 15425451795](https://github.com/Iniwura/falsum/actions/runs/46517105762/artifacts/15425451795)
- Artifact ZIP SHA-256: `8bba2764a6da391a642ab848db7f096ebecd7529df0388cd31d1fa3d0a32b602`
- Extracted JSON SHA-256: `18cad8c51d8b0789da5b091eb99644b42d2f1d78baf928ba8d892a27a3020026`

The report records one exact disposition agreement:

- FALSUM: **REVIEW**, reasons `VERDICT_NEEDS_CHANGES` and `PROVIDER_SAYS_NOT_EXAMINED`
- Truvian: **REVIEW**, finding `security.not_examined`
- Exact agreement: **1/1**
- Existing memo signature: verified; digest and signer match the pinned run log
- Telegraph response contract: **invalid and incomplete**; target basis is null

This is a successful replay of a negative, unexamined-response case. It is not evidence of a valid completed security review, a clean result, or security clearance. The adapter correctly holds for review. The separate PR #238 carries the source-parity correction for the `Needs changes` verdict and its independent blocking exceptions; it remains subject to its own exact-head checks.

## Interpretation and limits

- The expected comparison is a single published negative case: FALSUM should return `REVIEW` because the answer did not examine the target; Truvian also recorded `REVIEW` with `security.not_examined`.
- If the exact-head replay passes, it demonstrates one reproducible compatibility agreement on a new external app run. It does not establish general accuracy, false-acceptance/false-rejection rates, human gold, or blind holdout performance.
- A valid memo signature authenticates the memo envelope, not the truth of the miner's security claims.
- Truvian's public evaluator documentation identifies its adapters 312 and 316 with `SMART_CONTRACT_AUDIT` and `CORPORATE_REGISTRY_LOOKUP`. Do not imply adapter 312 evaluated this `SECURITY_REVIEW_GENERAL` request.
- The run does not establish that the request was used in the Ranking half of Telegraph's evaluation pool.
- The replay is run by FALSUM CI against public data. It is not independent reproduction of FALSUM, maintainer-approved adoption, or a third-party review.
- The external application's test-USDC spend is not a FALSUM payment. FALSUM made no paid call.
- No score increase is claimed. Keep the internal score at 78/100 until stronger independent evidence or measured improvement justifies a change.
