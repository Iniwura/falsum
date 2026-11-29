from __future__ import annotations

import tempfile
import unittest
from collections import Counter
from pathlib import Path

from falsum.phase5ci_telegraph_response_contract import (
    project_onchain_response,
    validate_onchain_response,
    validate_response,
)
from falsum.phase5cy_solsec_telegraph_adapter import convert_report


SOURCE_COMMIT = "98df9dda6f5c1572c0cb785b3e2048b6a1be52da"


class SolSecTelegraphAdapterTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.root = self.base / "fixture"
        self.root.mkdir()
        self.source = self.root / "vulnerable.rs"
        self.source.write_text(
            "pub fn withdraw() {\n    invoke(&instruction, &accounts).unwrap();\n    balance -= amount;\n}\n",
            encoding="utf-8",
        )

    def tearDown(self) -> None:
        self.temp.cleanup()

    def finding(self, *, severity: str = "high", path: Path | None = None, line: int | None = 2) -> dict:
        return {
            "rule_name": "reentrancy",
            "severity": severity,
            "message": "State changes after an external invocation.",
            "file_path": str(path or self.source),
            "line_number": line,
            "column": 5,
            "code_snippet": "invoke(&instruction, &accounts).unwrap();",
            "suggestion": "Apply checks-effects-interactions before the invocation.",
        }

    def report(self, findings: list[dict] | None = None) -> dict:
        findings = list(findings or [])
        severity = Counter(item["severity"] for item in findings)
        rules = Counter(item["rule_name"] for item in findings)
        paths = sorted({item["file_path"] for item in findings})
        return {
            "metadata": {
                "generated_at": "2026-11-29T00:00:00Z",
                "solsec_version": "0.2.1",
                "scan_target": "N/A",
                "total_files_scanned": len(paths),
                "scan_duration_ms": 0,
            },
            "summary": {
                "total_issues": len(findings),
                "critical_issues": severity["critical"],
                "high_issues": severity["high"],
                "medium_issues": severity["medium"],
                "low_issues": severity["low"],
                "issues_by_rule": dict(rules),
                "files_with_issues": paths,
            },
            "analysis_results": findings,
            "fuzz_results": None,
            "recommendations": [],
        }

    def test_unadjudicated_high_and_critical_findings_never_emit_insecure(self) -> None:
        for severity in ("high", "critical"):
            with self.subTest(severity=severity):
                response = convert_report(
                    self.report([self.finding(severity=severity)]),
                    self.root,
                    SOURCE_COMMIT,
                    expected_file=self.source,
                )
                self.assertEqual(response["verdict"], "Needs changes")
                self.assertNotEqual(response["verdict"], "Insecure")
                self.assertEqual(response["vulnerability_count"], 1)
                self.assertEqual(response["issues"][0]["file"], "vulnerable.rs")
                self.assertEqual(response["issues"][0]["verification"], "unverified_tool_finding")
                self.assertEqual(response["issues"][0]["source"]["commit"], SOURCE_COMMIT)
                self.assertTrue(validate_response(response)["complete"])
                self.assertTrue(
                    validate_onchain_response(project_onchain_response(response))["complete"]
                )

    def test_medium_finding_maps_to_needs_changes(self) -> None:
        response = convert_report(self.report([self.finding(severity="medium")]), self.root, SOURCE_COMMIT)
        self.assertEqual(response["verdict"], "Needs changes")

    def test_empty_static_scan_never_maps_to_secure(self) -> None:
        response = convert_report(
            self.report([]), self.root, SOURCE_COMMIT, expected_file=self.source
        )
        self.assertEqual(response["verdict"], "Needs changes")
        self.assertEqual(response["vulnerability_count"], 0)
        self.assertIn("absence of findings is not proof of security", response["summary"])


    def test_rejects_code_snippet_that_does_not_match_anchored_source_line(self) -> None:
        finding = self.finding()
        finding["code_snippet"] = "balance -= amount;"
        with self.assertRaisesRegex(ValueError, "does not match the pinned source line"):
            convert_report(self.report([finding]), self.root, SOURCE_COMMIT)

    def test_rejects_code_snippet_without_line_number(self) -> None:
        finding = self.finding(line=None)
        finding["column"] = None
        with self.assertRaisesRegex(ValueError, "requires a line_number"):
            convert_report(self.report([finding]), self.root, SOURCE_COMMIT)

    def test_rejects_column_outside_anchored_source_line(self) -> None:
        finding = self.finding()
        finding["column"] = 999
        with self.assertRaisesRegex(ValueError, "column is outside the pinned source line"):
            convert_report(self.report([finding]), self.root, SOURCE_COMMIT)

    def test_rejects_finding_from_other_in_root_file_when_target_is_bound(self) -> None:
        other = self.root / "secure.rs"
        other.write_text("pub fn secure() {}\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "does not match the expected scan target"):
            convert_report(
                self.report([self.finding(path=other)]),
                self.root,
                SOURCE_COMMIT,
                expected_file=self.source,
            )

    def test_rejects_expected_file_outside_source_root(self) -> None:
        outside = self.base / "outside.rs"
        outside.write_text("pub fn outside() {}\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "inside source_root"):
            convert_report(self.report([]), self.root, SOURCE_COMMIT, expected_file=outside)

    def test_rejects_path_escape(self) -> None:
        outside = self.base / "outside.rs"
        outside.write_text("pub fn outside() {}\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "escapes the pinned source root"):
            convert_report(self.report([self.finding(path=outside)]), self.root, SOURCE_COMMIT)

    def test_rejects_line_outside_source_file(self) -> None:
        with self.assertRaisesRegex(ValueError, "outside the pinned source file"):
            convert_report(self.report([self.finding(line=99)]), self.root, SOURCE_COMMIT)

    def test_rejects_summary_count_drift(self) -> None:
        report = self.report([self.finding()])
        report["summary"]["total_issues"] = 2
        with self.assertRaisesRegex(ValueError, "summary mismatch for total_issues"):
            convert_report(report, self.root, SOURCE_COMMIT)

    def test_rejects_unknown_severity(self) -> None:
        with self.assertRaisesRegex(ValueError, "unsupported SolSec severity"):
            convert_report(self.report([self.finding(severity="blocker")]), self.root, SOURCE_COMMIT)

    def test_rejects_noncanonical_source_commit(self) -> None:
        with self.assertRaisesRegex(ValueError, "40-character lowercase Git SHA"):
            convert_report(self.report([self.finding()]), self.root, "not-a-commit")


if __name__ == "__main__":
    unittest.main()
