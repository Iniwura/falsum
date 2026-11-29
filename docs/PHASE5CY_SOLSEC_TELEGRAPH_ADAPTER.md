# Phase 5CY — SolSec to Telegraph response adapter

**Status:** frozen protocol and implementation in progress on a scoped FALSUM branch.  
**Purpose:** provide a runnable, read-only integration from a real Solana security tool into the live Telegraph SECURITY_REVIEW_GENERAL response contract.

## Pinned external application

- Repository: [hasip-timurtas/solsec](https://github.com/hasip-timurtas/solsec)
- Source commit: [98df9dda6f5c1572c0cb785b3e2048b6a1be52da](https://github.com/hasip-timurtas/solsec/commit/98df9dda6f5c1572c0cb785b3e2048b6a1be52da)
- Version: 0.2.1
- License: MIT, from the pinned repository's LICENSE
- Interface: solsec scan PATH --json-only --output REPORT.json --no-open
- Report types: SecurityReport / AnalysisResult in the pinned src/report.rs and src/analyzer.rs

The replay uses two actual source files published by SolSec:

| Fixture | SolSec README expectation | Evidence class |
|---|---:|---|
| examples/reentrancy/vulnerable.rs | 4+ findings | Maintainer-authored expectation |
| examples/reentrancy/secure.rs | 0 findings | Maintainer-authored expectation |

These are real published fixtures, but not independent AppSec gold. A mismatch with the README is retained as a negative compatibility result rather than hidden or repaired locally.

## Adapter behavior

src/falsum/phase5cy_solsec_telegraph_adapter.py accepts the actual SolSec JSON report and validates:

- report metadata and version;
- issue list, rule, severity, message and optional evidence fields;
- exact agreement between the report's summary counters and analysis_results;
- every finding path resolves to an existing Rust file inside the pinned fixture root;
- every non-null line number is a valid 1-based line in that source file;
- the generated off-chain response and bounded on-chain projection pass the existing live contract validator.

### Conservative verdict mapping

| SolSec result | Telegraph verdict |
|---|---|
| At least one critical or high finding | Insecure |
| One or more medium / low findings and no higher finding | Needs changes |
| No findings | Needs changes |

The adapter never emits Secure from this finite static analyzer alone. An empty scan is not a clean bill of health. Every issue is explicitly marked unverified_tool_finding; the adapter does not claim independent confirmation, exploitability, deployment reachability or complete coverage.

The live response fields are verdict, vulnerability_count, issues, and summary. The published live contract does not define the nested issues[] item schema. FALSUM's item shape is therefore documented as adapter-local, not represented as an official nested schema.

SolSec currently fills scan_target with N/A, scan_duration_ms with 0, and total_files_scanned from files containing findings. The adapter does not misrepresent those fields as actual scan target, duration or total scanned files.

## Reproduction

Requirements: Python 3.11+, Rust stable, Cargo, and network access to fetch the pinned public repositories/dependencies. No API keys, model calls, wallet, RPC, signatures or paid services are needed.

~~~bash
git clone https://github.com/Iniwura/falsum.git
cd falsum
export PYTHONPATH=src

python -m unittest tests.test_phase5cy_solsec_telegraph_adapter -v

git clone https://github.com/hasip-timurtas/solsec.git /tmp/solsec
git -C /tmp/solsec fetch --depth 1 origin 98df9dda6f5c1572c0cb785b3e2048b6a1be52da
git -C /tmp/solsec checkout --detach 98df9dda6f5c1572c0cb785b3e2048b6a1be52da

cargo run --locked --manifest-path /tmp/solsec/Cargo.toml -- \
  scan /tmp/solsec/examples/reentrancy/vulnerable.rs \
  --json-only --output /tmp/solsec-vulnerable.json --no-open

PYTHONPATH=src python -m falsum.phase5cy_solsec_telegraph_adapter \
  --report /tmp/solsec-vulnerable.json \
  --source-root /tmp/solsec/examples/reentrancy \
  --source-commit 98df9dda6f5c1572c0cb785b3e2048b6a1be52da \
  --output /tmp/telegraph-vulnerable.json
~~~

Repeat the scan and adapter command for secure.rs. The hosted workflow runs both published fixtures and uploads only aggregate counts, hashes and contract-validation results; it does not upload raw source snippets or raw SolSec reports.

## Interpretation limits

This is a real application-interface and response-contract compatibility result. It is not:

- a benchmark of SolSec's detection accuracy;
- independent validation of the fixture labels;
- an independent developer reproduction;
- an upstream SolSec patch or adoption;
- a live Anjoman adapter registration or accepted evaluation-material result;
- proof that FALSUM rows are in the active ranking snapshot or were used to rank miners.

No candidate model inference, training, threshold tuning, paid calls, external repository writes, wallet actions, official submission or demo publication are part of this phase.

## Score and handoff

No score increase is assigned from an owner-run integration alone. The conservative internal score remains below the user's 90/100 pre-demo gate. Official Evaluators scoring remains separate and no organizer score is assigned.

**Next actionable handoff:** obtain one independent Solana developer replay of the exact pinned commands and aggregate result through an existing genuine developer discussion. Do not call the owner-run workflow independent, and do not claim SolSec adoption without a maintainer response.
