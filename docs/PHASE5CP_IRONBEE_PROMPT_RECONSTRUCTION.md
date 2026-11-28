# Phase 5CP — exact IronBee candidate-prompt reconstruction

**Status:** <badge>not applicable</badge> exact seven-PR prompt reconstruction verified on 28 November 2026.

## Purpose

Phase5CO ingested seven authentic candidate response traces and eleven human-checked security-category reference comments from the MIT-licensed [IronBee code-review benchmark](https://github.com/ironbee-ai/code-review-benchmarks), pinned at commit [d7300e86b568dad527f501f50510ab5bdbff3bb5](https://github.com/ironbee-ai/code-review-benchmarks/commit/d7300e86b568dad527f501f50510ab5bdbff3bb5).

Phase5CP reconstructs the exact prompt that produced each published candidate response. It verifies the prompt templates, prompt builder, run-size configuration, source PR base/head commits, ordered changed-file list, source file content, diffs, prompt SHA-256 prefix, character count, patch-only list and cut-patch list.

This is a prerequisite for a fair same-input comparison. It is not FALSUM inference, an accuracy benchmark, independent AppSec adjudication, Anjoman acceptance or Telegraph ranking impact.

## Frozen inputs

- Protocol: [data/phase5cp-ironbee-prompt-reconstruction-protocol.json](../data/phase5cp-ironbee-prompt-reconstruction-protocol.json)
- Source roster and candidate trace blobs: [Phase5CO protocol](../data/phase5co-ironbee-security-ingestion-protocol.json)
- Upstream prompt builder: `crbench/prompt.py`, Git blob `27c9a117c9293e885b35a29731c2b5092820e7e1`
- System prompt blob: `f0cfde4475edb115b62bdf57aaf8542b2514561d`
- User prompt blob: `3999067f287566751cf5df632a7f2aa7ca6a1ba6`
- Run settings blob: `cd436425488ac29cd1ddae4b4b78975c24c224a3`
- Configuration loader blob: `8c79fc02b0f5e307106240631261f40b59062c09`

The audit reads only the seven already-frozen mirror PRs under the `code-review-benchmark` owner. Each mirror PR's base and head must equal the exact Phase5CO source identities. No additional PRs, models, candidate outputs or labels are selected.

## Manual reconstruction smoke test

Before implementing the seven-case runner, I independently reconstructed the Cal.com #14740 prompt from its pinned mirror PR, raw file contents at the exact head SHA, the pinned prompt templates and the published run settings.

| Measure | Published trace | Reconstructed |
|---|---:|---:|
| Prompt SHA-256 prefix | `737127e6dd2f1ce2` | `737127e6dd2f1ce2` |
| Prompt characters | 135,287 | 135,287 |
| Changed files | 15 | 15 |
| Patch-only files | 1 | 1 |
| Cut patches | 0 | 0 |

The reconstructed full prompt SHA-256 is `737127e6dd2f1ce281b57d8a3c930d76465bb3dc4c136e2e10cf31975f1e0d8c`. The patch-only file is `apps/web/public/static/locales/en/common.json`. No prompt or source text was committed.

This one-case smoke test is not the full seven-case result. The hosted Phase5CP workflow must independently reproduce all seven.


## Upstream source-content availability rule

The first hosted reconstruction attempt exposed one real input-provenance mismatch. Run [46195337323](https://github.com/Iniwura/falsum/actions/runs/46195337323) reconstructed six of seven prompts exactly. The only mismatch was `discourse-graphite__4`: the reconstruction included `Gemfile_rails4.lock` as full text, while the published prompt marked it patch-only. The source mirror contains readable text for that file, but the benchmark's own dataset ingestion code intentionally excludes `.lock` files.

The exact upstream ingestion implementation is now pinned as `crbench/dataset.py`, Git blob `b3996b91cd23b1ca9db285617d793c429342b587`. The reconstruction parses and verifies the upstream `BINARY_EXT` and `CONTENT_MAX_BYTES` literals, and mirrors the additional rule that a file with no patch, positive change count and zero additions has no full content. This includes the `.lock` exclusion; it does not infer file availability from the candidate's expected `patch_only` list.

The first run's mismatch was 210,470 reconstructed characters versus 196,560 published characters, with one rather than two patch-only files. It was a reconstruction defect, not a candidate-model result. The corrected code now applies the pinned dataset-ingestion rules. The corrected final hosted run reconstructed all seven prompts exactly. The first 6/7 result remains preserved here as the diagnostic that exposed the missing upstream .lock-file rule.

## Implementation and safety

- `src/falsum/phase5cp_ironbee_prompt_reconstruction.py` reimplements the pinned prompt-construction path and verifies the exact prompt hash prefix and prompt metadata.
- The workflow fetches the source-mirror PR metadata and files read-only. It checks base/head SHAs, pinned dataset metadata and the upstream dataset.py content-availability rules.
- Files above 240,000 UTF-8 bytes are safely treated as diff-only: even at four bytes per code point they exceed the upstream 60,000-codepoint full-file limit.
- Only hashes, IDs, counts and bounded file-path metadata are written to the report. Raw prompts, source code and candidate response bodies are not written.
- No model inference, paid API call, wallet action or external write is performed.

## Hosted verification

- PR: [#159](https://github.com/Iniwura/falsum/pull/159).
- Final exact-head run: [46195626407](https://github.com/Iniwura/falsum/actions/runs/46195626407), head `7bb095087e71740c811135a3c32acf28e6d8d1fc`.
- Final aggregate-only artifact: [15283915520](https://github.com/Iniwura/falsum/actions/runs/46195626407/artifacts/15283915520), ZIP SHA-256 `3ca452c40fd7c375e26e1ad0d5e0c98ca4b76d72831c62b9f68d076b78002475`.
- Result: **7/7 exact prompt reconstructions**, across **144 changed source files** and seven immutable base/head pairs.
- For every PR, all five checks passed: prompt SHA-256 prefix, prompt character count, ordered patch-only list, ordered cut-patch list and changed-file count.

| Frozen source PR | Changed files | Full-content files | Patch-only files | Prompt characters | SHA-256 prefix |
|---|---:|---:|---:|---:|---|
| cal.com #14740 | 15 | 14 | 1 | 135,287 | `737127e6dd2f1ce2` |
| discourse-graphite #10 | 36 | 34 | 2 | 258,930 | `8f11679c6ebf320c` |
| discourse-graphite #3 | 10 | 9 | 1 | 68,127 | `69d79387ebe62f53` |
| discourse-graphite #4 | 28 | 26 | 2 | 196,560 | `134647f45cf88f8a` |
| grafana #103633 | 4 | 4 | 0 | 109,532 | `e2fe98b0f2909fbf` |
| keycloak #37429 | 48 | 41 | 7 | 609,994 | `102c2083fcb68471` |
| sentry #67876 | 3 | 3 | 0 | 100,237 | `7c38d228f2867683` |

The upstream source mirror base/head commits matched the frozen Phase5CO identities for all seven PRs. No prompt body, source code or candidate response body was written to the repository or artifact.

## Interpretation limits

Even if all seven prompts reconstruct exactly, the candidate model configuration was selected on the full 50-PR benchmark that includes this subset. Only repeat 1 is frozen. Candidate-to-reference matches remain the published three-model LLM judge panel, not independent human adjudication. Phase5CO's public source-identity scan is bounded; private Anjoman overlap and semantic overlap remain unknown.

The local ModernBERT scorer requires a PEFT adapter directory. No adapter weights are committed in the FALSUM repository, and the historical training workflow run [41124535661](https://github.com/Iniwura/falsum/actions/runs/41124535661) exposes no retained artifact. Therefore an actual FALSUM model-vs-baseline score cannot be produced from the currently accessible repository and Actions artifacts. No paid inference or substitute model is being used.

## Next handoff

1. Freeze a source-bound file/line/context evaluation protocol on the exact same seven prompts and response traces. Compare the literal category-only projection, the published three-judge panel and a clearly labelled deterministic FALSUM source-evidence gate only if the evidence schema permits a fair comparison.
2. Report false accepts, false rejects, coverage and abstentions against the published panel mapping, explicitly labelled panel-relative rather than independent human AppSec accuracy.
3. The ModernBERT adapter remains unavailable in the repository and retained Actions artifacts. If the source-bound gate cannot be applied fairly, record the incompatibility and do not manufacture a FALSUM model result.
4. Preserve the fixed rubric. The evidence/reproducibility point increase is limited to exact prompt provenance; no measured-improvement or ecosystem-adoption points are awarded.
