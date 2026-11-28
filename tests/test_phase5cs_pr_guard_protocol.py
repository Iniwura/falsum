import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_phase5cs_protocol_pins_external_source_and_real_fixtures():
    protocol = json.loads((ROOT / "data/phase5cs-pr-guard-protocol.json").read_text())
    assert protocol["status"] == "PRECOMMITTED_PR_GUARD_COMPATIBILITY_REPRODUCER"
    assert protocol["source_commit"] == "f9c9c3d109fb75c1e2e7fcd61a709867883666a0"
    assert len(protocol["fixtures"]) == 3
    assert protocol["limits"]["new_inference"] is False
    assert protocol["limits"]["payment"] is False
    assert protocol["limits"]["external_repository_write"] is False
    assert all(len(item["git_blob_sha"]) == 40 for item in protocol["source_files"].values())
    assert all(len(item["git_blob_sha"]) == 40 for item in protocol["fixtures"].values())


def test_phase5cs_patch_is_narrow_and_fail_closed():
    patch = (ROOT / "patches/pr-guard-verity-uncertain-fail-closed.patch").read_text()
    assert 'result.verdict === "uncertain" && findings.length === 0' in patch
    assert 'return { severity: "unknown", findings: [] };' in patch
    assert 'severity: "none"' in patch
    assert 'severity: "unknown"' in patch
    assert "CAUTION" in patch
