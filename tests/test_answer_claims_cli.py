from __future__ import annotations

import contextlib
import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from falsum.cli import main


ADVISORY_ID = "GHSA-8hc4-vh64-cxmj"
RECORD = {
    "id": ADVISORY_ID,
    "affected": [{
        "package": {"ecosystem": "npm", "name": "axios"},
        "ranges": [{
            "type": "ECOSYSTEM",
            "events": [
                {"introduced": "1.3.2"},
                {"fixed": "1.7.4"},
            ],
        }],
    }],
}


class CheckOSVClaimsCliTests(unittest.TestCase):
    def run_cli(self, answer: str) -> tuple[int, dict]:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            raw = json.dumps(RECORD, sort_keys=True).encode("utf-8")
            snapshot = root / f"{ADVISORY_ID}.json"
            snapshot.write_bytes(raw)
            metadata = {
                "requested_id": ADVISORY_ID,
                "canonical_id": ADVISORY_ID,
                "source_url": f"https://api.osv.dev/v1/vulns/{ADVISORY_ID}",
                "sha256": hashlib.sha256(raw).hexdigest(),
                "byte_size": len(raw),
            }
            snapshot.with_name(f"{ADVISORY_ID}.meta.json").write_text(
                json.dumps(metadata), encoding="utf-8"
            )
            answer_file = root / "answer.txt"
            answer_file.write_text(answer, encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = main([
                    "check-osv-claims",
                    str(snapshot),
                    "--advisory", ADVISORY_ID,
                    "--ecosystem", "npm",
                    "--package", "axios",
                    "--text-file", str(answer_file),
                ])
            return code, json.loads(output.getvalue())

    def test_cli_accepts_only_source_consistent_explicit_claims(self):
        answer = (
            "axios 1.7.4 is the first fixed release, "
            "and 1.7.2 is affected."
        )
        code, result = self.run_cli(answer)
        self.assertEqual(code, 0)
        self.assertEqual(result["status"], "consistent")
        self.assertEqual(
            {row["version"]: row["source_status"] for row in result["claims"]},
            {"1.7.2": "affected", "1.7.4": "unaffected"},
        )
        self.assertNotIn(answer, json.dumps(result))

    def test_cli_does_not_clear_an_unresolved_advisory_citation(self):
        code, result = self.run_cli(
            "axios 1.7.4 is fixed under GHSA-9x7m-2c5q-f3w8"
        )
        self.assertEqual(code, 2)
        self.assertEqual(result["status"], "unknown")
        self.assertEqual(
            result["unresolved_advisory_ids"],
            ["GHSA-9X7M-2C5Q-F3W8"],
        )

    def test_cli_returns_nonzero_for_a_source_contradiction(self):
        code, result = self.run_cli("axios 1.7.4 is affected")
        self.assertEqual(code, 2)
        self.assertEqual(result["status"], "contradicted")


    def test_cli_compound_claims_are_nonzero_even_with_matching_version(self):
        for extra in ("this confirms XSS", "this is a critical vulnerability", "an arbitrary claim"):
            with self.subTest(extra=extra):
                code, result = self.run_cli("axios 1.7.2 is affected and " + extra)
                self.assertEqual(code, 2)
                self.assertEqual(result["status"], "unknown")
                self.assertEqual(result["claims"][0]["result"], "consistent")
                self.assertEqual(result["verification_scope"], "EXPLICIT_VERSION_CLAIMS_ONLY")
                self.assertEqual(result["answer_validation"], "NOT_PERFORMED")
                self.assertFalse(result["security_clearance"])


if __name__ == "__main__":
    unittest.main()
