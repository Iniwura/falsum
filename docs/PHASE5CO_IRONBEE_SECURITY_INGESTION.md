# Phase 5CO — IronBee security-response corpus ingestion

**Status:** frozen read-only ingestion protocol; exact-head ingestion and bounded source audit verified on 28 November 2026.  
**Purpose:** resolve the prior missing-candidate-trace blocker with a real external corpus. This is not yet a FALSUM accuracy benchmark and does not claim Telegraph ranking improvement.

## Frozen external source

- Repository: [ironbee-ai/code-review-benchmarks](https://github.com/ironbee-ai/code-review-benchmarks)
- Exact commit: [d7300e86b568dad527f501f50510ab5bdbff3bb5](https://github.com/ironbee-ai/code-review-benchmarks/commit/d7300e86b568dad527f501f50510ab5bdbff3bb5)
- Repository license: MIT, pinned LICENSE blob c67723749b8df296806bec01f5f0ab9eaf8887b4
- Underlying source PR code remains under each source project's license. FALSUM stores no PR diffs, source files, prompt bodies, candidate response bodies, payment data or credentials.

The benchmark README describes 50 real pull requests, 173 human-checked golden comments, 21 models and three external judges per candidate model family. Every review was run three times. The pinned full report ranks claude-sonnet-5.5 / low at F2 64.4 across the full set.

## Inclusion protocol

The frozen rule is: include every PR in the pinned 50-PR full set that has at least one goldens.csv row with category exactly security. No candidate-output, FALSUM-result or model-score filter is used.

The frozen cohort contains:

| Source PR | Source repository | Security gold comments |
|---|---|---:|
| [cal.com #14740](https://github.com/calcom/cal.com/pull/14740) | cal.com | 1 |
| [discourse-graphite #10](https://github.com/ai-code-review-evaluation/discourse-graphite/pull/10) | discourse-graphite | 1 |
| [discourse-graphite #3](https://github.com/ai-code-review-evaluation/discourse-graphite/pull/3) | discourse-graphite | 1 |
| [discourse-graphite #4](https://github.com/ai-code-review-evaluation/discourse-graphite/pull/4) | discourse-graphite | 5 |
| [Grafana #103633](https://github.com/grafana/grafana/pull/103633) | grafana | 1 |
| [Keycloak #37429](https://github.com/keycloak/keycloak/pull/37429) | keycloak | 1 |
| [Sentry #67876](https://github.com/getsentry/sentry/pull/67876) | sentry | 1 |
| **Total** | **5 repositories** | **11** |

All 11 IDs and exact Git blob hashes are frozen in the protocol file at data/phase5co-ironbee-security-ingestion-protocol.json.

The raw candidate cohort is one pre-existing configuration and one repeat: claude-sonnet-5.5 / low / r1, seven actual response files, each with its own frozen per-PR prompt SHA. Its three-model judge panel is Gemini 4 Argon, GPT-6.1 Sol and Grok 4.7. The same panel is used for all seven selected PRs.

The model configuration was selected from the published full-set report, which includes these PRs. Therefore this is **not** a blind model-selection holdout. The source PR roster is distinct from FALSUM's earlier eight-source ReviewBench roster by repository identity, subject to the bounded historical audit below.

One response was inspected before the protocol freeze only to verify the published file shape. The inclusion roster itself was derived from the pinned security-category gold rows. No FALSUM candidate code or model inference was used to choose cases.

## What the ingestion verifies

The new module, src/falsum/phase5co_ironbee_security_ingestion.py:

1. Fetches only immutable raw URLs at the pinned dataset commit.
2. Verifies Git blob SHA-1 for the license, README, source manifest, gold rows, PR metadata, full report, underlying Martian commit marker, seven raw candidate traces and one judge result.
3. Confirms the 11 security-category gold IDs and seven source PR URLs exactly match the frozen roster.
4. Parses each original response_text and verifies it matches the benchmark's normalized findings array.
5. Maps every judge true-positive/false-positive candidate back to exactly one raw finding.
6. Maps every judge true-positive/false-negative reference back to the pinned gold comments, checks category/severity and verifies that the panel partitions each PR's gold set.
7. Reports the three-judge security-gold coverage beside a literal category-only projection. It does not upgrade either into human AppSec truth.
8. Emits only hashes, IDs, counts and bounded decisions. No response or source text is written to the result artifact.

## Source-disjointness audit

The audit scans all unique Git objects reachable from the exact pre-roster main commit 4c2fe7c6b6055b2a1f317022e52bd7bfe88ae4fc, plus searchable FALSUM issue/PR titles and bodies. It checks repository paths, repository/PR pairs, base SHAs and head SHAs.

This is bounded evidence, not complete proof. It excludes non-ancestor branches, unmerged PR refs, review comments, review diffs, attachments, archived artifacts, private Anjoman material, external aliases and semantic similarity. Large, binary and non-UTF-8 blobs are counted but not searched. Zero exact matches will not be described as proof of independence.

## Hosted verification

- PR: [#158](https://github.com/Iniwura/falsum/pull/158), exact head `56fa6499f304ee40762b7e6425111078638f0ba8`.
- Exact-head Actions run: [46193294694](https://github.com/Iniwura/falsum/actions/runs/46193294694).
- All 17 GitHub Actions workflows associated with the PR head completed successfully. The Foundation workflow ran the full tests on Python 3.11, 3.12 and 3.13 plus the dedicated `phase5co-ingestion` job; all four jobs passed.
- Aggregate-only artifact: [15282264877](https://github.com/Iniwura/falsum/actions/runs/46193294694/artifacts/15282264877), ZIP SHA-256 `1a3c862685ecb53d7b847af3f80175c66f69f4f2e273d965b53243cec08d728b`.

### Ingestion result

| Measure | Result |
|---|---:|
| Source PRs / repositories | 7 / 5 |
| Human-checked security-category gold comments | 11 |
| Pinned raw candidate runs | 7 |
| Candidate findings | 46 |
| Candidate findings explicitly labelled security | 6 |
| Three-judge panel security-gold matches | 9/11 |
| Three-judge panel unmatched security golds | 2 |
| Three-judge panel security-category false-positive candidates | 1 |
| Literal category-only security-gold matches | 6/11 |
| Category-only security candidate true positives / false positives | 5 / 1 |
| Category-only unmatched security golds | 5 |
| Gold matches found on non-security-labelled candidate findings | 3 |

The panel's 9/11 matches are a three-model LLM-judge result, not independent human adjudication. The category-only projection is a literal response-label baseline, not a credible context-aware evaluator. The difference is descriptive corpus evidence only; it is not a FALSUM result or a general accuracy estimate.

### Bounded source-identity audit

| Measure | Result |
|---|---:|
| Historical commits / reachable Git objects | 535 / 3,966 |
| Blob objects | 1,478 |
| Eligible UTF-8 text blobs scanned | 1,477 |
| Oversized blobs skipped | 1 |
| Binary / non-UTF-8 blobs skipped | 0 / 0 |
| Exact identity matches in scanned blobs / commit messages | 0 / 0 |
| Complete issue/PR title-body queries / hits | 7 / 0 |
| Truncated or incomplete issue searches | 0 |
| Complete source-independence proof | No |

The machine status is `INGESTION_VERIFIED_NO_EXACT_IDENTITIES_IN_SCANNED_SCOPE`. This is a useful negative result within the frozen scope, not complete source-disjointness proof. Non-ancestor branches, unmerged PR refs, review comments/diffs, attachments, archived artifacts, private Anjoman material, external aliases and semantic similarity remain unsearched; one oversized blob was skipped.

The separate Vercel preview failed because the free-tier deployment limit was exceeded (`api-deployments-free-per-day`, more than 100 deployments). This is a preview/deployment limitation, not a failed code or ingestion workflow. No paid upgrade was attempted.

## Interpretation boundary

This corpus supplies authentic paired candidate traces and human-checked security-category references. Candidate-to-reference matches are still made by a three-model LLM judge panel. The corpus is small (seven PRs, eleven security-category gold comments), only repeat 1 is frozen, and the selected model was ranked on the full benchmark that includes these PRs.

The first integration attempt correctly failed closed when it exposed that prompt hashes differ by PR; the protocol now pins each prompt hash separately. The next run must verify this corrected envelope before the source audit can be interpreted.

The successful run is an ingestion and bounded source-identity validation only. It does not measure FALSUM accuracy, establish independent human adjudication, prove full security recall, or show that FALSUM improved Anjoman or Telegraph rankings. The published Claude Sonnet 5.5 / low configuration was selected using the full 50-PR benchmark that includes this subset, and only repeat 1 is frozen; this is not a blind model-selection holdout.

## Next handoff

Before any FALSUM adaptation, freeze a second protocol that reconstructs or otherwise verifies the exact seven prompts from the pinned source PRs and prompt-builder inputs. Then test whether a source-bound file/line/context gate can be applied fairly to the same candidate traces. Compare it with the literal category-only control and the published three-judge panel; report false accepts, false rejects, abstentions and per-PR counts. If exact prompt reconstruction or fair source binding is unavailable, stop and document the incompatibility rather than forcing a score. Private Anjoman overlap remains UNKNOWN.
