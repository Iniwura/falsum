#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RUNNER_TEMP="${RUNNER_TEMP:-$(mktemp -d)}"
KIT="$RUNNER_TEMP/telegraph-wasm-baseline-phase5ds"
WORK="$RUNNER_TEMP/phase5ds-work"
EVIDENCE="$RUNNER_TEMP/phase5ds-evidence"
PROTOCOL="$ROOT/data/phase5ds-minicheck-tokenizer-protocol.json"
RELEASE_LOCK="$ROOT/data/phase5ds-minicheck-tokenizer-release-lock-v2.1.json"

KIT_COMMIT="a2f02cd52bff4e2969d5db01658806a2daa22cf5"
BASE_MODEL="lytang/MiniCheck-DeBERTa-v3-Large"
BASE_REVISION="2f2d01a54fa022a7ffadb76260e1ea8bc88c82bb"

rm -rf "$KIT" "$WORK" "$EVIDENCE"
mkdir -p "$WORK" "$EVIDENCE"
python -m json.tool "$PROTOCOL" >/dev/null
python -m json.tool "$RELEASE_LOCK" >/dev/null

# The v1 protocol is historical and immutable. Verify its exact Git blob before
# downloading or using any Foundation release asset.
PYTHONPATH="$ROOT/src" python - "$RELEASE_LOCK" "$ROOT" <<'PY'
import sys
from pathlib import Path
from falsum.phase5ds_foundation_release_lock import (
    load_release_lock,
    verify_parent_protocol_blob,
    verify_superseded_lock_blob,
)

lock, _ = load_release_lock(Path(sys.argv[1]))
verify_parent_protocol_blob(lock, Path(sys.argv[2]))
verify_superseded_lock_blob(lock, Path(sys.argv[2]))
print("Phase5DS parent protocol and superseded release-lock Git blobs verified")
PY

RELEASE_BASE="$(python - "$RELEASE_LOCK" <<'PY'
import json
import sys
with open(sys.argv[1], encoding="utf-8") as stream:
    print(json.load(stream)["foundation_release"]["download_base"])
PY
)"

git init -q "$KIT"
git -C "$KIT" remote add origin https://github.com/telegraphprotocol/telegraph-wasm-baseline.git
git -C "$KIT" fetch --quiet --depth=1 origin "$KIT_COMMIT"
git -C "$KIT" checkout --quiet --detach FETCH_HEAD
test "$(git -C "$KIT" rev-parse HEAD)" = "$KIT_COMMIT"

verify_blob() {
  local path="$1"
  local expected="$2"
  local actual
  actual="$(git -C "$KIT" rev-parse "HEAD:$path")"
  test "$actual" = "$expected" || {
    echo "source blob drift: $path expected $expected got $actual" >&2
    exit 1
  }
}

verify_blob README.md 316f1c3cc64b86f6ca45dcbf6ab035a4a07cebe9
verify_blob requirements.txt bcc4ca2b042ed28cacfa4c49afdb3336105fb6e6
verify_blob float_runtime/train_adapter.py dce5fadc86c7632d49590af3ef49d06d83312ca7
verify_blob float_runtime/testdata/tokenizer_vectors.json aef7fd44670cb004eea7084b65ea56cabbf410dc
verify_blob tools/minicheck/gen_tokenizer_vectors.py 60a57f085b667e31ac862b4d37fb770946b39945

grep -Fq 'ModernBERT checkpoints and `lora-v1` packages are incompatible.' "$KIT/README.md"
grep -Fq 'def check_tokenizer(tok)' "$KIT/float_runtime/train_adapter.py"
grep -Fq 'check_tokenizer(tok)' "$KIT/float_runtime/train_adapter.py"

python -m pip install --disable-pip-version-check 'numpy>=1.26,<3' 'transformers==4.56.0'

export HF_HOME="$WORK/hf-home"
export HF_HUB_DISABLE_TELEMETRY=1
export TOKENIZERS_PARALLELISM=false

for file in foundation.json tokenizer.json SHA256SUMS; do
  curl -fL --retry 3 --retry-delay 2 -o "$WORK/$file" "$RELEASE_BASE/$file"
done

ROOT="$ROOT" KIT="$KIT" WORK="$WORK" EVIDENCE="$EVIDENCE" BASE_MODEL="$BASE_MODEL" BASE_REVISION="$BASE_REVISION" RELEASE_LOCK="$RELEASE_LOCK" python - <<'PY'
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import traceback
from pathlib import Path

root = Path(os.environ["ROOT"])
kit = Path(os.environ["KIT"])
work = Path(os.environ["WORK"])
evidence = Path(os.environ["EVIDENCE"])
base_model = os.environ["BASE_MODEL"]
base_revision = os.environ["BASE_REVISION"]
report_path = evidence / "PHASE5DS-MINICHECK-TOKENIZER.json"
release_lock_path = Path(os.environ["RELEASE_LOCK"])
release_lock_sha256: str | None = None
failure_stage = "foundation_release_identity"


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fail(stage: str, exc: BaseException) -> None:
    report = {
        "schema_version": 1,
        "status": "FAIL",
        "stage": stage,
        "failure_type": type(exc).__name__,
        "failure_message_sha256": hashlib.sha256(str(exc).encode("utf-8", errors="replace")).hexdigest(),
        "failure_message_redacted": True,
        "official_kit_commit": "a2f02cd52bff4e2969d5db01658806a2daa22cf5",
        "base_model": base_model,
        "base_revision": base_revision,
        "release_lock_protocol_sha256": release_lock_sha256,
        "no_training": True,
        "no_package_export": True,
        "no_external_write": True,
    }
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, sort_keys=True))
    raise SystemExit(1)


try:
    sys.path.insert(0, str(root / "src"))
    from falsum.phase5ds_foundation_release_lock import (
        load_release_lock,
        verify_foundation_release_assets,
    )

    release_lock, release_lock_sha256 = load_release_lock(release_lock_path)
    release_asset_verification = verify_foundation_release_assets(
        release_lock,
        work / "foundation.json",
        work / "tokenizer.json",
        work / "SHA256SUMS",
    )
    foundation_tokenizer_hash = release_asset_verification["actual_sha256"]["tokenizer.json"]
    failure_stage = "official_minicheck_tokenizer_replay"

    import numpy
    import tokenizers
    import transformers
    from huggingface_hub import hf_hub_download
    from transformers import AutoTokenizer

    sys.path.insert(0, str(kit))
    from float_runtime import train_adapter as trainer

    if trainer.DEFAULT_BASE != base_model or trainer.BASE_REVISION != base_revision:
        raise ValueError("pinned model identity in official trainer changed")
    if trainer.NODE_MAX_LEN != 512:
        raise ValueError("official trainer token limit changed")

    tokenizer = AutoTokenizer.from_pretrained(
        trainer.DEFAULT_BASE,
        revision=trainer.BASE_REVISION,
        use_fast=True,
    )
    base_tokenizer_path = Path(hf_hub_download(
        trainer.DEFAULT_BASE, "tokenizer.json", revision=trainer.BASE_REVISION
    ))
    base_tokenizer_hash = digest(base_tokenizer_path)

    checked_in_vectors = json.loads(trainer.TOKENIZER_VECTORS.read_text(encoding="utf-8"))["vectors"]
    if not checked_in_vectors:
        raise ValueError("official trainer's checked-in tokenizer vector set is empty")
    trainer.check_tokenizer(tokenizer)

    generated_raw = work / "generated-foundation-vectors.json"
    generator = kit / "tools/minicheck/gen_tokenizer_vectors.py"
    subprocess.run([
        sys.executable, str(generator),
        "--tokenizer", str(work / "tokenizer.json"),
        "--out", str(generated_raw),
        "--random", "3000",
    ], check=True, cwd=kit)

    generated = json.loads(generated_raw.read_text(encoding="utf-8"))
    if generated.get("tokenizer_sha256") != foundation_tokenizer_hash:
        raise ValueError("official vector generator did not use the pinned Foundation tokenizer")
    if generated.get("max_len") != 512:
        raise ValueError("official vector generator changed its 512-token cap")
    generated_rows = generated.get("vectors")
    if not isinstance(generated_rows, list) or len(generated_rows) < 3000:
        raise ValueError("official generator produced fewer than 3000 vectors")

    trainer_rows = [
        {
            "text": row["text"],
            "ids": row["ids"],
            "add_special_tokens": True,
        }
        for row in generated_rows
    ]
    generated_for_trainer = work / "generated-trainer-vectors.json"
    generated_for_trainer.write_text(
        json.dumps({"vectors": trainer_rows}, ensure_ascii=False),
        encoding="utf-8",
    )

    trainer.TOKENIZER_VECTORS = generated_for_trainer
    trainer.check_tokenizer(tokenizer)

    report = {
        "schema_version": 1,
        "status": "PASS",
        "official_kit": {
            "repository": "telegraphprotocol/telegraph-wasm-baseline",
            "commit": "a2f02cd52bff4e2969d5db01658806a2daa22cf5",
            "trainer_git_blob_sha1": "dce5fadc86c7632d49590af3ef49d06d83312ca7",
            "checked_in_vectors_git_blob_sha1": "aef7fd44670cb004eea7084b65ea56cabbf410dc",
            "generator_git_blob_sha1": "60a57f085b667e31ac862b4d37fb770946b39945",
        },
        "model": {
            "repository": base_model,
            "revision": base_revision,
            "max_length": 512,
        },
        "foundation_release": {
            "tag": release_lock["foundation_release"]["tag"],
            "foundation_manifest_sha256": release_asset_verification["actual_sha256"]["foundation.json"],
            "tokenizer_sha256": foundation_tokenizer_hash,
            "expected_sha256": release_asset_verification["expected_sha256"],
            "actual_sha256": release_asset_verification["actual_sha256"],
            "sha256sums_matches_frozen_lock": release_asset_verification["sha256sums_matches_frozen_lock"],
            "manifest_tokenizer_digest_matches_frozen_lock": release_asset_verification["manifest_tokenizer_digest_matches_frozen_lock"],
            "additional_release_checksum_entries": release_asset_verification["additional_release_checksum_entries"],
            "sha256sums_verified": True,
        },
        "release_lock": {
            "protocol_path": "data/phase5ds-minicheck-tokenizer-release-lock-v2.1.json",
            "protocol_schema_version": 2,
            "protocol_amendment_version": 1,
            "protocol_sha256": release_lock_sha256,
            "parent_protocol_git_blob_sha1": release_lock["parent_protocol"]["git_blob_sha1"],
            "parent_protocol_blob_verified": True,
            "superseded_lock_git_blob_sha1": release_lock["amendment"]["supersedes"]["git_blob_sha1"],
            "superseded_lock_blob_verified": True,
        },
        "model_tokenizer": {
            "sha256": base_tokenizer_hash,
            "byte_identical_to_foundation_release": base_tokenizer_hash == foundation_tokenizer_hash,
        },
        "runtime": {
            "python": sys.version.split()[0],
            "numpy": numpy.__version__,
            "transformers": transformers.__version__,
            "tokenizers": tokenizers.__version__,
        },
        "checks": {
            "official_trainer_checked_in_vectors": {
                "status": "PASS",
                "vectors": len(checked_in_vectors),
                "mismatches": 0,
            },
            "official_trainer_generated_foundation_vectors": {
                "status": "PASS",
                "vectors": len(generated_rows),
                "random_vectors": 3000,
                "fixed_and_long_probes": len(generated_rows) - 3000,
                "mismatches": 0,
                "expected_ids_source": "exact released foundation tokenizer.json",
                "seed": 20261126,
            },
        },
        "interpretation": {
            "tokenizer_compatibility_only": True,
            "universal_equivalence_proven": False,
            "security_accuracy_claim": False,
            "model_quality_claim": False,
            "blind_holdout": False,
            "telegraph_material_acceptance": False,
            "telegraph_ranking_change": False,
            "independent_reproduction": False,
            "external_adoption": False,
            "official_submission": False,
            "training_performed": False,
            "adapter_exported": False,
            "package_registered": False,
            "external_write": False,
        },
        "score_impact": {
            "internal_score_before": 78,
            "internal_score_after": 78,
        },
    }
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "official_vector_count": len(checked_in_vectors),
        "generated_vector_count": len(generated_rows),
        "random_vector_count": 3000,
        "foundation_tokenizer_sha256": foundation_tokenizer_hash,
        "base_model_tokenizer_sha256": base_tokenizer_hash,
        "byte_identical": base_tokenizer_hash == foundation_tokenizer_hash,
        "python": report["runtime"]["python"],
        "transformers": transformers.__version__,
        "tokenizers": tokenizers.__version__,
    }, sort_keys=True))
except SystemExit:
    raise
except BaseException as exc:
    fail(failure_stage, exc)
PY

if [[ -n "${GITHUB_STEP_SUMMARY:-}" ]]; then
  python - "$EVIDENCE/PHASE5DS-MINICHECK-TOKENIZER.json" "$GITHUB_STEP_SUMMARY" <<'PY'
import json
import sys
report = json.load(open(sys.argv[1], encoding="utf-8"))
with open(sys.argv[2], "a", encoding="utf-8") as summary:
    summary.write("## Phase5DS official MiniCheck tokenizer integration\n\n")
    summary.write(f"- Status: **{report['status']}**\n")
    summary.write(f"- Official trainer vectors: {report['checks']['official_trainer_checked_in_vectors']['vectors']} / 0 mismatches\n")
    generated = report['checks']['official_trainer_generated_foundation_vectors']
    summary.write(f"- Generated Foundation-tokenizer vectors: {generated['vectors']} / 0 mismatches ({generated['random_vectors']} seeded random + fixed/long probes)\n")
    summary.write(f"- Base-model tokenizer byte-identical to Foundation release: {report['model_tokenizer']['byte_identical_to_foundation_release']}\n")
    summary.write("- This verifies the official tokenizer gate only. It does not establish model quality, security accuracy, blind-holdout performance, Anjoman acceptance, ranking change, independent reproduction or adoption.\n")
PY
fi

echo "Phase5DS official MiniCheck tokenizer integration completed."
