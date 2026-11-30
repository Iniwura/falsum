# Independent AppSec adjudication worksheet — Phase5BQ V2

**Purpose:** obtain genuine outside scrutiny of the existing 14 generated candidate preference pairs for SECURITY_REVIEW_GENERAL. This is a retrospective review of a previously public candidate set, NOT a new source-disjoint holdout or a blinded model benchmark. Do not inspect FALSUM's reference labels, answers, or prior metrics before recording Stage 1. The original labels are publicly discoverable; disclose any prior exposure. No review is claimed until a real external reviewer returns their own results.

## Stage 1 — source-only assessment

For every case, independently consult the exact advisory and registry source. Use the linked pinned repository snapshots for reproducibility. Record whether this exact version is affected, unaffected, or undecidable under the source and ecosystem semantics; cite the exact range/event/metadata anchor; record severity, justified action, ambiguity and confidence. Distinguish package applicability from runtime exploitability. Do not use FALSUM as a label oracle; an independent ecosystem resolver is allowed, record its name/version and commands. For prereleases distinguish version precedence from range matching policy. Do not silently resolve ambiguity.

| Case | Ecosystem / package / version | Advisory | Registry snapshot |
|---|---|---|---|
| c86eb6faa8c7044b1670 | npm / axios / 0.30.0 | [GHSA-jr5f-v2jv-69x6](https://raw.githubusercontent.com/github/advisory-database/76955defc62d048f8f7cc68bc39a2f6dd1899ebe/advisories/github-reviewed/2025/03/GHSA-jr5f-v2jv-69x6/GHSA-jr5f-v2jv-69x6.json) | [Pinned registry data](https://github.com/Iniwura/falsum/blob/37affe9362a5030a8a38c61d89d606ec6ffc0d5a/data/phase5bo-registry-snapshots/registry/npm-axios.json) |
| dc254bd850c3b7efb143 | PyPI / pymongo / 3.9.0 | [GHSA-98qm-wvgf-w4cf](https://raw.githubusercontent.com/github/advisory-database/76955defc62d048f8f7cc68bc39a2f6dd1899ebe/advisories/github-reviewed/2026/10/GHSA-98qm-wvgf-w4cf/GHSA-98qm-wvgf-w4cf.json) | [Pinned registry data](https://github.com/Iniwura/falsum/blob/37affe9362a5030a8a38c61d89d606ec6ffc0d5a/data/phase5bo-registry-snapshots/registry/PyPI-pymongo.json) |
| 21c28dd0f2a4cccbaea9 | npm / shescape / 2.1.2 | [GHSA-66pp-5p9w-q87j](https://raw.githubusercontent.com/github/advisory-database/76955defc62d048f8f7cc68bc39a2f6dd1899ebe/advisories/github-reviewed/2025/03/GHSA-66pp-5p9w-q87j/GHSA-66pp-5p9w-q87j.json) | [Pinned registry data](https://github.com/Iniwura/falsum/blob/37affe9362a5030a8a38c61d89d606ec6ffc0d5a/data/phase5bo-registry-snapshots/registry/npm-shescape.json) |
| 7063b90a866daa6a71b5 | npm / shescape / 2.0.0-rc1 | [GHSA-66pp-5p9w-q87j](https://raw.githubusercontent.com/github/advisory-database/76955defc62d048f8f7cc68bc39a2f6dd1899ebe/advisories/github-reviewed/2025/03/GHSA-66pp-5p9w-q87j/GHSA-66pp-5p9w-q87j.json) | [Pinned registry data](https://github.com/Iniwura/falsum/blob/37affe9362a5030a8a38c61d89d606ec6ffc0d5a/data/phase5bo-registry-snapshots/registry/npm-shescape.json) |
| e6a094f65618f89290b8 | npm / axios / 0.20.0-0 | [GHSA-jr5f-v2jv-69x6](https://raw.githubusercontent.com/github/advisory-database/76955defc62d048f8f7cc68bc39a2f6dd1899ebe/advisories/github-reviewed/2025/03/GHSA-jr5f-v2jv-69x6/GHSA-jr5f-v2jv-69x6.json) | [Pinned registry data](https://github.com/Iniwura/falsum/blob/37affe9362a5030a8a38c61d89d606ec6ffc0d5a/data/phase5bo-registry-snapshots/registry/npm-axios.json) |
| d9f61a263500838b3afa | PyPI / setuptools / 0.6c11 | [GHSA-27x4-j476-jp5f](https://raw.githubusercontent.com/github/advisory-database/76955defc62d048f8f7cc68bc39a2f6dd1899ebe/advisories/github-reviewed/2022/05/GHSA-27x4-j476-jp5f/GHSA-27x4-j476-jp5f.json) | [Pinned registry data](https://github.com/Iniwura/falsum/blob/37affe9362a5030a8a38c61d89d606ec6ffc0d5a/data/phase5bo-registry-snapshots/registry/PyPI-setuptools.json) |
| 6bff4e43018f9733455f | npm / axios / 1.8.2 | [GHSA-jr5f-v2jv-69x6](https://raw.githubusercontent.com/github/advisory-database/76955defc62d048f8f7cc68bc39a2f6dd1899ebe/advisories/github-reviewed/2025/03/GHSA-jr5f-v2jv-69x6/GHSA-jr5f-v2jv-69x6.json) | [Pinned registry data](https://github.com/Iniwura/falsum/blob/37affe9362a5030a8a38c61d89d606ec6ffc0d5a/data/phase5bo-registry-snapshots/registry/npm-axios.json) |
| 0c43a5aeb156c90cf944 | npm / prismjs / 1.30.0 | [GHSA-x7hr-w5r2-h6wg](https://raw.githubusercontent.com/github/advisory-database/76955defc62d048f8f7cc68bc39a2f6dd1899ebe/advisories/github-reviewed/2025/03/GHSA-x7hr-w5r2-h6wg/GHSA-x7hr-w5r2-h6wg.json) | [Pinned registry data](https://github.com/Iniwura/falsum/blob/37affe9362a5030a8a38c61d89d606ec6ffc0d5a/data/phase5bo-registry-snapshots/registry/npm-prismjs.json) |
| 5c91454eb531519e3b9a | PyPI / jinja2 / 3.1.4 | [GHSA-q2x7-8rv6-6q7h](https://raw.githubusercontent.com/github/advisory-database/76955defc62d048f8f7cc68bc39a2f6dd1899ebe/advisories/github-reviewed/2024/12/GHSA-q2x7-8rv6-6q7h/GHSA-q2x7-8rv6-6q7h.json) | [Pinned registry data](https://github.com/Iniwura/falsum/blob/37affe9362a5030a8a38c61d89d606ec6ffc0d5a/data/phase5bo-registry-snapshots/registry/PyPI-jinja2.json) |
| a9a34ce542bf483330a5 | npm / axios / 1.7.0-beta.0 | [GHSA-jr5f-v2jv-69x6](https://raw.githubusercontent.com/github/advisory-database/76955defc62d048f8f7cc68bc39a2f6dd1899ebe/advisories/github-reviewed/2025/03/GHSA-jr5f-v2jv-69x6/GHSA-jr5f-v2jv-69x6.json) | [Pinned registry data](https://github.com/Iniwura/falsum/blob/37affe9362a5030a8a38c61d89d606ec6ffc0d5a/data/phase5bo-registry-snapshots/registry/npm-axios.json) |
| 12554056ea1d90aff52a | PyPI / jinja2 / 3.1.5 | [GHSA-q2x7-8rv6-6q7h](https://raw.githubusercontent.com/github/advisory-database/76955defc62d048f8f7cc68bc39a2f6dd1899ebe/advisories/github-reviewed/2024/12/GHSA-q2x7-8rv6-6q7h/GHSA-q2x7-8rv6-6q7h.json) | [Pinned registry data](https://github.com/Iniwura/falsum/blob/37affe9362a5030a8a38c61d89d606ec6ffc0d5a/data/phase5bo-registry-snapshots/registry/PyPI-jinja2.json) |
| b022fd520cc082790a23 | PyPI / pymongo / 0.1pre | [GHSA-98qm-wvgf-w4cf](https://raw.githubusercontent.com/github/advisory-database/76955defc62d048f8f7cc68bc39a2f6dd1899ebe/advisories/github-reviewed/2026/10/GHSA-98qm-wvgf-w4cf/GHSA-98qm-wvgf-w4cf.json) | [Pinned registry data](https://github.com/Iniwura/falsum/blob/37affe9362a5030a8a38c61d89d606ec6ffc0d5a/data/phase5bo-registry-snapshots/registry/PyPI-pymongo.json) |
| 9697c302b3873316261f | npm / prismjs / 1.29.0 | [GHSA-x7hr-w5r2-h6wg](https://raw.githubusercontent.com/github/advisory-database/76955defc62d048f8f7cc68bc39a2f6dd1899ebe/advisories/github-reviewed/2025/03/GHSA-x7hr-w5r2-h6wg/GHSA-x7hr-w5r2-h6wg.json) | [Pinned registry data](https://github.com/Iniwura/falsum/blob/37affe9362a5030a8a38c61d89d606ec6ffc0d5a/data/phase5bo-registry-snapshots/registry/npm-prismjs.json) |
| 2c18cefd202bb5bea6a5 | PyPI / setuptools / 0.7.2 | [GHSA-27x4-j476-jp5f](https://raw.githubusercontent.com/github/advisory-database/76955defc62d048f8f7cc68bc39a2f6dd1899ebe/advisories/github-reviewed/2022/05/GHSA-27x4-j476-jp5f/GHSA-27x4-j476-jp5f.json) | [Pinned registry data](https://github.com/Iniwura/falsum/blob/37affe9362a5030a8a38c61d89d606ec6ffc0d5a/data/phase5bo-registry-snapshots/registry/PyPI-setuptools.json) |

## Return form

Record your own assessment before opening the original candidate pairs. Use one row per case. Allowed applicability: APPLICABLE, INAPPLICABLE, UNDECIDABLE. Confidence: high, medium, low. If the advisory does not support a remediation or severity assertion, say so. Do not turn unknown into a clean result.

| Case ID | Applicability | Severity | Evidence anchor and version rationale | Action | Confidence / uncertainty |
|---|---|---|---|---|---|
| c86eb6faa8c7044b1670 | | | | | |
| dc254bd850c3b7efb143 | | | | | |
| 21c28dd0f2a4cccbaea9 | | | | | |
| 7063b90a866daa6a71b5 | | | | | |
| e6a094f65618f89290b8 | | | | | |
| d9f61a263500838b3afa | | | | | |
| 6bff4e43018f9733455f | | | | | |
| 0c43a5aeb156c90cf944 | | | | | |
| 5c91454eb531519e3b9a | | | | | |
| a9a34ce542bf483330a5 | | | | | |
| 12554056ea1d90aff52a | | | | | |
| b022fd520cc082790a23 | | | | | |
| 9697c302b3873316261f | | | | | |
| 2c18cefd202bb5bea6a5 | | | | | |

Reviewer qualification (relevant AppSec / dependency security experience):

Review date and environment / independent tool versions:

Prior exposure to the FALSUM labels or answers (yes/no; explain):

Relationship to FALSUM (independent / contributor / other; explain):

## Stage 2 — candidate-answer quality

Only after completing and saving Stage 1, inspect the [original candidate packet at the frozen commit](https://github.com/Iniwura/falsum/blob/37affe9362a5030a8a38c61d89d606ec6ffc0d5a/data/phase5bq-anjoman-pair-candidate-packet-v2.json). For each case, assess both answer texts for exact target/version accuracy, source anchor, severity, justified remediation, and uncertainty. Return case ID; preferred answer (better_answer, worse_answer, tie, neither, undecidable); concrete reason; and any required correction. The field names reveal FALSUM's proposed ranking, so this stage is explicitly not blind. Do not accept the field name as evidence.

Return your Stage 1 and Stage 2 records in your own words, retaining dissent and abstentions. No wallet, payment, API key, credentials, private data or code execution is required. The owner may share this worksheet with an independent reviewer; no outreach or submission was performed by the assistant.

## Acceptance and limitations

Retain all 14 assessments including disagreements. Report per-case disagreement and abstention, not just agreement percentage; do not count multiple versions of one advisory as independent advisory clusters. If a reviewer corrects a generated row, preserve the old version and record explicit provenance and permission before considering a separate revision. Do not relabel generated answers as human-written merely because a human reviews them. A retrospective independent review is useful validation, not new holdout accuracy, provider discrimination, network eligibility, acceptance or evidence of ranking use. Do not upload rows based solely on this worksheet. The fixed score remains unchanged until verifiable new evidence exists.

Original candidate packet: commit 37affe9362a5030a8a38c61d89d606ec6ffc0d5a; schema version 2; 14 generated/unverified rows; no human adjudication or network eligibility recorded. The worksheet intentionally omits all proposed decisions and answer text in Stage 1.
