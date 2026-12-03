# Mission #33 — Security Operations Intelligence (bounded first slice)

This additive SOC consumer leaves the frozen FALSUM evaluator unchanged. It does not establish organizer acceptance or customer adoption.

## Workflow

Operator-owned inventory and alert snapshots -> exact asset/alert correlation -> FALSUM pinned advisory evaluation -> scoped comparison with supplied Telegraph SECURITY_REVIEW_GENERAL response -> analyst action queue -> optional Hunyuan prioritization within fixed severity bands.

- Vulnerability alerts: match exact ecosystem/package to installed inventory, evaluate each exact version using the existing authenticated three-advisory Phase 5AG roster (or the pinned Anchor blob when supplied). Output source URL/blob, affected asset candidates, uncertainty and patch-review recommendation. A fixed version is not general security clearance; the roster is historical, not a current feed.
- Suspicious-domain alerts: exact match to operator-supplied dated indicators and asset domain records. No malicious-domain verdict or independent threat-feed authentication.
- Infrastructure incidents: correlate service IDs with inventory and two distinct recent 5xx observations; recommend investigation/escalation, never assert root cause.
- Telegraph: consume a supplied report envelope, check exact intent/target, field shape and scoped contradictions. This consumer does not authenticate the purchase or approve free-form prose. For the previously verified historical Telegraph purchase, use the existing Mission #08 capture verifier separately.
- Hunyuan: optional single API request using Tencent's documented OpenAI-compatible endpoints. Only redacted queue indices, decision codes, priorities and candidate counts are sent. The model can reorder within a priority band, not change evidence or recommend new actions. No automatic responses, security clearance or payments. No key is included. API integration not yet verified live; test uses a mock response.

## Reproduce

```sh
python -m pip install -e .
python -m unittest discover -s tests -p test_mission33_soc.py -v
python -m falsum.mission33_soc --snapshot /path/to/snapshot.json
python -m falsum.mission33_soc --snapshot /path/to/snapshot.json --watch 3 --interval 60
```

The snapshot must be atomically refreshed by an operator-owned collector; each poll reads it again and prints a JSON line. Stale/malformed snapshots HOLD. The monitor does not itself fetch SIEM feeds, scan domains or discover infrastructure. Generate a runnable fresh constructed sample with `python -m falsum.mission33_demo --out /tmp/mission33-demo.json`. Then point the SOC CLI at that file. `test_mission33_monitor.py` exercises actual two-cycle CLI polling and replaces the snapshot atomically with a patched version; no actual system is modified. The fixture is constructed, not an enterprise incident or live customer.

Optional model invocation (configure HUNYUAN_API_KEY in your local environment, not the repository; verify the model ID in your Tencent console first):

```sh
python -m falsum.mission33_soc --snapshot /path/to/snapshot.json --hunyuan --region international --model hy3-preview
```

The legacy Hunyuan endpoint can be selected with --region legacy and --model hunyuan-turbos-latest. A model call can incur charges and is never automatically repeated. References: https://cloud.tencent.com/document/product/1729/111007 and https://cloud.tencent.com.cn/document/product/1823/130078.

For Anchor alerts, pass the original advisory file using --anchor-advisory; the existing Phase 5BB source-bound validator checks its pinned Git blob, and a missing source is HOLD. Keep production snapshots and raw responses local. No sensitive data should enter the repository or CI artifacts.

## Status and external gates

This is a bounded constructed SOC workflow using real frozen advisory source bytes, not a new accuracy benchmark. Live Hunyuan call, live SIEM/threat-feed integration, fresh Telegraph purchase/source custody in this workflow, independently sourced incident telemetry, sustained monitoring and external customer usage remain unverified. Do not claim Mission #33 completed until live requirements are actually demonstrated. Mission #08 evidence is separately documented at https://github.com/Iniwura/falsum/issues/113#issuecomment-7389671856.

## Historical Telegraph integration reproduction

On the owner's machine, use the original Mission #08 capture directory and previously authenticated replay advisory bytes. Generate a new local demo with `python -m falsum.mission33_demo --out /tmp/mission33-historical.json --historical-response /path/to/original/response.json`. Run `python -m falsum.mission33_soc --snapshot /tmp/mission33-historical.json --anchor-advisory /path/to/replay/reviewed-advisory.json`. The actual historical response is supplied as untrusted input, its hash is retained, and the synthetic inventory is explicitly labeled. It is not a fresh paid response. A separate Mission #08 source/custody replay is required for authentication claims. Add `--hunyuan` only with configured owner credentials and explicit consent to the model call.
