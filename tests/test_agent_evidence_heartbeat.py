"""Constructed integration regressions, not independent security accuracy."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

from falsum.agent_evidence_heartbeat import assess_packet, limits, MAX_BYTES, MAX_REFERENCES, INTENT
from falsum.phase5ag_reviewed_reference_evaluator import APPLICABLE


def packet():
    return {
        "intent": INTENT,
        "target": {"ecosystem": "npm", "package": "axios", "version": "1.5.0"},
        "references": ["GHSA-wf5p-g6vw-rhxx"],
        "response": {"verdict": "Secure", "vulnerability_count": 0, "issues": [],
                     "summary": "Constructed integration fixture; no actual miner answer."},
    }


def encode(value):
    return json.dumps(value, sort_keys=True).encode("utf-8")


def run(value):
    raw = encode(value)
    return assess_packet(raw, hashlib.sha256(raw).hexdigest())


class AgentEvidenceHeartbeatTests(unittest.TestCase):
    def check_limits(self, report):
        for key in limits():
            self.assertIs(report[key], False)

    def test_frozen_contract(self):
        contract = json.loads((Path(__file__).resolve().parents[1] /
                              "data/agent-evidence-heartbeat-contract.json").read_text())
        self.assertEqual(contract["maximum_input_bytes"], MAX_BYTES)
        self.assertEqual(contract["maximum_references"], MAX_REFERENCES)
        self.assertEqual(contract["intent"], INTENT)
        self.assertEqual(contract["unconditional_limits"], limits())

    def test_applicable_and_negative_flag(self):
        result = run(packet())
        self.assertEqual(result["decision"], "FLAG_FOR_REVIEW")
        self.assertEqual(result["reference_decision_counts"][APPLICABLE], 1)
        self.check_limits(result)
        p = packet()
        p["references"] = []
        p["response"]["verdict"] = "Needs changes"
        self.assertEqual(run(p)["decision"], "FLAG_FOR_REVIEW")

    def test_fixed_unknown_and_missing_never_clear(self):
        p = packet()
        p["target"] = {"ecosystem": "RubyGems", "package": "rack", "version": "3.2.5"}
        p["references"] = ["GHSA-xj5v-6v4g-jfw6"]
        for refs in (p["references"], ["GHSA-unknown-unknown-unknown"], []):
            p["references"] = refs
            result = run(p)
            self.assertEqual(result["decision"], "REVIEW_REQUIRED")
            self.check_limits(result)
        p["response"]["summary"] = "No executable code, configuration files, or system descriptions were supplied for review."
        self.assertIn("EXPLICIT_NO_CODE_EVIDENCE", run(p)["reasons"])

    def test_digest_mismatch_and_format(self):
        raw = encode(packet())
        for digest in ("0" * 64, "", "x" * 64, None, hashlib.sha256(raw).hexdigest().upper()):
            result = assess_packet(raw, digest)
            self.assertEqual(result["decision"], "INVALID_INPUT")
            self.check_limits(result)

    def test_duplicate_keys_bad_shape_and_unknown_fields(self):
        raw = b'{"intent":"wrong","intent":"SECURITY_REVIEW_GENERAL"}'
        self.assertEqual(assess_packet(raw, hashlib.sha256(raw).hexdigest())["decision"], "INVALID_INPUT")
        for mutate in (
            lambda p: p.update(extra=True),
            lambda p: p["target"].update(extra=True),
            lambda p: p["response"].update(receipt_verified=True),
            lambda p: p.update(intent="VULNERABILITY_TRIAGE_GENERAL"),
            lambda p: p["response"].update(vulnerability_count=True),
            lambda p: p.update(references=[{}]),
        ):
            p = packet()
            mutate(p)
            self.assertEqual(run(p)["decision"], "INVALID_INPUT")

    def test_invalid_utf8_nonfinite_and_oversize(self):
        for raw in (b'\xff', b'{"value":NaN}', b" " * (MAX_BYTES + 1)):
            result = assess_packet(raw, hashlib.sha256(raw).hexdigest())
            self.assertEqual(result["decision"], "INVALID_INPUT")

    def test_malformed_source_fails_closed_and_no_network(self):
        with patch("socket.socket", side_effect=AssertionError("network forbidden")), \
             patch("subprocess.Popen", side_effect=AssertionError("child process forbidden")):
            self.assertEqual(run(packet())["decision"], "FLAG_FOR_REVIEW")
        with patch("falsum.agent_evidence_heartbeat.evaluate", side_effect=ValueError("PRIVATE_DATA")):
            result = run(packet())
            self.assertEqual(result["decision"], "INVALID_INPUT")
            self.assertNotIn("PRIVATE_DATA", json.dumps(result))

    def test_cli_no_raw_echo_and_exit_status(self):
        p = packet()
        p["response"]["summary"] = "SENSITIVE_MARKER_NOT_FOR_OUTPUT"
        p["response"]["issues"] = ["OTHER_PRIVATE_MARKER"]
        raw = encode(p)
        digest = hashlib.sha256(raw).hexdigest()
        command = [sys.executable, "-m", "falsum.agent_evidence_heartbeat", "--expected-sha256"]
        good = subprocess.run(command + [digest], input=raw, capture_output=True, check=True)
        result = json.loads(good.stdout)
        self.assertEqual(result["decision"], "FLAG_FOR_REVIEW")
        self.assertNotIn(b"SENSITIVE_MARKER", good.stdout + good.stderr)
        self.assertNotIn(b"OTHER_PRIVATE_MARKER", good.stdout + good.stderr)
        self.check_limits(result)
        bad = subprocess.run(command + ["0" * 64], input=raw, capture_output=True)
        self.assertEqual(bad.returncode, 2)
        self.assertEqual(json.loads(bad.stdout)["decision"], "INVALID_INPUT")


if __name__ == "__main__":
    unittest.main()
