# Phase5DS — official MiniCheck tokenizer integration replay

**Status: implementation committed; exact-head Actions result pending.** This is a read-only integration against the current official Telegraph adapter kit. It does not train or export an adapter.

## Why this replaces the stale ModernBERT reproduction

The public [bounties issue #223](https://github.com/telegraphprotocol/bounties/issues/223) and the corresponding older kit report [telegraph-wasm-baseline issue #8](https://github.com/telegraphprotocol/telegraph-wasm-baseline/issues/8) describe the ModernBERT workflow at kit commit `1ed063e2f0066cfaf0e124d66ec6a17b7a6121fd).

The current kit main is pinned here to `a2f02cd52bff4e2969d5db01658806a2daa22cf5`. Its README now states that it supports MiniCheck only and that ModernBERT / `lora-v1` checkpoints are incompatible. Its current trainer pins `lytang/MiniCheck-DeBERTa-v3-Large` revision `2f2d01a54fa022a7ffadb76260e1ea8bc88c82bb` and runs an explicit token-ID conformance gate before training.

This phase does not claim that historical issue #223 was closed or fixed upstream. It tests the currently documented workflow instead of duplicating a reproduction against an obsolete model path.

## Frozen sources

The pre-implementation protocol is [data/phase5ds-minicheck-tokenizer-protocol.json](../data/phase5ds-minicheck-tokenizer-protocol.json).

- Official kit: `telegraphprotocol/telegraph-wasm-baseline@a2f02cd52bff4e2969d5db01658806a2daa22cf5`.
- Trainer source blob: `dce5fadc86c7632d49590af3ef49d06d83312ca7`.
- Checked-in trainer vectors blob: `aef7fd44670cb004eea7084b65ea56cabbf410dc`.
- Official generator blob: `60a57f085b667e31ac862b4d37fb770946b39945`.
- Model: `lytang/MiniCheck-DeBERTa-v3-Large@2f2d01a54fa022a7ffadb76260e1ea8bc88c82bb`.
- Foundation release: `minicheck-deberta-v3-large-512-v1`.
- Transformers: `4.56.0`; maximum sequence length: 512.

The script verifies the exact commit and all frozen Git blob identities before downloading or executing anything.

## What the integration executes

1. Downloads only `foundation.json`, `tokenizer.json` and `SHA256SUMS` from the pinned public Foundation release. It verifies both downloaded file checksums and the manifest's `tokenizer_sha256`.
2. Loads the pinned base-model tokenizer using `AutoTokenizer.from_pretrained`, the same API and model revision used by the official trainer.
3. Calls the official `float_runtime.train_adapter.check_tokenizer` on the checked-in trainer vectors.
4. Runs the official `tools/minicheck/gen_tokenizer_vectors.py` against the released Foundation `tokenizer.json` with 3,000 seeded random strings plus the generator's fixed Unicode, normalization, special-token, long-input and truncation probes.
5. Converts only the generated vector schema to the trainer's expected `add_special_tokens=true` shape and calls the same official `check_tokenizer` function again.
6. Records hashes, dependency versions, exact vector counts, byte-identity status and aggregate pass/fail. Raw text, tokenizer files, vectors and model weights stay in the runner's temporary directory and are not uploaded.

The workflow runs on Python 3.11, 3.12 and 3.13. A mismatch or source/checksum drift fails closed.

## Verification result

Pending the first exact-head workflow run. Do not interpret a green run as a training or adapter-quality result.

The aggregate artifact will record:
- number of official checked-in vectors;
- number of generated Foundation-tokenizer vectors and the 3,000 random-vector count;
- model and Foundation tokenizer SHA-256 values and whether their bytes are identical;
- Python, NumPy, Transformers and tokenizers versions;
- zero/nonzero mismatch status for both calls to the official trainer gate.

## Claim boundaries

- Tokenizer compatibility only; no universal equivalence claim beyond the finite vectors tested.
- No dataset gate, model training, model inference, adapter export, package build, registration, paid request, wallet action, signature or external write.
- No security-answer accuracy, blind holdout, false-acceptance/rejection, provider ranking, Anjoman material acceptance, independent reproduction or adoption claim.
- GitHub Actions is owner-run verification, not an independent developer reproduction.
- No official competition score is assigned.

**Internal score impact: none.** Preserve 78/100 and the fixed 19/20, 17/20, 13/20, 18/20, 11/20 rubric until independent evidence supports a change. Official Evaluators scoring remains separate.
