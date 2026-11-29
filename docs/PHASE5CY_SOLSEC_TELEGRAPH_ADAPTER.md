# Phase 5CY — SolSec to Telegraph response adapter

**Status:** runnable read-only integration on a scoped FALSUM branch.  
**Purpose:** connect a real Solana security tool to the live Telegraph SECURITY_REVIEW_GENERAL response contract without treating unadjudicated scanner output as confirmed security truth.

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

These are real published fixtures, but not independent AppSec gold.

## Exact replay result

The pinned SolSec 0.2.1 CLI completed both scans. The original v1 mapping and the later rule-level replay produced the following identical counts:

| Published fixture | Findings | High reentrancy | Medium unchecked_account | README expectation |
|---|---:|---:|---:|---|
| vulnerable.rs | 9 | 4 | 5 | 4+; matched |
| secure.rs | 9 | 4 | 5 | 0; not matched |

The secure fixture's four high reentrancy findings are anchored at lines 31, 66, 104 and 140. Its five medium unchecked_account findings are at lines 176, 187, 198, 207 and 213. The vulnerable fixture has the same rule-count and severity-count profile, with its findings at different source locations.

The detailed aggregate shows one repeated rule/message signature across the two fixtures, five repeated occurrences of the unchecked_account message, and no identical full finding hashes because source paths, lines and snippets differ. This is a negative fixture-separation result: the pinned scanner does not distinguish its README-labeled secure reentrancy example from the vulnerable example by finding count or rule-count profile.

The README expectation is maintainer-authored, not independent gold. Therefore this is not a measured false-positive rate or a representative accuracy estimate. The result is nevertheless a concrete compatibility warning that must remain visible.

Evidence:
- [Initial exact CLI replay, run 46223263930](https://github.com/Iniwura/falsum/actions/runs/46223263930)
- [Rule-level exact replay, run 46223752880](https://github.com/Iniwura/falsum/actions/runs/46223752880)
- [Aggregate-only artifact, artifact 15294564571](https://github.com/Iniwura/falsum/actions/runs/46223752880/artifacts/15294564571)

## Adapter behavior and safety amendment

src/falsum/phase5cy_solsec_telegraph_adapter.py accepts the actual SolSec JSON report and validates:

- report metadata and version;
- issue list, rule, severity, message and optional evidence fields;
- exact agreement between the report's summary counters and analysis_results;
- every finding path resolves to an existing Rust file inside the pinned fixture root and, in the hosted replay, to the exact fixture passed to the CLI;
- every non-null line number is a valid 1-based line in that source file;
- every non-null code snippet is non-empty, requires a line number, and matches that exact pinned source line after trimming; optional columns must fit the anchored line;
- the generated off-chain response and bounded on-chain projection pass the existing live contract validator.

Protocol v1 was frozen before the first scan. Its critical/high-to-Insecure mapping produced Insecure for both fixtures, including the README-labeled secure fixture. That is an unsafe overstatement for unadjudicated static output.

Protocol v2 therefore supersedes the v1 verdict mapping as a safety correction, not a performance-tuning step:

| SolSec output | Telegraph verdict |
|---|---|
| Any unadjudicated findings, including critical/high | Needs changes |
| No findings | Needs changes |
| Independent adjudication | Outside this adapter; only then can a separate evaluator choose Secure or Insecure |

The adapter never emits Secure or Insecure from this finite static analyzer alone. An empty scan is not a clean bill of health. Every issue is marked unverified_tool_finding and includes the pinned SolSec source revision. The issue count is a count of tool findings, not confirmed vulnerabilities. Phase5CZ additionally binds each reported snippet to its exact source line and binds each hosted report to the one fixture file actually passed to the CLI; see [the frozen source-anchor amendment](../data/phase5cz-solsec-source-anchor-protocol.json).

The v2 policy was replayed successfully on both published fixtures: [exact workflow run 46224064347](https://github.com/Iniwura/falsum/actions/runs/46224064347) and [aggregate-only artifact 15295191933](https://github.com/Iniwura/falsum/actions/runs/46224064347/artifacts/15295191933). Both responses remain Needs changes with 9 unadjudicated findings; both off-chain and on-chain contract checks are complete. The artifact records the identical rule-count and severity-count profiles and five shared occurrences of the unchecked_account rule/message.

The live response fields are verdict, vulnerability_count, issues, and summary. The published live contract does not define the nested issues[] item schema. FALSUM's item shape is therefore adapter-local, not represented as an official nested schema.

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
  --expected-file /tmp/solsec/examples/reentrancy/vulnerable.rs \
  --output /tmp/telegraph-vulnerable.json

cargo run --locked --manifest-path /tmp/solsec/Cargo.toml -- \
  scan /tmp/solsec/examples/reentrancy/secure.rs \
  --json-only --output /tmp/solsec-secure.json --no-open

PYTHONPATH=src python -m falsum.phase5cy_solsec_telegraph_adapter \
  --report /tmp/solsec-secure.json \
  --source-root /tmp/solsec/examples/reentrancy \
  --source-commit 98df9dda6f5c1572c0cb785b3e2048b6a1be52da \
  --expected-file /tmp/solsec/examples/reentrancy/secure.rs \
  --output /tmp/telegraph-secure.json
~~~

The expected-file option prevents a report for one fixture from being relabeled as the other. The adapter also rejects a snippet that does not match its exact pinned source line. The hosted workflow runs both published fixtures and uploads only aggregate counts, finding locations/messages and hashes plus contract-validation results; it does not upload raw source snippets or raw SolSec reports.

## Interpretation limits and external blocker

This is a real application-interface and response-contract compatibility result. It is not:

- a benchmark of SolSec's detection accuracy;
- independent validation of the fixture labels;
- an independent developer reproduction;
- an upstream SolSec patch or adoption;
- a live Anjoman adapter registration or accepted evaluation-material result;
- proof that FALSUM rows are in the active snapshot or were used to rank miners.

The GitHub collaborator-permission lookup for the upstream SolSec repository returned HTTP 403, Resource not accessible by integration. No upstream issue or pull request was attempted. The reproducible result remains available in FALSUM's public PR and the existing Solana reproduction discussion.

No candidate model inference, training, threshold tuning, paid calls, external repository writes, wallet actions, official submission or demo publication are part of this phase.

## Score and handoff

No score increase is assigned from this owner-run integration or the negative fixture result. The conservative internal score remains below the user's 90/100 pre-demo gate. Official Evaluators scoring remains separate and no organizer score is assigned.

**Next actionable handoff:** obtain one independent Solana developer replay of the exact pinned commands and aggregate result through the existing FALSUM Solana reproduction discussion. Do not call the owner-run workflow independent, and do not claim SolSec adoption without a maintainer response.
