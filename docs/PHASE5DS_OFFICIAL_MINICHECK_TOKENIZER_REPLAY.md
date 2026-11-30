# Phase5DS — official MiniCheck tokenizer integration replay

**Status: original v1 integration completed and verified; release-lock v2.1 follow-up also passed exact-head CI.** This is a read-only integration against the current official Telegraph adapter kit. It does not train or export an adapter.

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


## Exact-head result — 30 November 2026

<badge color="success">3/3 Python matrix jobs passed</badge>

- PR: [#202](https://github.com/Iniwura/falsum/pull/202).
- Exact tested head: `34569af4f3c29a591efd9776246ec4db1312f68c`.
- [Phase5DS workflow run 46331885080](https://github.com/Iniwura/falsum/actions/runs/46331885080).
- Python 3.11, 3.12 and 3.13 each passed the exact pinned official trainer gate.
- Every runtime checked 3,040 checked-in trainer vectors and 3,040 generated Foundation-tokenizer vectors, with zero token-ID mismatches in both sets.
- Each generated set contains 3,000 seeded random strings plus 40 fixed/long probes, including Unicode normalization, special tokens and truncation.
- The Hugging Face base-model `tokenizer.json` is byte-identical to the released Foundation tokenizer: SHA-256 `8bfb874b90f3b3ea9481289bf351eef77462f0935f526ea107f53789708cc5d4`.
- Foundation manifest SHA-256: `675c4647469e021e184631ad5bf2b68ca518fcdc192100eee439a420a757300c`.
- Transformers `4.56.0` and tokenizers `0.22.2` were used in all three jobs. NumPy resolved to `2.4.6` on Python 3.11 and `2.5.5` on Python 3.12/3.13.

Aggregate-only artifacts:
- Python 3.11: [artifact 15338426861](https://github.com/Iniwura/falsum/actions/runs/46331885080/artifacts/15338426861), ZIP SHA-256 `351d97008409332c306dfc1548b11d166e2b49e70b48989ff77bb15831db6c79`.
- Python 3.12: [artifact 15338905022](https://github.com/Iniwura/falsum/actions/runs/46331885080/artifacts/15338905022), ZIP SHA-256 `064156658fa010e566955be8d19563febd4216f4040651f35006eca8660cf390`.
- Python 3.13: [artifact 15338575760](https://github.com/Iniwura/falsum/actions/runs/46331885080/artifacts/15338575760), ZIP SHA-256 `8d256086363624588fed05c95cba3c4f9300aadaa473c56f45e9972d02c25f7d`.

The three artifacts were downloaded and inspected. Each contains only the aggregate JSON report; no tokenizer file, generated vectors, raw text or model weights were uploaded.

**Interpretation:** the current MiniCheck trainer's checked-in conformance set and an additional 3,040-case Foundation-derived set agree with the pinned Hugging Face tokenizer on all tested inputs. The model tokenizer and Foundation release tokenizer are also byte-identical. This is a concrete toolchain compatibility result, not proof of universal equivalence or evaluator quality.

No training, model inference, package export, registration, external write, Anjoman material admission, ranking change, independent reproduction or adoption occurred. The historical ModernBERT issue #223 remains distinct; this result validates the current MiniCheck path and does not claim that issue was closed upstream.

**Score impact: none.** Keep the internal score at 78/100. GitHub Actions is owner-run evidence, not an independent developer reproduction.


## Follow-up release-byte integrity hardening — 30 November 2026

The original Phase5DS run above remains unchanged historical evidence. A separate follow-up now hardens the Foundation release identity without changing the original experiment or its result.

### Why the amendment exists

The official [Foundation release](https://github.com/telegraphprotocol/telegraph-foundation/releases/tag/minicheck-deberta-v3-large-512-v1) contains additional release assets besides `foundation.json` and `tokenizer.json`, including the ONNX model and engine files. Its `SHA256SUMS` is a release-wide checksum manifest. A parser that rejects every other checksum entry would incorrectly reject a valid complete release manifest.

The original frozen v2 lock was preserved byte-for-byte. A narrow v2.1 amendment was added at [data/phase5ds-minicheck-tokenizer-release-lock-v2.1.json](../data/phase5ds-minicheck-tokenizer-release-lock-v2.1.json). It allows other well-formed, distinct release-asset entries, but requires the exact independently pinned digests for the two files FALSUM consumes. It still rejects malformed lines, unsafe filenames, duplicate filenames, missing required entries, changed checksums, changed assets and a mismatched manifest tokenizer digest.

The amended replay also verifies both ancestry anchors before downloading assets:
- Original v1 protocol blob: `b7b19c4afe6eb958101c3127841fe7562af22046`.
- Superseded frozen v2 lock blob: `97fa76dd6dd9d7cf8a123b85a6f9a35e430c3c9f`.

The release repository, tag and canonical download URL are validated together. The replay URL is derived from the validated amendment rather than maintained as a separate unverified string.

### Prior artifact inspection

The three artifacts from original run [46332082346](https://github.com/Iniwura/falsum/actions/runs/46332082346) were downloaded and inspected locally. Each ZIP contains only `PHASE5DS-MINICHECK-TOKENIZER.json`; no raw text, tokenizer file, generated vector file or model weights were uploaded. Locally recomputed archive SHA-256 values matched the GitHub artifact metadata:

| Runtime | Artifact | ZIP SHA-256 |
|---|---:|---|
| Python 3.11 | [15338810524](https://github.com/Iniwura/falsum/actions/runs/46332082346/artifacts/15338810524) | `8340a746cf9a4e2cf7a85fca09a6441bd84da3910a68fa08e937cef6816772c1` |
| Python 3.12 | [15338576105](https://github.com/Iniwura/falsum/actions/runs/46332082346/artifacts/15338576105) | `c59413f1e60c8aa37f2e73f4a95d6610b504d5f3f8e29216de23592d09a9336d` |
| Python 3.13 | [15338830205](https://github.com/Iniwura/falsum/actions/runs/46332082346/artifacts/15338830205) | `788fb7d3e92a8ba1488fb44c604c42ebb4b2950a106da8f15f9fc1565fb07376` |

### Regression coverage added

`src/falsum/phase5ds_foundation_release_lock.py` and `tests/test_phase5ds_foundation_release_lock.py` add ten regression tests covering:
- valid pinned assets;
- allowed additional release checksums;
- changed manifest and tokenizer assets;
- attempts to redefine locked digests through `SHA256SUMS`;
- manifest-to-tokenizer digest consistency;
- missing, duplicate, unsafe and malformed checksum entries;
- exact required lock-file set;
- official repository/tag/download URL pinning;
- immutable v1 protocol and v2 lock ancestry.

The Phase5DS workflow now runs these tests on Python 3.11, 3.12 and 3.13 before each official tokenizer replay. It uploads only the aggregate report.

**Validation complete — exact head:** `4de14139310d8d0a94e7c554b681f91ce203b3e4`.

- Draft PR: [#221](https://github.com/Iniwura/falsum/pull/221).
- Exact-head workflow: [run 46432043786](https://github.com/Iniwura/falsum/actions/runs/46432043786) — **3/3 Python matrix jobs passed**.
- The ten release-lock regression tests passed on Python 3.11, 3.12 and 3.13.
- Each runtime then completed the pinned official MiniCheck trainer replay and uploaded its aggregate-only report.
- All three reports show the exact expected and actual release hashes match, the manifest tokenizer digest matches, both immutable ancestry blobs verify, and four additional release-wide checksum entries are accepted.
- Each runtime again passed 3,040 checked-in trainer vectors and 3,040 Foundation-derived vectors with zero mismatches.
- The Hugging Face base-model tokenizer remains byte-identical to the Foundation tokenizer.

| Runtime | Artifact | ZIP SHA-256 |
|---|---:|---|
| Python 3.11 | [15384859615](https://github.com/Iniwura/falsum/actions/runs/46432043786/artifacts/15384859615) | `1ebcad8687df0ea083f80d136b3fdc29a8cfede2f2066e013d7fee5e915a2c75` |
| Python 3.12 | [15384264825](https://github.com/Iniwura/falsum/actions/runs/46432043786/artifacts/15384264825) | `2bc9e386cfdf16ae6e23efe07ae15e5a7ba2352336cf20c4c94c3b3440f24fda` |
| Python 3.13 | [15384868854](https://github.com/Iniwura/falsum/actions/runs/46432043786/artifacts/15384868854) | `39af69ccf460c6f9360ac9c5f2d63ad21afe10d663cca59cd401169710cc3053` |

All three ZIP hashes were recomputed locally and match the GitHub artifact metadata. Each ZIP contains only `PHASE5DS-MINICHECK-TOKENIZER.json`; the uploaded evidence contains no raw text, tokenizer files, generated vectors or model weights.

The separate repository Foundation tests workflow also passed on Python 3.11, 3.12 and 3.13 at the same exact head: [run 46432043634](https://github.com/Iniwura/falsum/actions/runs/46432043634).

**Interpretation:** the additional release-byte identity checks are now exercised successfully on all three supported runtimes. The original v1 result remains unchanged. This is still tokenizer/toolchain compatibility evidence only, not model-quality evidence, security accuracy, universal equivalence, Telegraph material acceptance, ranking change, independent reproduction or adoption.

**Score impact: none.** Keep the internal score at **78/100**. PR #221 remains draft and unmerged; no paid request, wallet action, signature, registration, deployment, demo publication or official submission occurred.


## Latest branch-head verification — 30 November 2026

The branch advanced after the earlier exact-head verification. The current head is \`3b60f4abdbeabdb742a79f0af15a76d89256fb8e\`.

- Push workflow [46432331893](https://github.com/Iniwura/falsum/actions/runs/46432331893): **3/3 Python jobs passed**.
- Pull-request workflow [46432346148](https://github.com/Iniwura/falsum/actions/runs/46432346148): **3/3 Python jobs passed**.
- The separate Foundation test workflow [46432331689](https://github.com/Iniwura/falsum/actions/runs/46432331689): Python 3.11, 3.12 and 3.13 tests passed.
- All three Phase5DS jobs passed both the ten release-lock regression tests and the official MiniCheck trainer replay.
- Each report confirms that the actual and independently frozen SHA-256 values match:
  - \`foundation.json\`: \`675c4647469e021e184631ad5bf2b68ca518fcdc192100eee439a420a757300c\`.
  - \`tokenizer.json\`: \`8bfb874b90f3b3ea9481289bf351eef77462f0935f526ea107f53789708cc5d4\`.
- All reports confirm that the manifest's tokenizer digest matches, four additional valid release-wide checksum entries are accepted, and both the v1 protocol and superseded v2 lock Git blobs verify.
- Per runtime, the official trainer checked 3,040 checked-in vectors and 3,040 Foundation-derived vectors (3,000 seeded random plus 40 fixed/long probes), with zero mismatches.
- The pinned Hugging Face base-model tokenizer is byte-identical to the Foundation tokenizer.

### Latest aggregate artifact inspection

All three artifacts from run 46432331893 were downloaded and inspected locally. Each ZIP contains only \`PHASE5DS-MINICHECK-TOKENIZER.json\` (3,306 bytes); no raw text, tokenizer files, generated vectors or model weights are present.

| Runtime | Artifact | Locally computed ZIP SHA-256 |
|---|---:|---|
| Python 3.11 | [15385580800](https://github.com/Iniwura/falsum/actions/runs/46432331893/artifacts/15385580800) | \`0f6cbce11e84ec7f667db309bbb8e7d0fe9e43a5c6051c874cc4e601f67cc0d1\` |
| Python 3.12 | [15384894138](https://github.com/Iniwura/falsum/actions/runs/46432331893/artifacts/15384894138) | \`189cebcfaca00319b94d374f15f01b74ce3d5cb6a008cbde40f3249457cc5ce7\` |
| Python 3.13 | [15385855443](https://github.com/Iniwura/falsum/actions/runs/46432331893/artifacts/15385855443) | \`fbec1b70afa238872a2a655d6d1d944de504a56d2fed821d07157b3859f10fe8\` |

**Current state:** Phase5DS release-lock v2.1 is implemented, regression-tested, replayed and artifact-inspected on the current branch head. PR [#221](https://github.com/Iniwura/falsum/pull/221) remains draft and unmerged. Internal score remains **78/100**. This is tokenizer/toolchain compatibility evidence only; it does not demonstrate model quality, security-answer accuracy, independent reproduction, Telegraph acceptance, ranking change or adoption.
