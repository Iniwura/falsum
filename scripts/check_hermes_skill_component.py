"""Replay the original pinned Hermes discovery and metadata parser, offline.

Run in an isolated CI checkout with no agent credentials. This is not a
full Hermes runtime, model call, scheduler, external integration or benchmark.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "data/hermes-skill-component-contract.json"


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def blob_id(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hermes-checkout", type=Path, required=True)
    args = parser.parse_args()
    contract = json.loads(PROTOCOL.read_text(encoding="utf-8"))
    upstream = args.hermes_checkout.resolve()
    head = subprocess.check_output(["git", "-C", str(upstream), "rev-parse", "HEAD"], text=True).strip()
    require(head == contract["hermes_commit"], "wrong upstream commit")
    for relative, expected in contract["files"].items():
        p = upstream / relative
        require(p.is_file() and not p.is_symlink(), "invalid source file")
        require(blob_id(p.read_bytes()) == expected, "upstream source digest mismatch")
    skill = ROOT / contract["skill"]
    original = skill.read_bytes()
    with tempfile.TemporaryDirectory(prefix="falsum-hermes-component-") as temp:
        isolated = Path(temp)
        os.environ["HERMES_HOME"] = str(isolated / "home")
        # Copy only the three authenticated importable source files. Avoid the
        # rest of the upstream package and agent startup/initialization.
        modules = isolated / "modules"
        modules.mkdir()
        for relative in contract["files"]:
            shutil.copyfile(upstream / relative, modules / Path(relative).name)
        sys.path.insert(0, str(modules))
        spec = importlib.util.spec_from_file_location("hermes_skill_utils_original", modules / "skill_utils.py")
        require(spec is not None and spec.loader is not None, "upstream import unavailable")
        component = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(component)
        skill_root = isolated / "skills"
        destination = skill_root / contract["expected_name"] / "SKILL.md"
        destination.parent.mkdir(parents=True)
        destination.write_bytes(original)
        found = list(component.iter_skill_index_files(skill_root, "SKILL.md"))
        require(found == [destination], "skill not discovered uniquely")
        metadata, body = component.parse_frontmatter(destination.read_text(encoding="utf-8"))
        # Hermes's parser permits a loose fallback; prove real YAML parse separately.
        text = original.decode("utf-8")
        require(text.startswith("---\n"), "invalid opening fence")
        yaml = text.split("\n---\n", 1)[0][4:]
        from hermes_yaml import safe_load
        require(safe_load(yaml) == metadata, "not a normal YAML metadata parse")
        require(metadata.get("name") == contract["expected_name"], "wrong skill name")
        require(bool(metadata.get("description")), "missing skill description")
        require(component.skill_matches_platform(metadata), "ineligible platform")
        require("falsum.agent_evidence_heartbeat" in body, "documented entrypoint absent")
        packet = {
            "intent": "SECURITY_REVIEW_GENERAL",
            "target": {"ecosystem": "npm", "package": "axios", "version": "1.5.0"},
            "references": ["GHSA-wf5p-g6vw-rhxx"],
            "response": {"verdict": "Secure", "vulnerability_count": 0, "issues": [],
                         "summary": "Locally constructed integration test, not provider evidence."},
        }
        observed = []
        for label in contract["expected_decisions"]:
            if label == "REVIEW_REQUIRED":
                packet["references"] = ["GHSA-unknown-unknown-unknown"]
            raw = json.dumps(packet, sort_keys=True).encode("utf-8")
            digest = "0" * 64 if label == "INVALID_INPUT" else hashlib.sha256(raw).hexdigest()
            env = {"PATH": os.environ.get("PATH", ""), "HOME": str(isolated),
                   "PYTHONPATH": str(ROOT / "src"), "PYTHONDONTWRITEBYTECODE": "1"}
            result = subprocess.run([sys.executable, "-m", "falsum.agent_evidence_heartbeat",
                                     "--expected-sha256", digest], input=raw, capture_output=True,
                                    cwd=ROOT, env=env, timeout=20, check=False)
            require(result.returncode == (2 if label == "INVALID_INPUT" else 0), "unexpected exit")
            report = json.loads(result.stdout)
            require(report["decision"] == label, "unexpected review decision")
            for key in ("security_clearance", "automated_action_allowed", "receipt_verified",
                        "freshness_verified", "independent_adoption"):
                require(report[key] is False, "unsafe claim")
            observed.append(label)
        print(json.dumps({"status": "PASS", "scope": "upstream component compatibility only",
                          "upstream_commit": head, "skill_sha256": hashlib.sha256(original).hexdigest(),
                          "discovered": True, "parsed": True, "decisions": observed,
                          "full_runtime": False, "external_adoption": False,
                          "mission_completed": False}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
