# Phase5DI — NVD raw-response envelope diagnostic

**Status:** diagnostic protocol frozen; exact NVD observations pending. This is a separate diagnostic branch and does not modify Phase5DI v1 or PR #184.

## Question

Phase5DI v1 failed closed on its first NVD response. The expected raw-body SHA-256 from Phase5DG was:

\`ff6aefe0fe857dab805495f9dff1633476c70ca66960a81cf299ad42638a3ca3\`

Phase5DI's re-fetch produced:

\`3e2a6729af62e992bd1e40c76a57f11bc1b2eba5860f2e7e4c94d70e6a5cddf3\`

The Phase5DG artifact was downloaded and inspected. Its ZIP SHA-256 matches the frozen protocol, and the archive contains one aggregate JSON report only. That report retains the NVD raw-body hash and selected parsed metadata, but no raw NVD response body, response headers or top-level NVD timestamp. The exact original raw response bytes therefore cannot be reconstructed from the saved artifact.

## Source-code comparison

The pinned Phase5DG and Phase5DI implementations both:
1. issue an unauthenticated GET to NVD's CVE API with \`Accept: application/json\`;
2. call \`urllib.request.urlopen(...).read()\` to obtain the response body bytes;
3. calculate SHA-256 over those bytes before parsing JSON.

HTTP response headers are not included in the digest. The User-Agent differs:
- Phase5DG: \`FALSUM-Phase5DG/1.0 (+https://github.com/Iniwura/falsum)\`
- Phase5DI: \`FALSUM-Phase5DI/1.0 (+https://github.com/Iniwura/falsum)\`

A volatile top-level NVD \`timestamp\` is a plausible explanation, but it is not assumed to be the cause. The diagnostic must observe it.

## Frozen diagnostic method

The protocol is \`data/phase5di-nvd-response-envelope-diagnostic-protocol.json\`. It was committed before this diagnostic implementation.

For only \`CVE-2026-136716\`, the workflow performs four sequential unauthenticated GET requests:
1. Phase5DG User-Agent.
2. Phase5DI User-Agent.
3. Phase5DG User-Agent.
4. Phase5DI User-Agent.

Requests are separated by at least 6.2 seconds. No API key is used. No retries are made; a failed request is recorded and stops the sequence.

For each successful response, the report retains:
- HTTP status and selected response headers;
- response-body byte length and raw-body SHA-256;
- NVD top-level \`timestamp\`;
- SHA-256 of the full parsed JSON object after removing only the top-level \`timestamp\` and canonicalizing JSON key order/whitespace;
- a narrow CVE projection: CVE ID, publication/modified timestamps, vulnerability status and all CVSS v3.1 metric source/type/score/vector/severity fields;
- field-by-field comparison of that projection with the Phase5DG aggregate metadata.

No raw response body or CVE description is written to disk or uploaded. The full canonical payload is hashed in memory; only its digest is retained.

## Interpretation rules

- If raw hashes differ but canonical full-payload hashes match after removing only the top-level timestamp, the parsed JSON payloads are identical apart from that timestamp. Remaining raw-byte differences may include whitespace or object-key serialization order.
- If canonical hashes differ but the saved CVE fields still match, some other response content changed; this does not establish a CVSS metric change.
- If the CVE metadata or CVSS v3.1 metrics differ from Phase5DG's retained values, record source/content drift for those fields.
- Four observations cannot prove a universal NVD API serialization contract or establish causation from User-Agent variation.

**Important:** even if the diagnostic identifies a likely volatile envelope field, it does not recover the original raw bytes. The Phase5DI v1 exact raw-body replay remains unreproducible from the retained Phase5DG artifact. Do not alter v1 hashes, substitute today's bytes into v1, or claim the original 15-case replay passed.

## Next gate

Only after reviewing the diagnostic may a separately versioned Phase5DI v2 protocol be considered. It must preserve v1's failed result, distinguish immutable CVE List records from mutable NVD API snapshots, freeze a new cohort/source observation before candidate execution, and define a defensible content identity. The v2 replay must not be described as reproducing the original Phase5DG raw response bodies.

No VulnRank code is executed in this diagnostic. No provider endpoint, Telegraph \`/ask\`, paid inference, wallet, signature, transaction, external issue or external write is used. No score increase is claimed.
