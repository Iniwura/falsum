# Independent reviewer — source-only, no provider-payload access

Use this current route in preference to the historical public-provider guides while third-party response-data permissions remain unresolved. This is a bounded source-contract reproduction, not blind human gold or provider accuracy.

## Start with the pinned reviewed main

Use a fresh checkout. Do not modify FALSUM's source or frozen reference labels before the baseline run.

```sh
git clone https://github.com/Iniwura/falsum.git
cd falsum
git checkout --detach 37affe9362a5030a8a38c61d89d606ec6ffc0d5a
PYTHONPATH=src python -m unittest discover -s tests -p 'test_phase5ag_reviewed_reference_evaluator.py' -v
PYTHONPATH=src python -m falsum.phase5ag_reviewed_reference_evaluator --ecosystem npm --package axios --version 1.5.0 --reference GHSA-wf5p-g6vw-rhxx --out reviewer-axios.json
PYTHONPATH=src python -m falsum.phase5ag_reviewed_reference_evaluator --ecosystem RubyGems --package rack --version 3.2.5 --reference GHSA-xj5v-6v4g-jfw6 --reference GHSA-7mqq-6cf9-v2qp --out reviewer-rack.json
```

On PowerShell set `$env:PYTHONPATH='src'` before the Python commands instead of the Bash prefix. Use unused output filenames: the CLI deliberately refuses to overwrite prior results.

The inputs are constructed package/version queries, using three existing authenticated GitHub-reviewed advisory files. The selected tests and CLI require no provider-payload fetch, wallet, API key, model or Telegraph payment after checkout. Expected documented statuses: Axios applicable; Rack first inapplicable and second applicable. Both outputs must deny completeness and security clearance. Tests also check wrong targets, unknown identifiers, duplicate aliases, malformed ranges and source tampering.

## Reviewer evidence

Record your own environment, exact Git SHA, commands, exit codes, observed decisions, deviations and negative findings. A fork workflow or reproducible transcript can support independent developer reproduction only if you actually ran it independently; it does not make you an independent AppSec adjudicator. Do not run the broad historical public-provider replay for this source-only route.

An optional separate local integration challenge is available in draft [PR #212](https://github.com/Iniwura/falsum/pull/212), at `52f0d7d050bb88abc63b8ca54feb74eaeae0d96d` (not merged):

```sh
git fetch origin 52f0d7d050bb88abc63b8ca54feb74eaeae0d96d
git checkout --detach 52f0d7d050bb88abc63b8ca54feb74eaeae0d96d
PYTHONPATH=src python -m unittest discover -s tests -p 'test_agent_evidence_heartbeat.py' -v
```

Its dedicated original [Hermes component CI](https://github.com/Iniwura/falsum/actions/runs/46391732991) is owner-run evidence only. No claim of a complete agent workflow, paid purchase or external adoption is implied. Do not install a scheduler, change permissions or make a transaction.

Send findings through an owner-authorized channel if you choose; a failed reproduction is as useful as a pass. Do not include secrets, raw third-party provider responses, personal addresses or private evidence. No external contact is performed by adding this guide.

The current score remains 78/100 and no official submission or demo completion is claimed.
