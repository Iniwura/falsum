# Phase5BQ V2 candidate packet — AI technical review (30 November 2026)

## Scope and status

- Reviewed packet: [`data/phase5bq-anjoman-pair-candidate-packet-v2.json`](../data/phase5bq-anjoman-pair-candidate-packet-v2.json), blob SHA `3263940a295999b9bc674001b50772e51ebfdd00`.
- Reviewed frozen semantics protocol: [`data/phase5bo-ecosystem-semantics-protocol.json`](../data/phase5bo-ecosystem-semantics-protocol.json).
- Packet contains 14 candidate pairs. Every row remains `CANDIDATE_NOT_SUBMITTED`; `human_adjudicated=false`, `network_eligible=false`; packet-level `human_adjudication=false`, `network_eligibility=false`.
- This is an AI technical consistency review of the candidate packet and its recorded range semantics. It is **not** human AppSec adjudication, independent developer reproduction, source-hash re-computation, live registry re-fetch, Anjoman acceptance, or permission to sign/upload.

## Pair-by-pair range-label check

| # | Pair ID | Ecosystem package/version | Advisory | Frozen affected interval | Packet label | AI interval check |
|---:|---|---|---|---|---|---|
| 1 | `c86eb6faa8c7044b1670` | npm `axios@0.30.0` | `GHSA-jr5f-v2jv-69x6` | `>=1.0.0,<1.8.2`; `>=0,<0.30.0` | INAPPLICABLE | Consistent: 0.30.0 is at the exclusive upper bound of the older branch and below the newer branch |
| 2 | `dc254bd850c3b7efb143` | PyPI `pymongo@3.9.0` | `GHSA-98qm-wvgf-w4cf` | `>=3.9.0,<4.18.3` | APPLICABLE | Consistent: inclusive lower bound |
| 3 | `21c28dd0f2a4cccbaea9` | npm `shescape@2.1.2` | `GHSA-66pp-5p9w-q87j` | `>=1.7.2,<2.1.2` | INAPPLICABLE | Consistent: exactly the exclusive upper bound |
| 4 | `7063b90a866daa6a71b5` | npm `shescape@2.0.0-rc1` | `GHSA-66pp-5p9w-q87j` | `>=1.7.2,<2.1.2` | APPLICABLE | Consistent under the frozen SemVer prerelease-inclusive interval policy |
| 5 | `e6a094f65618f89290b8` | npm `axios@0.20.0-0` | `GHSA-jr5f-v2jv-69x6` | `>=1.0.0,<1.8.2`; `>=0,<0.30.0` | APPLICABLE | Consistent under the frozen SemVer prerelease-inclusive interval policy |
| 6 | `d9f61a263500838b3afa` | PyPI `setuptools@0.6c11` | `GHSA-27x4-j476-jp5f` | `>=0,<0.7` | APPLICABLE | Consistent under the protocol's PEP 440 parsing of the legacy prerelease spelling |
| 7 | `6bff4e43018f9733455f` | npm `axios@1.8.2` | `GHSA-jr5f-v2jv-69x6` | `>=1.0.0,<1.8.2`; `>=0,<0.30.0` | INAPPLICABLE | Consistent: exactly the exclusive upper bound of the newer branch |
| 8 | `0c43a5aeb156c90cf944` | npm `prismjs@1.30.0` | `GHSA-x7hr-w5r2-h6wg` | `>=0,<1.30.0` | INAPPLICABLE | Consistent: exactly the exclusive upper bound |
| 9 | `5c91454eb531519e3b9a` | PyPI `jinja2@3.1.4` | `GHSA-q2x7-8rv6-6q7h` | `>=0,<3.1.5` | APPLICABLE | Consistent: below the exclusive fixed boundary |
| 10 | `a9a34ce542bf483330a5` | npm `axios@1.7.0-beta.0` | `GHSA-jr5f-v2jv-69x6` | `>=1.0.0,<1.8.2`; `>=0,<0.30.0` | APPLICABLE | Consistent under the frozen SemVer prerelease-inclusive interval policy |
| 11 | `12554056ea1d90aff52a` | PyPI `jinja2@3.1.5` | `GHSA-q2x7-8rv6-6q7h` | `>=0,<3.1.5` | INAPPLICABLE | Consistent: exactly the exclusive fixed boundary |
| 12 | `b022fd520cc082790a23` | PyPI `pymongo@0.1pre` | `GHSA-98qm-wvgf-w4cf` | `>=3.9.0,<4.18.3` | INAPPLICABLE | Consistent: below the inclusive lower bound |
| 13 | `9697c302b3873316261f` | npm `prismjs@1.29.0` | `GHSA-x7hr-w5r2-h6wg` | `>=0,<1.30.0` | APPLICABLE | Consistent: inside the affected interval |
| 14 | `2c18cefd202bb5bea6a5` | PyPI `setuptools@0.7.2` | `GHSA-27x4-j476-jp5f` | `>=0,<0.7` | INAPPLICABLE | Consistent: above the exclusive upper bound |

**Result:** all 14 packet labels are internally consistent with the interval strings and the frozen Phase5BO comparison policy on the information inspected. This does not independently authenticate the external advisory/registry snapshot bytes; those source pins and version-existence checks are recorded by the existing packet/CI, not re-fetched and re-hashed in this review.

## Required wording clarification before owner review

Phase5BO's frozen npm reference resolver explicitly uses `semver@7.8.6` with `semver.satisfies(version, range, {includePrerelease:true})`. The upstream `node-semver` documentation says prerelease versions are excluded from range matching by default unless the option is enabled: [node-semver prerelease tags](https://github.com/npm/node-semver#prerelease-tags).

Therefore pairs 4, 5 and 10 are correct under the frozen FALSUM/OSV prerelease-inclusive interval policy, but the generated answer phrase **“under strict npm SemVer”** is ambiguous if read as default npm range matching. Before any owner approval, make the policy explicit in those answer texts (for example, “under the pinned OSV SemVer interval policy, with prereleases included as specified by the frozen Phase5BO protocol”). Keep the existing packet unchanged as historical V2; any revised packet must be a separately versioned candidate with its own reproducible generation and quality checks.

Pair 6 correctly prompts for PEP 440 handling of the legacy `0.6c11` spelling. The packet's PEP 440 resolver explicitly evaluates prereleases (`prereleases=True`); preserve that disclosure if the answer wording is revised.

## Quality and provenance boundary

- The packet records all 14 pair-level quality checks as true and `quality_gate_passed=true`; the heuristic shortcut audit's maximum simple baseline is 0.5714. This is a dataset-construction check, not a model-quality score or human AppSec gold.
- All answers are generated. The packet itself says candidate pairs are not human-adjudicated, not network-eligible, not uploaded, and not maintainer-accepted.
- The packet does not establish source-code reachability, exploitability, runtime safety, or whole-project security. The decisions are bounded to package/version applicability for one advisory.
- Do not change `source_kind: generated` to `attested`, do not claim eligible/admitted/accepted, and do not sign or upload without the owner's explicit approval and actual node readback.

## Recommended disposition

Retain V2 unchanged as historical evidence. Record this AI review as a pre-review only. Resolve the prerelease wording in a separately versioned candidate if desired, then have the owner inspect all 14 prompts and both answers, verify source citations, and decide whether to authorize any single upload. No upload, signature, wallet action, or `/submit` was performed.