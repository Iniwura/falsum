# PyPI package identity — deterministic contract correction

Base: `37affe9362a5030a8a38c61d89d606ec6ffc0d5a`.

## Problem

The existing OSV `version_status` uses case-insensitive string equality for package identity. PyPI distribution names are also separator-insensitive under [PEP 503](https://peps.python.org/pep-0503/#normalized-names) and [PyPA name normalization](https://packaging.python.org/en/latest/specifications/name-normalization/). The [OSV schema](https://ossf.github.io/osv-schema/#affectedpackage-field) requires normalized PyPI names. A legitimate underscore/dot spelling therefore previously missed a hyphenated advisory package and abstained. Malformed package-name or ecosystem fields could also raise instead of abstaining.

## Scope and verification contract

Use fictional package `fixture-lib` and a PEP 440 interval introduced at 0, fixed at 2.0. Equivalent valid names must agree on both affected and unaffected sides of the boundary; distinct or invalid names must stay unknown. Malformed same-ecosystem sibling identity must prevent a clean verdict. npm names must not acquire PyPI separator normalization. The original source evidence, comparator semantics, verdict policy, and frozen benchmark cohorts are unchanged. No raw provider response or historical holdout was used to select or test this fix. The added tests are deterministic development regressions, not a blinded accuracy measurement.

Run `PYTHONPATH=src python -m unittest discover -s tests -p 'test_osv.py' -v` and the foundation suite. Check the actual exact-head CI result before asserting execution. Local checkout is blocked by DNS in the connected session.

## Limits

This addresses one identifiable source-binding failure mode, not all false rejections or abstentions in PR #167. Other ecosystems retain their existing name comparison semantics; no general identity-correctness, deployment safety, ranking, independent adoption, or improved benchmark accuracy is claimed. Score remains 78/100. No official submission or merge.
