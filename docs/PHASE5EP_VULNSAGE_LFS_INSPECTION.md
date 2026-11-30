# Phase5EP: inspect the licensed VulnSage LFS database without exporting data

## Why this phase exists

Phase5EO verified a CC BY 4.0 source list of nine Linux CVE/CWE-to-commit records, but deliberately did not download the 154 MB SQLite Git LFS object. The upstream README documents per-model tables with results for four prompting strategies on vulnerable and patched code variants.

This phase verifies whether that full object is accessible and what paired model-output metadata it contains. It emits only schema and aggregate counts. It never exports code, prompts, answers, or reasoning text.

## Frozen source

- Repository: [Erroristotle/VulnSage](https://github.com/Erroristotle/VulnSage)
- Commit: [d696300451ab1f70b4c83332a2e9950d3e6ead13](https://github.com/Erroristotle/VulnSage/commit/d696300451ab1f70b4c83332a2e9950d3e6ead13)
- Object: `vulnerability_dataset/database/database.sqlite`
- LFS SHA-256: `1d560c85bec6ae7827d46695e4624471b43bfc7938cdb343b1919f36f76cae6e`
- Expected bytes: `154038272`
- Dataset license declared by the pinned README: CC BY 4.0
- Attribution: Arastoo Zibaeirad and Marco Vieira, *VulnSage*, arXiv:2503.17885

## Reproduction

The PR workflow downloads the public object into the ephemeral GitHub Actions runner, verifies exact size and SHA-256, opens SQLite read-only, runs `PRAGMA quick_check`, and records:

- table and column names;
- base vulnerability row, project, CWE and code-variant counts;
- per-model row counts and commit joins;
- paired, one-sided and missing vulnerable/patched status coverage for BASELINE, COT, THINK and THINK_VERIFY;
- aggregate status distributions and whether reasoning columns exist.

Only the small JSON metadata artifact is uploaded. The SQLite database remains in the runner's temporary directory and is not included in any artifact or repository commit.

Local command after obtaining the exact public LFS object:

```bash
python scripts/phase5ep_vulnsage_lfs_inspect.py \\
  --database /path/to/database.sqlite \\
  --output artifacts/phase5ep-vulnsage-lfs-metadata.json
```

## Evaluation boundary

This is a licensed external model-output dataset, not a same-intent Telegraph provider-response corpus.

- Its outputs are researcher-run model responses to vulnerable and patched code variants.
- Vulnerable and patched variants are different inputs, not identical-input provider comparisons.
- Its model-specific tables do not constitute human-adjudicated AppSec answer/reference pairs.
- It cannot be used to claim FALSUM improves `SECURITY_REVIEW_GENERAL` miner ranking.
- No candidate, verdict-only baseline, context-aware baseline, accuracy, false-accept, false-reject or Telegraph ranking metric is computed in this phase.

If the object is available, the artifact will establish whether it is useful for a separate, clearly labelled vulnerability-detection study. Any such study requires its own predeclared source-disjoint cohort and cannot raise the Telegraph evaluator score by itself.

## Data minimisation

The inspector never selects or writes raw code, prompts, answer text or reasoning text. It reads only SQLite schema and aggregate SQL counts. The uploaded artifact contains metadata only.


## Verified result — 30 November 2026

Exact-head workflow: [46470935600](https://github.com/Iniwura/falsum/actions/runs/46470935600). The metadata artifact is [15401324990](https://github.com/Iniwura/falsum/actions/runs/46470935600/artifacts/15401324990).

- The 154,038,272-byte object matched the pinned LFS SHA-256 exactly.
- SQLite `quick_check` returned `ok`.
- The base table contains 593 rows, 593 distinct commit hashes, 491 CVEs and 52 CWE categories.
- All 593 rows contain both vulnerable and patched code variants.
- Projects: Linux 198, Mozilla 321, Xen 74.
- Ten model tables each contain 593 rows; all 5,930 model rows join to the base table, with zero orphan commit rows.
- The four strategies across ten model tables provide 23,720 paired vulnerable/patched status rows.
- Reasoning columns exist for COT, THINK and THINK_VERIFY. One THINK_VERIFY reasoning pair is missing in the DeepSeek-R1 7B table; the other inspected reasoning pairs are complete.

This confirms a substantial external model-output dataset, but it does not resolve the required Telegraph corpus gap. These are researcher-run model outputs on different vulnerable/patched code inputs, not external provider answers to identical `SECURITY_REVIEW_GENERAL` requests or human-adjudicated answer/reference pairs. No source-disjoint cohort, candidate comparison, accuracy metric or score increase is claimed.
