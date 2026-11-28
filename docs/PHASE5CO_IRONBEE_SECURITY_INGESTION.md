# Phase 5CO — IronBee security-response corpus ingestion

**Status:** frozen read-only ingestion protocol; hosted exact-head verification pending.  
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

- Protocol: data/phase5co-ironbee-security-ingestion-protocol.json
- Focused tests: python -m unittest discover -s tests -p "test_phase5co_ironbee_security_ingestion.py" -v
- Workflow: .github/workflows/phase5co-ironbee-security-ingestion.yml
- Exact-head run: pending
- Machine-readable artifact: pending

## Interpretation boundary

This corpus supplies authentic paired candidate traces and human-checked security-category references. Candidate-to-reference matches are still made by a three-model LLM judge panel. The corpus is small (seven PRs, eleven security-category gold comments), only repeat 1 is frozen, and the selected model was ranked on the full benchmark that includes these PRs.

The first integration attempt correctly failed closed when it exposed that prompt hashes differ by PR; the protocol now pins each prompt hash separately. The next run must verify this corrected envelope before the source audit can be interpreted.

The first successful run is an ingestion and source-identity validation only. It does not measure FALSUM accuracy, establish independent human adjudication, prove full security recall, or show that FALSUM improved Anjoman or Telegraph rankings.

## Next handoff

After the ingestion and source audit pass, freeze a second protocol before any FALSUM adaptation. Apply a source-bound file/line/context gate to the exact same seven inputs and candidate traces; compare it with the literal category-only control and the published three-judge panel. Report false accepts, false rejects, abstentions and per-PR counts. If the source-bound gate cannot be fairly applied to this response shape, stop and document that incompatibility rather than forcing a score.
