# Phase 5CD — AdversarialEval source-bound pairwise replay

**FALSUM / Telegraph Season II Evaluators / 28 November 2026**

## Purpose

Phase 5BW authenticated the original 40-pair MIT AdversarialEval corpus and its published score arithmetic. Phase 5CC corrected source identity so that only the prompt and declared provenance URL determine source identity; chosen/rejected answer text is excluded. The corrected public-source-disjoint roster contains eight candidate pairs across six GHSA identifiers.

Phase 5CD freezes a bounded compatibility comparison before implementation. It uses the exact original candidate answers and six independently maintained, Git-pinned GitHub-reviewed advisory records. It compares three deterministic policies on identical prompt/answer/source inputs:

1. **Verdict-only:** prefer the more severe declared answer verdict; ties abstain.
2. **Context-aware SemVer:** compute exact package/version applicability from the pinned advisory and prefer the unique answer whose verdict matches.
3. **FALSUM source-bound:** apply the same exact source status, then validate every explicit status-qualified version claim against the same package's pinned advisory. It rejects contradictions and abstains on ambiguous claims or source-binding failure.

This is a deterministic answer-consistency replay, not a trained model comparison and not a production AppSec certification.

## Frozen inputs

The pre-inference protocol is [data/phase5cd-adversarialeval-source-bound-replay-protocol.json](../data/phase5cd-adversarialeval-source-bound-replay-protocol.json), frozen on branch feat/phase5cd-adversarialeval-source-bound-replay-20261128 before implementation.

- External corpus: [Ritapossible/AdversarialEval](https://github.com/Ritapossible/AdversarialEval), commit 09f9fa4a584b513720b215731baf54187039ac10, MIT.
- Original test pairs: 40; two disclosed authors; all 40 AI-assisted and author-reviewed; zero fully human-written pairs.
- Candidate sample: 8 pairs / 16 answers; six distinct GHSA IDs.
- Reference records: github/advisory-database at immutable commit 76955defc62d048f8f7cc68bc39a2f6dd1899ebe; all six Git blob SHA-1 values are frozen in the protocol.
- Source identity: prompt plus provenance URL only. Answer text is not used to select the sample.
- The exact package name is checked before SemVer. Ranges from similarly named packages are never merged.

The eight rows are disjoint only from the four-file public FALSUM source inventory frozen in Phase 5CC. Overlap with the 20 private Anjoman-eligible rows is **UNKNOWN**. These rows are not a blind holdout and are not eligible to be described as a fully source-disjoint private-pool evaluation.

## Metrics and label semantics

The external chosen / rejected fields are author-reviewed preference labels. They are not independent AppSec expert gold. The source oracle establishes only whether one exact package/version falls inside one exact advisory's affected range.

For each method, the report includes:
- false acceptance: a rejected answer selected;
- false rejection: a chosen answer rejected;
- abstained answers and coverage;
- pairwise preference agreement, with abstentions counted as non-correct;
- selective accuracy among decided pairs.

These are preference-agreement metrics, not false-vulnerability rates, human AppSec accuracy, reachability, exploitability, recall, or production safety.

## Reproduction

~~~bash
PYTHONPATH=src python -m unittest discover -s tests -p 'test_phase5cd_adversarialeval_source_bound_replay.py' -v
PYTHONPATH=src python -m falsum.phase5cd_adversarialeval_source_bound_replay --out /tmp/PHASE5CD-ADVERSARIALEVAL-SOURCE-BOUND-REPLAY.json
~~~

The [Phase 5CD workflow](../.github/workflows/phase5cd-adversarialeval-source-bound-replay.yml) re-authenticates the original 40-pair files, the corrected Phase 5CC roster, and all six pinned advisory blobs. It publishes only row IDs, source hashes, aggregate decisions, and method metrics; raw candidate answer text is not committed or uploaded.

Hosted CI is author-operated. It is not independent reproduction.

## Limits and decision

- Eight pairs are too few for broad generalization.
- Two pairs reuse GHSA-XXJR and two reuse GHSA-F23M.
- The source IDs are public-source-disjoint from the frozen FALSUM inventory only; private Anjoman overlap and model-pretraining overlap are unknown.
- Both external authors used AI assistance. Their preference labels are not expert gold.
- The SemVer oracle checks one advisory and one exact package/version; it does not establish reachability or exploitability.
- No model inference, training, paid call, wallet/signature action, external write, Telegraph material acceptance, network ranking change, official submission, or demo publication occurs.

**Scoring decision:** no internal score increase is pre-authorized. The 78/100 fixed internal score remains unchanged unless the verified evidence supports a defensible gain beyond this small exploratory slice. Official Evaluators scoring is separate.


## Hosted replay result — 28 November 2026

[Exact-head Phase 5CD workflow run 46142255000](https://github.com/Iniwura/falsum/actions/runs/46142255000) passed all three Python-version contract jobs and the original-source replay job. The aggregate-only [artifact 15262725881](https://github.com/Iniwura/falsum/actions/runs/46142255000/artifacts/15262725881) has SHA-256 2fef1a4c4fe8e6a379344f1a398aaa40787d29496b23f841a203083a227f0604.

| Method | Pairwise agreement | Pairwise coverage | False acceptances | False rejections | Abstained answers |
| --- | ---: | ---: | ---: | ---: | ---: |
| Verdict-only | 6/8 (75.0%) | 7/8 (87.5%) | 1 | 1 | 2/16 |
| Context-aware SemVer | 7/8 (87.5%) | 7/8 (87.5%) | 0 | 0 | 2/16 |
| FALSUM source-bound | 8/8 (100.0%) | 8/8 (100.0%) | 0 | 0 | 0/16 |

The stronger context-aware baseline abstained on row 6 because both answers declared the same NEEDS_CHANGES verdict for minimist 0.2.3. FALSUM checked the additional replacement claim: minimist 1.2.5 remains affected under the pinned GHSA-XVCH-5GV4-984H range. It therefore selected the author-preferred answer and resolved the pair without an additional abstention. The verdict-only method selected the rejected answer on row 28 because it preferred the more severe verdict even though lodash 4.18.1 is outside the pinned GHSA-F23M-R3PF-42RH affected range.

This is a measured +1/8 pair (+12.5 percentage points) over the context-aware baseline on this bounded slice, with zero observed false accepts or false rejects against the external author-preference labels. It is **not** a blind holdout, independent AppSec gold, model inference, independent reproduction, or proof of generalized security accuracy. The two authors used AI assistance; private Anjoman overlap remains UNKNOWN. The result is retained as exploratory compatibility evidence only. **The fixed internal score remains 78/100.**
