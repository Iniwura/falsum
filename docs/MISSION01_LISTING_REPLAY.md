# Mission 01 listing preflight reproduction
Read [contract](MISSION01_LISTING_CONTRACT.md). This is a listing dependency-risk preflight only. It accepts a small exact JSON declaration on stdin; example fixture generation in CI uses synthetic public keys and a historically reviewed Anchor advisory. It does not query Solana accounts, authenticate deployment inventory or screen treasury/sanctions. A valid base58 address is syntax, not existence or ownership. Do not present synthetic inputs as real tokens.
```sh
PYTHONPATH=src python -m unittest discover -s tests -p 'test_mission01_listing_preflight.py' -v
PYTHONPATH=src python -m falsum.mission01_listing_preflight < operator-declared-case.json
```
Exact keys: network (solana-mainnet), candidate_contract and treasury_wallet (distinct canonical base58 32-byte keys), ecosystem (crates.io), package (anchor-lang), declared_version (exact supported version), reference (GHSA-c6rc-8jpp-2fgc or CVE-2026-45137). Operator declares dependencies, not authenticated deployed inventory. Pinned source checks use existing Mission 14 source verifier. Affected declaration => REJECT_DECLARED_DEPENDENCY_PRECHECK; outside interval or unresolved evidence => REVIEW, never LIST. All outputs deny listing, payment and automatic action. The deterministic canonical memo SHA256 enables comparison against an independently preserved digest; not a signature or external timestamp. No new charges, full cost unknown, past Anchor purchases not attributed to token. Full mission requires actual listing-specific intelligence, source verification, coverage, receipt, costs/latency, failure case and useful workflow. Current live provider discovery inaccessible; no new purchase or official completion.

## Live preparation replay

Run the constructed and mocked path:

```sh
PYTHONPATH=src python -m unittest discover -s tests -p 'test_mission01*.py' -v
node --test scripts/test-mission01-live-paid-capture.mjs
```

For a new owner-local read-only capture, use a fresh output directory:

```sh
PYTHONPATH=src python -m falsum.mission01_live_listing --out work/mission01-live-preparation-<utc>
```

The command reads public Intent/provider metadata, Solana RPC reference data
and one unpaid quote. It writes an exclusive preparation inventory and a
canonical memo. It does not access a wallet, create a payment header or make a
paid POST. The published sanitized result is
`docs/MISSION01_LIVE_PREPARATION_RESULT_2026-12-05.md` and
`evidence/mission01-live-preparation-2026-12-05.json`.
