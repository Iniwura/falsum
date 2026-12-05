# Mission 14 paid-capture fix — 2026-12-04

The shared paid-capture implementation now treats the paid response as a write barrier. After the upstream paid response body is received, it immediately persists:

1. the original response body as `response.json`;
2. the allowlisted response headers, including `payment-response` and `x-telegraph-receipt`, as `response-headers.json`;
3. the HTTP status as `status.txt`; and
4. a monotonic `process.hrtime.bigint` request-latency record as `latency.json`.

Only after those writes succeed may the handler parse the body, decode receipt headers, read the public signal or chain RPC, or evaluate the result. If a boundary write fails, the handler stops and the single attempt remains closed to retries.

The writer also preserves existing `request.json`, `quote-headers.json` and `quote.json` only when their bytes are identical to the current request/quote. It never overwrites them.

## Regression result

The actual local HTTP handler path was exercised with mocked paid responses. Six tests passed and zero failed:

- existing quote files, with boundary visible before evaluation;
- shared final writer with existing request/quote files;
- malformed paid response;
- response-boundary disk-write failure;
- downstream RPC failure; and
- duplicate submission after the first attempt.

Each failure case preserved the boundary artifacts already written, stopped before the next unsafe stage, and performed no second paid POST. The tests used mocked payments only; no provider, wallet, signer, payment, CI run or evaluator was touched.

Mission #14 remains `HOLD_CAPTURE_INCOMPLETE`. This fix does not reconstruct the missing original paid headers or client latency and does not authorize a replacement purchase.

Machine-readable result: [mission14-paid-capture-regression-2026-12-04.json](../evidence/mission14-paid-capture-regression-2026-12-04.json).
