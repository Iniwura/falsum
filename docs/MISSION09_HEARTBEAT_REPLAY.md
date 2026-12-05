# Mission 09 live heartbeat replay
Read the [frozen contract](MISSION09_HEARTBEAT_CONTRACT.md). The live-preparation command performs public Intent/schema/provider reads, freezes an independent OSV reference, and submits the exact task once without payment headers to obtain an unpaid HTTP 402 quote. It then feeds an independent-reference projection into the existing finite heartbeat. The projection is not a Telegraph response. Raw response/quote/reference bytes stay in a private owner-controlled capture directory; only sanitized hashes and bounded findings are publishable.

For the post-cutoff owner-local replay used in PR #271:

```sh
PYTHONPATH=src python -m falsum.mission09_live_heartbeat \
  --out work/mission09-live-capture-20261205 \
  --budget-micro 0 --ttl-seconds 300
```

The selected distinct task was `SECURITY_REVIEW_GENERAL` for `RubyGems:rack@3.2.5`. The replay checked the live canonical active Intent and exact `target: string` request schema, four response fields, and the provider endpoint. It froze the current OSV response for the exact package/version and obtained a Base Sepolia exact x402 quote at `10000` micro-TEST_USDC. The heartbeat ran three ticks at ages 1, 2 and 3 seconds; the first evaluated once and the next two reused persistent state, while every row returned `HOLD_INSUFFICIENT_BUDGET`, `payment_authorized=false`, and `new_paid_request=false`. A second SQLite connection supplied the restart proof. The existing corrected paid-capture implementation and its single-payment/concurrent-submission regression suite were tested separately; no wallet or paid path was invoked.

The committed sanitized replay is [MISSION09 live preparation result](MISSION09_LIVE_PREPARATION_RESULT_2026-12-05.md) and [machine-readable evidence](../evidence/mission09-live-preparation-2026-12-05.json). The live quote is an owner approval boundary, not authorization. The paid-path adapter and evaluator are documented in [MISSION09 paid preparation](MISSION09_PAID_PREPARATION_RESULT_2026-12-05.md). If a later payment is explicitly authorized, use Rabby only and let the adapter claim persistent procurement before the shared capture boundary; do not retry or purchase this task from the unpaid replay.

The original constructed-only example remains valid below for CI and offline regression:
```sh
PYTHONPATH=src python -m unittest discover -s tests -p 'test_mission09_heartbeat.py' -v
PYTHONPATH=src python -m falsum.mission09_heartbeat --manifest /private/manifest.json --packet /private/packet.json --state /private/state.db --cycles 3 --interval 1
```

The paid path is exercised without a wallet by:

```text
node --test scripts/test-mission09-live-paid-capture.mjs scripts/test-mission14-live-paid-capture.mjs
```

That test uses the exact Mission 09 request, a mocked Base Sepolia payment,
the dependency-security evaluator and two separate server/process attempts.
The second attempt is refused by the persistent procurement claim. It does
not make a live payment or execute the Mission 14 CVE request.
Manifest exact keys: task_id (ASCII letters/digits/underscore/hyphen, 1–64); packet_sha256 (lowercase hex); captured_at_epoch (operator-declared UTC seconds); ttl_seconds (1–86400); budget_micro and quote_micro (illustrative integer TEST_USDC, quote positive); purchase_state NOT_ATTEMPTED, FAILED, UNKNOWN or SETTLED_REPORTED. All are trusted operator assertions, not authenticated settlement or freshness. Run one more cycle with same state for restart control. Check decision, not process exit status. Stale, future, tampered, failed or unknown evidence holds. All results deny external effects. This cannot execute or prevent a real external purchase; it never calls a payment client and suppresses duplicate local review. Trusted local state is not tamper-proof. No background deployment, third-party adoption, fresh paid milestone or competition eligibility established. Full live procurement requires verified canonical Intent/provider and owner-approved quote, actual writer preflight and separate receipt/cost/latency proof. No exposed signer reuse.
