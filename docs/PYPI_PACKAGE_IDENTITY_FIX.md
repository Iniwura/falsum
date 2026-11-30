# OSV package identity — deterministic contract correction

Base: `37affe9362a5030a8a38c61d89d606ec6ffc0d5a`.

## Problem

The existing OSV `version_status` used case-insensitive string equality for every package identity. That is wrong for two different ecosystem contracts. PyPI distribution names are separator-insensitive under [PEP 503](https://peps.python.org/pep-0503/#normalized-names) and [PyPA name normalization](https://packaging.python.org/en/latest/specifications/name-normalization/), so equivalent underscores, dots and hyphens must normalize. Go module paths are case-sensitive: the [official Go Modules Reference](https://go.dev/ref/mod#module-proxies) case-encodes uppercase path elements so `example.com/M` and `example.com/m` remain distinct. The previous global case-folding could conflate different Go modules. Malformed package-name or ecosystem fields could also raise instead of abstaining.

## Scope and verification contract

Use fictional package `fixture-lib` and a PEP 440 interval introduced at 0, fixed at 2.0. Equivalent valid names must agree on both affected and unaffected sides of the boundary; distinct or invalid names must stay unknown. Malformed same-ecosystem sibling identity must prevent a clean verdict. npm names must not acquire PyPI separator normalization. Go module paths must retain exact case; the synthetic `example.com/M` versus `example.com/m` test proves a wrong-case package cannot inherit an exact-version affected label. The original source evidence, comparator semantics, verdict policy, and frozen benchmark cohorts are unchanged. No raw provider response or historical holdout was used to select or test this fix. The added tests are deterministic development regressions, not a blinded accuracy measurement. Five focused package-identity regression methods now cover PyPI equivalence and malformed names, Go case sensitivity, ecosystem-label validation, and isolation from npm normalization.

Run `PYTHONPATH=src python -m unittest discover -s tests -p 'test_osv.py' -v` and the foundation suite. Check the actual exact-head CI result before asserting execution. Local checkout is blocked by DNS in the connected session.

## Limits

This addresses one identifiable source-binding failure mode, not all false rejections or abstentions in PR #167. Other ecosystems retain their existing name comparison semantics; no general identity-correctness, deployment safety, ranking, independent adoption, or improved benchmark accuracy is claimed. Score remains 78/100. No official submission or merge.
