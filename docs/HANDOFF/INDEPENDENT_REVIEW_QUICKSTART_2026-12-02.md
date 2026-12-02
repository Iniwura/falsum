# FALSUM — independent reviewer quickstart (December 2)

Scope: independently reproduce public read-only evidence at the merged source revision; not an endorsement request, paid task, security audit, production adoption claim, or official scoring-adapter evaluation. Reviewer may report failure, uncertainty, or disagreement. No credentials, wallet, paid calls, private evidence or software package installation needed other than Python and Git.

## 1. Pin the release and run the deterministic tests

Use Python 3.13 and Git. Run in a new working directory.

```sh
git clone https://github.com/Iniwura/falsum.git
cd falsum
git checkout --detach b3b22c1f395e51536401053ac1f599645ec5d859
git rev-parse HEAD
```

Bash: `export PYTHONPATH=src`

PowerShell: `$env:PYTHONPATH = "src"`

```sh
python -m unittest discover -s tests -p test_solana_payment_evidence.py -v
python -m unittest discover -s tests -p test_solana_invoice_evidence.py -v
python -m unittest discover -s tests -p test_solana_dependency_source_review.py -v
```

Report actual command output, platform, Python version, revision, and failures. Do not change tests or acceptance criteria.

## 2. Reproduce historical transfer replay (optional, network access)

```sh
python scripts/season2_solana_invoice_live_replay.py --out reviewer-output/invoice.json
```

Expected when both public RPCs agree: RECORDED_FOR_REVIEW, ALREADY_RECORDED_FOR_REVIEW, REJECT_TRANSACTION_REUSE; exactly one persisted binding in the temporary test database. The invoice IDs are synthetic and no payment release, ownership, automatic action or clearance is authorized. RPC failures can legitimately cause HOLD. Use a fresh output path on repeat. Reference [owner-run combined CI](https://github.com/Iniwura/falsum/actions/runs/46787745514).

## 3. Reproduce all 21 dependency observations (optional, network access)

```sh
git clone https://github.com/Ritapossible/AdversarialEval.git adversarial-eval
git -C adversarial-eval checkout --detach 5966140f14d02b1db601e6967e66a19ab1774b52
python scripts/season2_solana_dependency_source_replay.py --source-root adversarial-eval --out reviewer-output/dependencies.json
```

Inspect the pinned external scoring script before execution. The replay authenticates its pinned source files and grades candidate decisions after public-source retrieval. No target package is installed or executed. Do not upload upstream raw paid answers, receipts or identities. Record only aggregate redacted outcomes and public advisory references. [Original result](https://github.com/Iniwura/falsum/actions/runs/46769655697) was 21/21 against historical labels, paired prior policy 17/21. Current source availability and advisory state may differ. Same-source retrospective diagnostic, not blind holdout or independent semantic accuracy.

## 4. Feedback requested

Supply exact revision, environment, commands, exit statuses, observed vs expected decisions, source failures and counterexamples. Indicate whether any result was independently reproduced, contradicted, or not attempted. A simple test run is reproduction, not integration/adoption. Independent reviewer identity and permission to attribute the report must be obtained directly. No external review has been received for this merged revision as of preparation.

## Competition status

Merged PR #261, 13/13 exact-head workflows successful, no file differences after merge. GitHub Vercel status success; direct production alias/runtime inspection not verified. Public rules at https://hackathon.telegraphprotocol.com/rules still list December 1 23:59 UTC, whereas owner relayed organizer Discord extension to December 3 23:59 UTC. Confirm signed-in portal or organizer directly; do not infer an open submission window. Internal score 86/100 remains provisional, below the 90 pre-demo gate. Final recording and official submission remain owner-dependent.
