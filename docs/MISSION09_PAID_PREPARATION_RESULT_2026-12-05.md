# Mission 09 — paid-path integration preparation

Prepared from `db10a4b` for the distinct task `SECURITY_REVIEW_GENERAL` / `RubyGems:rack@3.2.5`. This is a mocked execution result and an owner-approval boundary; it is not a live paid result.

The exact request is:

```json
{"intent":"SECURITY_REVIEW_GENERAL","params":{"target":"RubyGems:rack@3.2.5"}}
```

The adapter [`scripts/mission09-live-paid-capture.mjs`](../scripts/mission09-live-paid-capture.mjs) delegates boundary capture and the synchronous `postPaidOnce` guard to the corrected shared implementation. It accepts only the quoted exact offer on Base Sepolia (`eip155:84532`), the quoted USDC asset and payee, `10000` micro-TEST_USDC, and a timeout no greater than 60 seconds. The only permitted wallet label is Rabby. The default owner gate returns `READY_FOR_OWNER_APPROVAL` and creates no payment header, signature, wallet access or paid request.

Before the shared boundary sends its first upstream paid POST, the adapter calls the heartbeat’s SQLite-backed procurement claim. The claim validates the packet digest, future/stale freshness, `NOT_ATTEMPTED` purchase state, quote cap and budget, then atomically inserts a durable `(task_id, packet_sha256)` row. A second server/process sees `DUPLICATE_PURCHASE_PREVENTED`; it cannot automatically retry an unknown or failed payment state.

The evaluator [`src/falsum/mission09_dependency_evaluator.py`](../src/falsum/mission09_dependency_evaluator.py) checks the live response shape and independently evaluates bounded OSV ranges for `RubyGems:rack@3.2.5`. It identifies exact-version applicability where the range syntax is supported, marks unsupported or ambiguous ranges as unknown, and preserves `current_feed_completeness: false`. It never grants security clearance or automatic action authority, and it does not treat OSV as a Telegraph answer.

Against the retained 22-advisory OSV bytes, the evaluator classified 21 advisories as applicable to the exact version and 1 as `UNKNOWN_SOURCE` because its applicability could not be established under the bounded rules. That result is a review flag, not a complete vulnerability count and not a clearance.

Focused verification passed:

- 17 Mission 09 Python tests, including fresh/stale/future checks, persistent claim/restart duplicate prevention, budget holds, exact-version OSV applicability and incomplete/invalid response holds.
- 10 Node tests: 3 Mission 09 mocked paid-path tests plus 7 shared capture-boundary/single-payment regressions.
- The mocked paid path captured the raw response boundary before evaluation, verified a mocked Base Sepolia settlement, evaluated the dependency response, and made exactly one mocked upstream paid POST.

No payment was made, no wallet was accessed, no Mission 14 CVE request was executed, and no owner approval has been requested or received. The result is ready for a later explicit owner decision only.
