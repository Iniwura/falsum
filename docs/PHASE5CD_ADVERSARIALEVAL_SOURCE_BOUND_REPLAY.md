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
