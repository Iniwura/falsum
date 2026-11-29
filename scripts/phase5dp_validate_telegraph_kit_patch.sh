#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

RUNNER_TEMP="${RUNNER_TEMP:-$(mktemp -d)}"
BOUNTIES="$RUNNER_TEMP/telegraph-bounties-phase5dp"
KIT="$RUNNER_TEMP/telegraph-wasm-baseline-phase5dp"
EVIDENCE="$RUNNER_TEMP/phase5dp-evidence"
PATCH="$ROOT/patches/phase5dp-telegraph-kit-judgment-class.patch"

rm -rf "$BOUNTIES" "$KIT" "$EVIDENCE"
mkdir -p "$EVIDENCE"

python -m unittest discover -s tests -p 'test_phase5dp_telegraph_kit_class_patch.py' -v

git init -q "$BOUNTIES"
git -C "$BOUNTIES" remote add origin https://github.com/telegraphprotocol/bounties.git
git -C "$BOUNTIES" fetch --quiet --depth=1 origin d0789fe004372341bf53121e9468ee66bd8bd0b2
git -C "$BOUNTIES" checkout --quiet --detach FETCH_HEAD
test "$(git -C "$BOUNTIES" rev-parse HEAD)" = "d0789fe004372341bf53121e9468ee66bd8bd0b2"
test "$(git -C "$BOUNTIES" rev-parse HEAD:catalog/intents.json)" = "e1b2e6e46494d1911f4d607c9fa9d7770d715a27"

python - "$BOUNTIES/catalog/intents.json" <<'PY'
import json
import sys

rows = json.load(open(sys.argv[1], encoding="utf-8"))
expected = {
    "SECURITY_REVIEW": ("SECURITY_REVIEW_GENERAL", ["target"], ["verdict", "vulnerability_count", "issues", "summary"]),
    "VULNERABILITY_TRIAGE": ("VULNERABILITY_TRIAGE_GENERAL", ["cve_id"], ["cvss_base_score"]),
}
for family_name, (intent_name, params, answer) in expected.items():
    family = next(row for row in rows if row["name"] == family_name)
    intent = next(row for row in family["intents"] if row["name"] == intent_name)
    assert family["on_network"] is True
    assert family["class"] == "judgment", (family_name, family["class"])
    assert intent["class"] == "judgment", (intent_name, intent["class"])
    assert intent["params"] == params, (intent_name, intent["params"])
    assert intent["answer"] == answer, (intent_name, intent["answer"])
    print(f"{family_name}/{intent_name}: node class judgment; schema exact")
PY

git init -q "$KIT"
git -C "$KIT" remote add origin https://github.com/telegraphprotocol/telegraph-wasm-baseline.git
git -C "$KIT" fetch --quiet --depth=1 origin a2f02cd52bff4e2969d5db01658806a2daa22cf5
git -C "$KIT" checkout --quiet --detach FETCH_HEAD
test "$(git -C "$KIT" rev-parse HEAD)" = "a2f02cd52bff4e2969d5db01658806a2daa22cf5"
test "$(git -C "$KIT" rev-parse HEAD:pkg/scoring/catalog/compiled_class.go)" = "a720c805a9c5752d955841071ed3b9ae2e446d6f"
test "$(git -C "$KIT" rev-parse HEAD:pkg/scoring/catalog/catalog.go)" = "36b403031d6ee904c01bd82e6df89847c9785aed"
test "$(git -C "$KIT" rev-parse HEAD:pkg/adapterbuild/class.go)" = "583e3fe4c9f3806cc07e19cda493453b1e185998"
test "$(git -C "$KIT" rev-parse HEAD:pkg/adapterbuild/class_test.go)" = "e8cce71bba72315061b3aa5a8c9d1cce9ea4a651"

EXPECTED="9e7d6eadfb26597497bd2ccac35db201bb3b771eb553214d0b50eda0eea9d202"
ACTUAL="$(sha256sum "$PATCH" | cut -d' ' -f1)"
test "$ACTUAL" = "$EXPECTED"
git -C "$KIT" apply --check "$PATCH"
git -C "$KIT" apply "$PATCH"

mapfile -t changed < <(git -C "$KIT" diff --name-only | sort)
test "${#changed[@]}" -eq 3
test "${changed[0]}" = "pkg/adapterbuild/class_test.go"
test "${changed[1]}" = "pkg/scoring/catalog/catalog.go"
test "${changed[2]}" = "pkg/scoring/catalog/compiled_class.go"
git -C "$KIT" diff --check

cp tests/phase5dp/phase5dp_catalog_class_test.go "$KIT/pkg/scoring/catalog/phase5dp_falsum_class_test.go"
cp tests/phase5dp/phase5dp_adapterbuild_class_test.go "$KIT/pkg/adapterbuild/phase5dp_falsum_class_test.go"

(
  cd "$KIT"
  GOWORK=off go test ./pkg/scoring/catalog ./pkg/adapterbuild -count=1
  GOWORK=off go build -o "$RUNNER_TEMP/adapterbuild-phase5dp" ./cmd/adapterbuild
)
test -s "$RUNNER_TEMP/adapterbuild-phase5dp"

cp "$ROOT/data/phase5dp-telegraph-kit-class-patch-protocol.json" "$EVIDENCE/protocol.json"
cp "$PATCH" "$EVIDENCE/patch.diff"
python - "$EVIDENCE/summary.json" <<'PY'
import json
import sys
summary = {
    "status": "PASS_LOCAL_PATCH_AND_OFFICIAL_RESOLVER_TESTS",
    "node_catalogue_commit": "d0789fe004372341bf53121e9468ee66bd8bd0b2",
    "adapter_kit_commit": "a2f02cd52bff4e2969d5db01658806a2daa22cf5",
    "target_families": ["SECURITY_REVIEW", "VULNERABILITY_TRIAGE"],
    "proposed_class": "judgment",
    "whitelist_count": 31,
    "judgment_count_after": 13,
    "hybrid_count_after": 18,
    "audited_mismatches_before": 18,
    "target_mismatches_addressed": 2,
    "remaining_mismatches": 16,
    "upstream_adoption": False,
    "adapter_package_exported": False,
    "model_quality_claim": False,
    "telegraph_ranking_claim": False,
    "internal_score_change": 0
}
with open(sys.argv[1], "w", encoding="utf-8") as handle:
    json.dump(summary, handle, indent=2, sort_keys=True)
    handle.write("\n")
PY

if [[ -n "${GITHUB_STEP_SUMMARY:-}" ]]; then
  {
    echo "## Phase5DP official-kit patch replay"
    echo "- Exact node catalogue and adapter-kit source pins verified."
    echo "- Both target families and child Intents resolve to Judgment after the frozen patch."
    echo "- Existing official resolver tests and FALSUM regression tests passed."
    echo "- Official adapterbuild binary compiled."
    echo "- Two of 18 audited family class mismatches addressed; 16 remain."
    echo "- No upstream write, package export, registration, model-quality claim or score increase."
  } >> "$GITHUB_STEP_SUMMARY"
fi

echo "Phase5DP source-pinned patch replay passed."
