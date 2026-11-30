# Phase5DU — Touchstone provenance and authority audit

**Status:** complete as a source-pinned audit; raw corpus reuse is blocked.

## Result

Touchstone commit `94dbc979fdaedf7ad44d651fa52881832840166a` is publicly readable and declares an MIT repository license. The audit authenticates the exact README, license, vulnerability labeler, aggregate report, raw-answer-log identity and eleven cached NVD records by Git blob SHA-1.

The published label file contains 238 records. The `VULNERABILITY_TRIAGE_GENERAL` slice contains 30 records over 11 CVE parameter groups: 16 labelled `correct` and 14 labelled `empty`. This is a bounded public observation, not a blind holdout or independent AppSec gold.

The exact-head workflow is [phase5du-touchstone-provenance.yml](../.github/workflows/phase5du-touchstone-provenance.yml). It uploads only an aggregate audit report; it does not upload raw answers, source snapshots or response bodies.

## Data-use gate

The MIT license covers the Touchstone repository, but the audited repository does not separately grant redistribution rights for third-party miner answer payloads, receipts or response bodies in `results/reality_answers.jsonl`. FALSUM therefore does not copy or redistribute those records. The current allowed use is limited to public commit/blob authentication and aggregate provenance citation. Any raw-response benchmark requires explicit permission and a new frozen protocol.

The published logs show testnet activity and the README describes receipts, but this audit does not independently attest to provider identity, request/response integrity, hidden evaluation overlap, active-snapshot membership or Telegraph ranking use. Those claims remain outside FALSUM's evidence boundary.

## CVSS authority finding

Touchstone's `bench/reality.py` defines `nvd_scores()` by collecting every `cvssMetricV3*` family and every `baseScore`, without filtering on the metric `source` or `type`. Its `check_vuln()` accepts an answer when it matches any of those values. The README describes the reference as “NVD or the CNA's,” which is a different contract from an NVD-primary score.

In the eleven cached NVD records:

- 9 have an NVD-primary CVSS v3.1 metric.
- 2 have no NVD-primary v3.1 metric: `CVE-2020-1472` and `CVE-2021-26855`.
- all 11 include secondary v3 metrics.
- 4 cases require explicit authority handling: `CVE-2020-1472` and `CVE-2021-26855` have no NVD-primary v3.1 metric, while `CVE-2023-22515` and `CVE-2023-4966` contain a primary/secondary score disagreement.
- for example, `CVE-2023-4966` has NVD-primary v3.1 score 7.5 and a secondary vendor score 9.4; accepting either would change a strict NVD-primary label.

NVD's own documentation distinguishes NVD enrichment from CNA-provided information and explains that scores can differ between NVD and vendors or other parties. [NVD CVE API documentation](https://nvd.nist.gov/developers/vulnerabilities) and [NVD's CVE FAQ](https://nvd.nist.gov/general/FAQ-Sections/CVE-FAQs) support keeping the authority/source/type fields explicit.

## FALSUM decision

This phase remains **audit-only**:

- do not score `SECURITY_REVIEW_GENERAL` with Touchstone's vulnerability-triage labels;
- do not call 238 records a blind holdout, human AppSec gold set or independently reproduced provider corpus;
- do not collapse NVD-primary, NVD-secondary and CNA/vendor metrics into one truth value;
- preserve the exact Touchstone commit and all source hashes before any future authority-split experiment.

The internal score remains **78/100**. No accuracy, error-rate, adoption, ranking, material-acceptance or official-score claim is assigned.

## Reproduction

```bash
git clone https://github.com/Iniwura/falsum.git
cd falsum
# Set FALSUM_COMMIT to the reviewed PR head SHA before running.
git checkout --detach "${FALSUM_COMMIT:?set reviewed FALSUM commit}"
git init /tmp/touchstone
git -C /tmp/touchstone remote add origin https://github.com/miracle352/touchstone.git
git -C /tmp/touchstone fetch --depth 1 origin 94dbc979fdaedf7ad44d651fa52881832840166a
git -C /tmp/touchstone checkout --detach FETCH_HEAD
test "$(git -C /tmp/touchstone rev-parse HEAD)" = "94dbc979fdaedf7ad44d651fa52881832840166a"

python scripts/phase5du_touchstone_provenance_audit.py \
  --repo /tmp/touchstone \
  --out /tmp/phase5du-touchstone-report.json
python -m unittest discover -s tests -p 'test_phase5du_touchstone_provenance.py' -v
```

The report contains hashes, counts and authority-split aggregates only. It does not contain raw provider answers.

## Post-review hardening (30 November)

The original source, hashes, cohort, observed counts and decision are unchanged. The amended runner fetches the immutable commit rather than mutable main, verifies the declared license bytes, checks CVE identity, validates CVSS family/version and separates other primary metrics from secondary metrics. Report schema v2 retains per-metric source, type and version (no raw answers). The two historical disagreement cases include one cross-version comparison; they are not both same-version authority disagreements. Regression tests cover malformed metrics, wrong version, non-NVD or v3.0 primary, CVE identity and changed license bytes. New exact-head CI is required; the earlier green run `46383113941` remains historical evidence for the previous head, not the amended code.
