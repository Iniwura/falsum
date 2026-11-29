#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

RUNNER_TEMP="${RUNNER_TEMP:-$(mktemp -d)}"
BOUNTIES="$RUNNER_TEMP/telegraph-bounties-phase5dp"
KIT="$RUNNER_TEMP/telegraph-wasm-baseline-phase5dp"
EVIDENCE="$RUNNER_TEMP/phase5dp-evidence"
PATCH="$ROOT/patches/phase5dp-telegraph-kit-judgment-class.patch"
PROTOCOL="$ROOT/data/phase5dp-telegraph-kit-class-patch-protocol.json"

rm -rf "$BOUNTIES" "$KIT" "$EVIDENCE"
mkdir -p "$EVIDENCE"

python -m unittest discover -s tests -p 'test_phase5dp_telegraph_kit_class_patch.py' -v

git init -q "$BOUNTIES"
git -C "$BOUNTIES" remote add origin https://github.com/telegraphprotocol/bounties.git
git -C "$BOUNTIES" fetch --quiet --depth=1 origin d0789fe004372341bf53121e9468ee66bd8bd0b2
git -C "$BOUNTIES" checkout --quiet --detach FETCH_HEAD
test "$(git -C "$BOUNTIES" rev-parse HEAD)" = "d0789fe004372341bf53121e9468ee66bd8bd0b2"
test "$(git -C "$BOUNTIES" rev-parse HEAD:catalog/intents.json)" = "e1b2e6e46494d1911f4d607c9fa9d7770d715a27"

git init -q "$KIT"
git -C "$KIT" remote add origin https://github.com/telegraphprotocol/telegraph-wasm-baseline.git
git -C "$KIT" fetch --quiet --depth=1 origin a2f02cd52bff4e2969d5db01658806a2daa22cf5
git -C "$KIT" checkout --quiet --detach FETCH_HEAD
test "$(git -C "$KIT" rev-parse HEAD)" = "a2f02cd52bff4e2969d5db01658806a2daa22cf5"
test "$(git -C "$KIT" rev-parse HEAD:pkg/scoring/catalog/compiled_class.go)" = "a720c805a9c5752d955841071ed3b9ae2e446d6f"
test "$(git -C "$KIT" rev-parse HEAD:pkg/scoring/catalog/catalog.go)" = "36b403031d6ee904c01bd82e6df89847c9785aed"
test "$(git -C "$KIT" rev-parse HEAD:pkg/adapterbuild/class.go)" = "583e3fe4c9f3806cc07e19cda493453b1e185998"
test "$(git -C "$KIT" rev-parse HEAD:pkg/adapterbuild/class_test.go)" = "e8cce71bba72315061b3aa5a8c9d1cce9ea4a651"

python - "$BOUNTIES/catalog/intents.json" "$KIT/pkg/scoring/catalog/catalog.go" "$KIT/pkg/scoring/catalog/compiled_class.go" "$PROTOCOL" <<'PY'
import json
import re
import sys

catalog_rows = json.load(open(sys.argv[1], encoding="utf-8"))
catalog_source = open(sys.argv[2], encoding="utf-8").read()
hybrid_source = open(sys.argv[3], encoding="utf-8").read()
protocol = json.load(open(sys.argv[4], encoding="utf-8"))

def parse_go_map(source, name):
    marker = f"var {name} = map[string]struct{{}}{{"
    start = source.find(marker)
    if start < 0:
        raise SystemExit(f"missing Go map {name}")
    start += len(marker)
    end = source.find("\n}", start)
    if end < 0:
        raise SystemExit(f"unterminated Go map {name}")
    values = re.findall(r'^\s*"([A-Z][A-Z0-9_]*)"\s*:\s*\{\}', source[start:end], re.MULTILINE)
    if len(values) != len(set(values)):
        raise SystemExit(f"duplicate Go map member in {name}")
    return set(values)

adapter = parse_go_map(catalog_source, "judgmentOrHybrid")
hybrid = parse_go_map(hybrid_source, "compiledHybrid")
if len(adapter) != 31 or len(hybrid) != 20 or not hybrid.issubset(adapter):
    raise SystemExit(f"unexpected frozen kit maps: adapter={len(adapter)} hybrid={len(hybrid)}")

node = {row["name"]: row for row in catalog_rows if row.get("on_network") is True}
mismatches = sorted(
    family for family in adapter
    if family not in node or node[family]["class"] != ("hybrid" if family in hybrid else "judgment")
)
expected = sorted(row["family"] for row in protocol["targets"])
if mismatches != expected or len(mismatches) != 18:
    raise SystemExit(f"frozen mismatch roster differs: actual={mismatches} expected={expected}")

for target in protocol["targets"]:
    family = node[target["family"]]
    intent = next((row for row in family["intents"] if row["name"] == target["intent"]), None)
    if family["class"] != "judgment" or intent is None or intent["class"] != "judgment":
        raise SystemExit(f"node class mismatch for {target['family']}/{target['intent']}")
    if intent["params"] != target["request_params"] or intent["answer"] != target["answer_fields"]:
        raise SystemExit(f"node schema changed for {target['intent']}")

hybrid_controls = sorted(
    family for family in adapter
    if family in hybrid and node[family]["class"] == "hybrid"
)
expected_controls = sorted(row["family"] for row in protocol["hybrid_controls"])
if hybrid_controls != expected_controls or hybrid_controls != ["MALWARE_DETECTION", "THREAT_INTELLIGENCE"]:
    raise SystemExit(f"hybrid controls differ: {hybrid_controls}")

outside = {
    name for name, row in node.items()
    if row["class"] in {"judgment", "hybrid"} and name not in adapter
}
if len(outside) != 97:
    raise SystemExit(f"unexpected out-of-whitelist count: {len(outside)}")

print("Frozen source census: 31 adapter families, 18 mismatches, 2 matching Hybrid controls, 97 other Judgment/Hybrid families outside this kit whitelist.")
PY

EXPECTED="d5c8c1689c4219a4984cea0c212538a2fd4afaf6d7b87b2b755c8e086bfc7132"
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

python - "$KIT/pkg/scoring/catalog/catalog.go" "$KIT/pkg/scoring/catalog/compiled_class.go" <<'PY'
import re
import sys

def parse(source, name):
    marker = f"var {name} = map[string]struct{{}}{{"
    start = source.index(marker) + len(marker)
    end = source.index("\n}", start)
    return set(re.findall(r'^\s*"([A-Z][A-Z0-9_]*)"\s*:\s*\{\}', source[start:end], re.MULTILINE))

adapter = parse(open(sys.argv[1], encoding="utf-8").read(), "judgmentOrHybrid")
hybrid = parse(open(sys.argv[2], encoding="utf-8").read(), "compiledHybrid")
if len(adapter) != 31 or len(hybrid) != 2 or not hybrid.issubset(adapter):
    raise SystemExit(f"post-patch map counts differ: adapter={len(adapter)} hybrid={len(hybrid)}")
print("Post-patch maps: 31 adapter families, 29 Judgment, 2 Hybrid.")
PY

cp tests/phase5dp/phase5dp_catalog_class_test.go "$KIT/pkg/scoring/catalog/phase5dp_falsum_class_test.go"
cp tests/phase5dp/phase5dp_adapterbuild_class_test.go "$KIT/pkg/adapterbuild/phase5dp_falsum_class_test.go"

(
  cd "$KIT"
  GOWORK=off go test ./pkg/scoring/catalog ./pkg/adapterbuild -count=1
  GOWORK=off go build -o "$RUNNER_TEMP/adapterbuild-phase5dp" ./cmd/adapterbuild
)
test -s "$RUNNER_TEMP/adapterbuild-phase5dp"

cp "$PROTOCOL" "$EVIDENCE/protocol.json"
cp "$PATCH" "$EVIDENCE/patch.diff"
python - "$EVIDENCE/summary.json" "$PROTOCOL" <<'PY'
import json
import sys
protocol = json.load(open(sys.argv[2], encoding="utf-8"))
summary = {
    "status": "PASS_LOCAL_PATCH_AND_OFFICIAL_RESOLVER_TESTS",
    "node_catalogue_commit": protocol["authority"]["commit"],
    "adapter_kit_commit": protocol["kit"]["commit"],
    "judgment_families_reclassified": [row["family"] for row in protocol["targets"]],
    "hybrid_controls_preserved": [row["family"] for row in protocol["hybrid_controls"]],
    "adapter_whitelist_count": 31,
    "judgment_count_after": 29,
    "hybrid_count_after": 2,
    "audited_mismatches_before": 18,
    "mismatches_addressed": 18,
    "remaining_mismatches_within_adapter_whitelist": 0,
    "other_node_judgment_hybrid_families_outside_adapter_whitelist": 97,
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
    echo "- The frozen roster exactly matches all 18 class mismatches in the 31-family adapter whitelist."
    echo "- All 18 families and their _GENERAL Intents now resolve to Judgment."
    echo "- The two node Hybrid controls remain Hybrid."
    echo "- Official resolver tests and FALSUM regression tests passed; adapterbuild binary compiled."
    echo "- 97 other node Judgment/Hybrid families remain outside this kit whitelist."
    echo "- No upstream write, package export, registration, model-quality claim or score increase."
  } >> "$GITHUB_STEP_SUMMARY"
fi

echo "Phase5DP full adapter-whitelist class patch replay passed."
