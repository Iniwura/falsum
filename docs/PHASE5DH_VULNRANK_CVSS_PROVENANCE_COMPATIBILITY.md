# Phase5DH — VulnRank CVSS provenance compatibility reproduction

**Result:** one source-bound code path in a public implementation of VULNERABILITY_TRIAGE_GENERAL projects a secondary/CNA CVSS score into the numeric cvss_base_score field while also returning cvss_is_nvd_primary=false.

This is a compatibility observation, not an accuracy benchmark, not an actual HTTP response, and not evidence that the implementation is registered or routed by Telegraph.

## Frozen identities

The protocol was committed before the reproduction code:

- FALSUM base: 61851676e1559ecf162724a0521b15ca0d531ff3
- Public implementation: [Sujal-das-00/vulnrank](https://github.com/Sujal-das-00/vulnrank), pinned at [eca43a1e4e260cd4a4bbb985b7606caaf97f6848](https://github.com/Sujal-das-00/vulnrank/commit/eca43a1e4e260cd4a4bbb985b7606caaf97f6848)
- Pinned files: [NVD parser](https://github.com/Sujal-das-00/vulnrank/blob/eca43a1e4e260cd4a4bbb985b7606caaf97f6848/app/sources/nvd.py), [triage mapping](https://github.com/Sujal-das-00/vulnrank/blob/eca43a1e4e260cd4a4bbb985b7606caaf97f6848/app/triage.py), [Telegraph adapter](https://github.com/Sujal-das-00/vulnrank/blob/eca43a1e4e260cd4a4bbb985b7606caaf97f6848/app/protocol/adapter.py), [manifest](https://github.com/Sujal-das-00/vulnrank/blob/eca43a1e4e260cd4a4bbb985b7606caaf97f6848/telegraph/vulnrank-fixed.yaml), and [README](https://github.com/Sujal-das-00/vulnrank/blob/eca43a1e4e260cd4a4bbb985b7606caaf97f6848/README.md). The workflow verifies the Git blob SHA-1 of every pinned file before executing the functions.
- Source case: [Phase5DG NVD/CISA source audit](https://github.com/Iniwura/falsum/actions/runs/46243692539), [sanitized artifact](https://github.com/Iniwura/falsum/actions/runs/46243692539/artifacts/15302544801), artifact ZIP SHA-256 2f2bcc7c997f646ffdd32f9fde27063fab7d4202568120651c8f7278f2ce529e, report JSON SHA-256 393b3090c660840ebdc80720429430b6a4782a5bb4db37892786a1a2a3b5ab56.
- CVE source identity: [CVE-2026-123158](https://nvd.nist.gov/vuln/detail/CVE-2026-123158), CVE List commit 1ce249afb15c70b9c583c447e65a4d371b5fbdec, record blob 8ca3970787e1f639030ce1329c2d7b6a05bd8001. The NVD response digest recorded by Phase5DG is 3c6d223a5ec2b1beee084b6f9a90c558ba88d6b4b3cb39bc49ffa4a7681b3bf0.
- The source audit recorded zero NVD primary v3.1 metrics and one secondary metric: score 8.1, source cve@mitre.org, type Secondary. CISA KEV membership is recorded separately; it is not CVSS.

The protocol explicitly labels the test input as a **minimal reconstructed NVD API response**. The Phase5DG workflow deliberately retained response digests and extracted metric metadata, not raw NVD response bodies. No raw response is claimed.

## Reproduced code path

1. The pinned parse_nvd preserves the metric's type and source.
2. The pinned select_cvss first prefers a Primary metric, then falls back to any v3.1 or v3.0 metric and marks that fallback authoritative=false.
3. The pinned TriageService._assess stores the selected fallback's numeric value in signals.cvss.score.
4. The pinned to_telegraph_answer assigns signals.cvss.score to cvss_base_score without requiring authoritative == true. It separately emits cvss_is_nvd_primary=false.

The test executes the pinned upstream parse_nvd, select_cvss, and to_telegraph_answer function bodies after verifying their source blobs. It checks the intermediate triage assignments in the pinned _assess source. Expected output for this one case:

| Field | Reproduced value |
|---|---|
| Selected score | 8.1 |
| Selected source/type | cve@mitre.org / Secondary |
| Authoritative | false |
| Telegraph-facing cvss_base_score | 8.1 |
| Additional cvss_is_nvd_primary | false |

The provider README and manifest describe cvss_base_score as NVD primary CVSS v3.1. The manifest's VULNERABILITY_TRIAGE_GENERAL mapping maps cvss_base_score; the extra boolean is not part of that mapping. The official live Intent readback likewise exposes cve_id → cvss_base_score only: [Phase5DF exact-head readback](https://github.com/Iniwura/falsum/actions/runs/46236376524). The published [Intent catalogue](https://github.com/telegraphprotocol/bounties/blob/d0789fe004372341bf53121e9468ee66bd8bd0b2/docs/INTENTS.md) describes the broader triage family as considering CVSS, active exploitation and asset criticality, but that is not the same as the live one-field child contract.

## Compatibility question

There are two defensible product choices, but the manifest and implementation should agree:

1. **Strict field:** keep provisional CVSS for internal ranking and explanatory fields, but return cvss_base_score=null unless the selected score is an NVD primary v3.1 score.
2. **Provisional field:** explicitly document that cvss_base_score may be secondary/CNA or CVEDB fallback, and ensure the evaluator/consumer can see and honor provenance. The current intent mapping only selects the numeric field, so an additive boolean may not be considered by the node's scoring adapter.

This report does not assume which choice the developer intends. The next useful step is a maintainer clarification or an independent response replay.

## What this does not establish

- No request was sent to vulnrank.onrender.com.
- No Telegraph /ask, x402, paid inference, provider purchase, wallet, signature, transaction, or external write occurred.
- The VulnRank README says it has not yet been exercised against the live Telegraph node; registration and active routing remain unverified.
- This is one reconstructed source case. Although the separate 15-case Phase5DG cohort contained ten cases with alternative CVSS but no NVD primary, this reproduction does not claim ten provider outputs or a rate.
- There is no provider-response corpus, independent reviewer, external adoption, ranking-use evidence, or accuracy estimate.

## Reproduction

The scoped workflow clones the public VulnRank repository at the frozen commit, verifies all five source blob identities, then runs:

~~~bash
VULNRANK_REPO=/path/to/vulnrank PYTHONPATH=src \
  python -m unittest discover -s tests -p 'test_phase5dh_vulnrank_compatibility.py' -v

VULNRANK_REPO=/path/to/vulnrank PYTHONPATH=src \
  python -m falsum.phase5dh_vulnrank_compatibility \
  --protocol data/phase5dh-vulnrank-cvss-provenance-protocol.json \
  --repository /path/to/vulnrank \
  --output /tmp/phase5dh-vulnrank-compatibility.json
~~~

The result is a sanitized aggregate JSON artifact. It contains no raw CVE description, raw NVD response, user identity, or endpoint response.
