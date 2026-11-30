# Phase5EO: VulnSage source-disjoint intake pilot

## Decision

A small, explicitly licensed source list is available, but the full paired corpus is not accessible through the current retrieval path. This phase therefore delivers a reproducible source-intake harness, not an accuracy benchmark.

## Frozen source

- Dataset repository: [Erroristotle/VulnSage](https://github.com/Erroristotle/VulnSage)
- Pinned dataset commit: [d696300451ab1f70b4c83332a2e9950d3e6ead13](https://github.com/Erroristotle/VulnSage/commit/d696300451ab1f70b4c83332a2e9950d3e6ead13)
- Source list: `vulnerability_dataset/database/new_vulnerabilities.csv`
- Git blob: `a393e3907cab8c0c88085352f5c04ffa5d182554`
- Dataset license declared in the pinned README: CC BY 4.0
- Attribution: Arastoo Zibaeirad and Marco Vieira, *VulnSage*, arXiv:2503.17885

The frozen list contains nine unique CVE/CWE records mapped to nine distinct Linux kernel commits. The source paths and commit identities are recorded in `data/phase5eo/vulnsage-source-intake-v1.json`.

The 9 CVEs were searched in the FALSUM repository before this protocol was frozen; no indexed matches were found. The commit diffs were inspected during intake, so this is not a blind holdout. It is one-project source-disjoint intake, not cross-project generalization.

## Reproducible check

`scripts/phase5eo_vulnsage_source_intake.py`:

1. Fetches the pinned 9-row CSV and verifies its Git blob SHA.
2. Verifies the pinned README's dataset-license statement.
3. Verifies the Git LFS pointer metadata without downloading the 154,038,272-byte SQLite object.
4. Resolves every Linux commit through the public GitHub API.
5. Requires exact commit SHAs, expected changed-file paths, parent history, and non-empty patch fragments.
6. Emits a JSON artifact containing commit URLs, source metadata, and patch-fragment hashes.

Run locally:

```bash
python scripts/phase5eo_vulnsage_source_intake.py --output artifacts/phase5eo-vulnsage-intake.json
```

The PR workflow runs the same check against the live pinned source records. No API key, paid service, LLM call, wallet, or external account write is used.

## What this proves

Only source provenance and reproducible ingestion for nine independently authored Linux security-fix records.

## What this does not prove

- No paired provider responses or human answer/reference records were retrieved.
- No verdict-only, context-aware, or FALSUM model comparison was run.
- No false-accept, false-reject, accuracy, or ranking metric is reported.
- The full 154 MB SQLite Git LFS object was not downloaded; the 9-row CSV is a separate small source list.
- One source project is insufficient for broad ecosystem generalization.
- No score increase is justified by this intake alone.

The next benchmark gate is access to the licensed full corpus or another licensed set containing the actual paired response/reference records, followed by a separately frozen source-disjoint cohort before any candidate changes.
