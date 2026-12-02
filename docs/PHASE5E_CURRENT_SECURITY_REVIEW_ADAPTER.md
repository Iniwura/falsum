# Current SECURITY_REVIEW adapter route

This is the first current-protocol adapter path. It is separate from the
historical ModernBERT/`lora-v1` experiments and from the unsubmitted Anjoman
candidate packet.

## Contract

The live node detail read on 29 November 2026 returned
`SECURITY_REVIEW_GENERAL` with child class `judgment`. That child-detail label
is not the package class used for family registration. Registration uses the
family prefix `SECURITY_REVIEW`.

The pinned official kit at
[`a2f02cd`](https://github.com/telegraphprotocol/telegraph-wasm-baseline/tree/a2f02cd52bff4e2969d5db01658806a2daa22cf5)
resolves package class from the compiled family catalog. Its
`pkg/adapterbuild/class.go` resolves the supplied intent, then retries after
trimming the `_GENERAL` suffix. Its
`pkg/scoring/catalog/compiled_class.go` lists `SECURITY_REVIEW` in
`compiledHybrid`. Therefore both `SECURITY_REVIEW` and
`SECURITY_REVIEW_GENERAL` resolve to package class `hybrid`.

The earlier export used `--class judgment`; the official `adapterbuild`
rejected that package with `class_mismatch: class judgment, intent needs
hybrid`. This is a local export-class misconfiguration, not evidence of
node/kit classification drift. The pinned source identities and exact resolver
rule are recorded in the protocol. No active family champion was observed in
the prior read; this does not imply FALSUM is registered.

The required foundation is MiniCheck-DeBERTa-v3-Large at 512 tokens. The
current kit is pinned in
[`data/phase5e-current-adapter-protocol.json`](../data/phase5e-current-adapter-protocol.json).
The official build, export, score and executor contract is documented in the
[Telegraph participant kit](https://github.com/telegraphprotocol/telegraph-wasm-baseline/tree/a2f02cd52bff4e2969d5db01658806a2daa22cf5).

## Reproducible source-bound corpus

The builder reads the immutable RealVuln manifest and selected ground-truth
files at commit
[`d376b96`](https://github.com/kolega-ai/Real-Vuln-Benchmark/tree/d376b96b64337de19e01e17a51ddb2f54814f432).
It requires human-authored repositories, `manual_review` findings, matching
source commits, and repository-disjoint train/validation/holdout splits.

```text
PYTHONPATH=src python scripts/phase5e_build_realvuln_adapter_data.py \
  --out-dir .phase5e-realvuln-data

PYTHONPATH=src python scripts/phase5e_evaluate_claim_actions.py \
  --data-dir .phase5e-realvuln-data
```

The default output is a 74-row corpus across ten human-authored repositories,
split 57/9/8 by repository. The trainer consumes only the three answer files;
independent labels are retained in separate `reference_*.jsonl` ledgers.
Candidate answers are generated from source context by two strategies
(`dataflow` and `keyword_surface`) without reading `is_vulnerable`. The
external `manual_review` ledger then scores the actual claim status, category
and remediation action. Tied or identical candidates are discarded rather
than turned into preference signal.

The read-only claim/action audit is not an adapter score. It reports 75%
complete-quality accuracy (6/8 rows) for the source-dataflow candidate versus
50% for both always-issue and always-no-issue status controls; the lexical
candidate reports 0% complete quality. The eight holdout rows all come from
one held-out repository, so the repository-cluster count is one. They are not
eight independent repository clusters, and this small derived-answer audit is
not a provider benchmark or independent adjudication of answer wording. The
answer surfaces remain FALSUM-derived, not human-authored preferences, and
are not eligible Anjoman material.

## Current kit commands

Run on Linux x86_64 with Python 3.10+, Go 1.25.7+, a C compiler and enough
memory for the 435M-parameter foundation. From a checkout of the pinned kit:

```text
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
go build -o adapterbuild ./cmd/adapterbuild
go build -o adapterexec ./cmd/adapterexec
bash scripts/download-foundation.sh
python -m float_runtime.train_adapter \
  --intent SECURITY_REVIEW \
  --data ../falsum/.phase5e-realvuln-data/train.jsonl \
  --val-data ../falsum/.phase5e-realvuln-data/validation.jsonl \
  --test-data ../falsum/.phase5e-realvuln-data/holdout.jsonl \
  --out runs/SECURITY_REVIEW
python tools/minicheck/export_adapter.py \
  --peft runs/SECURITY_REVIEW/adapter \
  --manifest foundation/foundation.json \
  --class hybrid --intent SECURITY_REVIEW --max-tokens 512 \
  --out runs/SECURITY_REVIEW/SECURITY_REVIEW.safetensors
./adapterbuild lora \
  --intent SECURITY_REVIEW \
  --package runs/SECURITY_REVIEW/SECURITY_REVIEW.safetensors \
  --foundation foundation/foundation.json --score \
  --engine foundation/foundation_engine.wasm \
  --engine-hash 7927d9c857e575ac21b3f2a7b6d5b2fa0d1af8f2c8dd68ef75078ff56ef9a5e8
```

The corrected structured-claim training run passed the official dataset gate
but failed the official held-out adapter gate at 0.1250 (1/8), so it is a
negative adapter result, not a registration candidate. The class-resolution
correction does not change that model-quality failure. The prior local
safetensors package was exported with the wrong `judgment` class and is not
available in the repository or current hosted artifacts. No corrected
`hybrid` package has been rebuilt, checked or scored in this run. The earlier
label-derived run is preserved separately and is not silently reused.

There is no demonstrated node/kit class drift. The correct family package
class is `hybrid`, and the export command above now uses that class. The
pinned official resolver contract is covered by a new hosted test that runs
the actual kit code at its exact commit for both
`SECURITY_REVIEW` and `SECURITY_REVIEW_GENERAL`. That test verifies class
resolution only; it does not substitute for rebuilding the real package.

After regenerating the package from the existing checkpoint with
`--class hybrid`, run `adapterbuild` against the registered family prefix,
then test `adapterexec` with a batch request that echoes the foundation,
adapter and tokenizer identities. The official held-out quality gate remains
failed at 1/8, so registration remains blocked even if structural validation
passes.

## Registration requirements (not performed)

Only after a corrected package passes the official build, full-model score
and executor checks would the official route be
`registerWasm(bytes32 wasmHash, string wasmUrl, string intent,
address feeAddress, string wasmRunnableUrl)` on the Evaluator registration
contract. `intent` is the family prefix `SECURITY_REVIEW`, not the child
`SECURITY_REVIEW_GENERAL`; `wasmHash` is Keccak-256 of the exact served WASM
bytes. The package URL and runnable endpoint must be public HTTPS or IPFS, and
`feeAddress` must be non-zero. The documented testnet route uses the Sepolia
Diamond at
[`0x72a70e949362670Bf8bceAd24eFC5b8f950aa08b`](https://sepolia.etherscan.io/address/0x72a70e949362670Bf8bceAd24eFC5b8f950aa08b),
Sepolia RPC `https://ethereum-sepolia-rpc.publicnode.com`, and test USDC at
[`0xcc194e1a843B658526D0D5C431f670028582Ae17`](https://sepolia.etherscan.io/address/0xcc194e1a843B658526D0D5C431f670028582Ae17).
The bond is 5 USDC (`5000000` six-decimal units) plus gas; the alternative
relay path still requires the owner’s EIP-712 signature. None of these writes,
funding steps or signatures has been performed.

## Reviewer boundary

A reviewer can independently verify the source pins, provenance flags, split
disjointness and kit commands without a wallet or network write. A public
package and runnable endpoint would require a hosting decision. Registration
requires owner-controlled Sepolia signing, a 5 USDC testnet bond plus gas, and
is intentionally not performed here. Until those steps produce node evidence,
FALSUM remains `NOT_REGISTERED`; no ranking, adoption or eligibility claim is
made.
