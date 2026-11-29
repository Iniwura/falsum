# SECURITY_REVIEW mission record

This is a reviewer-facing record of verified local work. It is not a claim of
Telegraph registration, ranking, adoption, paid execution or Anjoman
eligibility. The draft PR records only the verified local and hosted evidence;
no bounty comment on issues #198 or #202, Anjoman upload, registration or paid
execution has been made.

## Public competitive context read on 29 November 2026

- [Issue #198](https://github.com/telegraphprotocol/bounties/issues/198) records
  Ritapossible's public claim of 264 train / 87 validation / 40 independent
  test pairs, 24 resolved Polymarket markets and 338 signed/anchored evidence
  files. It also records Ayushsingh82's 12-question, paid FX benchmark with
  receipts. These are competitor-reported public claims, not independently
  re-verified by FALSUM.
- [Issue #202](https://github.com/telegraphprotocol/bounties/issues/202) records
  Truvian's public claim of an 83.33% / 30-case canonical scorer for
  `SMART_CONTRACT_AUDIT`, and Sireadell's 150-row `CODE_PATCH_VERIFY_GENERAL`
  contribution moving to review. They demonstrate live network evidence that
  FALSUM does not currently have.
- FALSUM's defensible differentiator is narrower: source-pinned,
  repository-disjoint security cases with separate reference ledgers and
  explicit claim/category/remediation auditing. It currently loses on live
  registration and paid mission proof. The official kit class contract is now
  correctly resolved to the `hybrid` family class; the model gate still fails
  and no package is ready for registration.

## Issue #198 — Evaluators

Draft progress message for owner review:

> FALSUM has implemented a source-pinned `SECURITY_REVIEW_GENERAL` adapter
> data path against the public RealVuln benchmark at commit
> [`d376b96`](https://github.com/kolega-ai/Real-Vuln-Benchmark/tree/d376b96b64337de19e01e17a51ddb2f54814f432).
> The current kit is pinned to
> [`a2f02cd`](https://github.com/telegraphprotocol/telegraph-wasm-baseline/tree/a2f02cd52bff4e2969d5db01658806a2daa22cf5).
> The 74-case corpus is split 57 train / 9 validation / 8 holdout across ten
> repositories. The eight holdout rows come from one repository, so the
> repository-cluster count is one; they are not eight independent repository
> clusters. The official dataset gate passes and manual-review references are
> kept separate from trainer files. A read-only derived-answer audit reports
> 75% complete-quality accuracy (6/8 rows) for one source-dataflow heuristic
> versus 50% always-status controls; this is not adapter accuracy or a provider
> benchmark. The official adapter gate fails at 1/8. The pinned kit resolves
> the registered `SECURITY_REVIEW` family and its `_GENERAL` child to the
> `hybrid` package class; the earlier judgment export was a local
> configuration error. FALSUM therefore makes no working-adapter,
> registration, ranking, eligibility or adoption claim.
> Reviewers can rebuild
> the corpus and rerun the commands in
> [`PHASE5E_CURRENT_SECURITY_REVIEW_ADAPTER.md`](./PHASE5E_CURRENT_SECURITY_REVIEW_ADAPTER.md).

## Issue #202 — mission workflow

Draft progress message for owner review:

> The current evidence supports a reproducible, unpaid triage workflow only:
> pinned source context → structured claim and evidence anchor → remediation
> action → independent manual-review comparison. No paid request, Telegraph
> receipt, customer adoption or production delivery is claimed. The current
> adapter route remains unregistered and ACP is suspended. The workflow is
> intentionally bounded by the negative official adapter-gate result above;
> it should not be presented as a live mission contribution until an
> owner-authorized package passes the official build/score/serve checks and
> network evidence is available.

## Reviewer workflow under five minutes

From a fresh checkout:

```text
python -m venv .venv
.venv\Scripts\activate        # Windows; use . .venv/bin/activate on Linux
pip install -e .
PYTHONPATH=src python -m unittest tests.test_phase5e_current_adapter_data -v
PYTHONPATH=src python scripts/phase5e_build_realvuln_adapter_data.py --out-dir .phase5e-realvuln-data
PYTHONPATH=src python scripts/phase5e_evaluate_claim_actions.py --data-dir .phase5e-realvuln-data
```

The final two commands require read-only access to the pinned public RealVuln
raw files. The official Telegraph kit commands in the adapter document add
the model-specific dataset gate and build checks; they do not authorize a
wallet, upload or registration.
