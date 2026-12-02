# Phase5EC — production-core replay of Phase5BO

## Purpose

Phase5BO froze 14 cases (12 additional cases relative to Phase5BN plus two prerelease regression cases) across PyPI and npm. Its separate improved candidate and frozen external reference both scored 14/14.

Phase5EC checks whether FALSUM's production `src/falsum/osv.py::version_status` resolver independently matches the same 14 frozen reference labels. It reuses Phase5BO's immutable local advisory and registry snapshots; the replay performs no live registry or advisory reads.

## Method and integrity

- Pins the Phase5BO protocol, result, candidate module and production `osv.py` Git blob IDs.
- Loads all six advisory snapshots and six registry snapshots through Phase5BO's existing SHA-256-verifying loader.
- Verifies every target version is present in its immutable registry snapshot.
- Calls the production `osv.version_status` resolver directly for all 14 cases.
- Compares against the frozen Phase5BO reference labels and preserves the historical Phase5BO result.

## Claim limits

This is a retrospective cross-implementation check on the same 14 cases already evaluated in Phase5BO. The 12 additional cases were unseen relative to Phase5BN but are not new to the Phase5BO evaluation. The reference labels are external version-applicability labels, not human AppSec gold. No new holdout, exploitability, security clearance, adoption, ranking or superiority claim is made.


## Metadata correction

A source-level audit of Phase5BO's `prerelease_cases` coverage counter found the historical result blob reports four even though five frozen targets are prereleases under the ecosystem-native parsers. The recomputed Phase5BO audit now reports five; the historical result JSON remains frozen at four. Phase5EC records both values while preserving all 14 case decisions and the 14/14 score:

- PyPI: `setuptools@0.6c11` (PEP 440 `c` alias), `pymongo@0.1pre`
- npm: `shescape@2.0.0-rc1`, `axios@0.20.0-0`, `axios@1.7.0-beta.0`

The old Phase5BO count predicate recognized hyphen prereleases, `pre` suffixes and `rc`, but missed the PEP 440 `c` alias. Phase5EC recomputes the count with `packaging.version.Version.is_prerelease` for PyPI and strict SemVer prerelease syntax for npm. It reports five recomputed prerelease targets and separately retains the historical Phase5BO JSON count of four. This is a **coverage metadata correction only**; the original result blob is preserved, and no case label or 14/14 policy score changes.


## Verified retrospective replay result

The offline Phase5EC workflow completed successfully:

- **Production core:** 14/14 against frozen Phase5BO reference labels.
- **Historical Phase5BO improved candidate:** 14/14, preserved unchanged.
- **Advisory snapshots:** 6/6 SHA-256 verified.
- **Registry snapshots:** 6/6 SHA-256 verified.
- **Production unknown outcomes:** 0.
- **Regressions against the historical candidate:** 0.
- **Prerelease targets:** five under ecosystem-native parsing; the Phase5BO result's metadata counter reported four because it missed the PEP 440 `c` alias in `setuptools@0.6c11`.

Workflow: [46458194158](https://github.com/Iniwura/falsum/actions/runs/46458194158)  
Artifact: [Phase5EC replay JSON](https://github.com/Iniwura/falsum/actions/runs/46458194158/artifacts/15397955025)  
Artifact SHA-256: `f017cf87f0b70f6a7e408d347bb6cfc4999e3f256218c08961f337285de4b794`  
Committed result: `data/phase5ec-production-core-retrospective-replay-result.json`

This is a retrospective cross-implementation check, not a new independent holdout or human AppSec gold.

### Revalidation after Phase5BO metadata correction

The 14/14 Phase5BO artifact above is retained as a historical result whose stored prerelease count is four. The recomputed Phase5BO audit now reports five after recognizing `setuptools@0.6c11`; it does not rewrite the historical result JSON. Phase5EC pins that historical result, reports its stored count (four), and separately reports the recomputed count (five). The latest branch is awaiting a fresh exact-head Phase5BO/Phase5EC CI replay. The historical 14/14 decision result is unchanged; this retrospective replay is not a new holdout.
