import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from falsum.phase5ct_hartel_preflight import PreflightError, inspect_archive


class Phase5CTArchivePreflightTests(unittest.TestCase):
    def _protocol(self, root: Path) -> Path:
        path = root / "protocol.json"
        path.write_text(json.dumps({
            "phase": "5CT",
            "candidate_inference_allowed": False,
            "dataset": {"figshare_file_id": 54246065},
            "paper_reported_counts": {"labeled_reviews": 1298, "security_related": 246},
        }), encoding="utf-8")
        return path

    def test_inspects_readme_and_lists_data_without_leaking_review_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = root / "fixture.zip"
            with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                zf.writestr("material/README.md", "Dataset instructions. 1,298 labels; 246 security-related.")
                zf.writestr("material/labeled_reviews.csv", "comment,label\nPRIVATE REVIEW TEXT,security\n")
            manifest = inspect_archive(
                archive,
                root / "out" / "README.md",
                protocol_path=self._protocol(root),
                minimum_archive_bytes=0,
            )
            serialized = json.dumps(manifest)
            self.assertEqual(manifest["status"], "ARCHIVE_PREFLIGHT_ONLY_NO_ROW_INGESTION")
            self.assertEqual(manifest["archive"]["data_candidate_count"], 1)
            self.assertTrue(manifest["archive"]["readme_mentions_1298"])
            self.assertTrue(manifest["archive"]["readme_mentions_246"])
            self.assertFalse(manifest["candidate_inference_performed"])
            self.assertFalse(manifest["raw_review_text_extracted"])
            self.assertNotIn("PRIVATE REVIEW TEXT", serialized)
            self.assertNotIn("PRIVATE REVIEW TEXT", (root / "out" / "README.md").read_text(encoding="utf-8"))

    def test_rejects_archive_without_readme(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = root / "missing-readme.zip"
            with zipfile.ZipFile(archive, "w") as zf:
                zf.writestr("data.csv", "label\nsecurity\n")
            with self.assertRaisesRegex(PreflightError, "no README"):
                inspect_archive(
                    archive,
                    root / "README.md",
                    protocol_path=self._protocol(root),
                    minimum_archive_bytes=0,
                )

    def test_rejects_path_traversal_before_reading_members(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = root / "unsafe.zip"
            with zipfile.ZipFile(archive, "w") as zf:
                zf.writestr("README.md", "instructions")
                zf.writestr("../outside.csv", "secret")
            with self.assertRaisesRegex(PreflightError, "unsafe archive member"):
                inspect_archive(
                    archive,
                    root / "README.md",
                    protocol_path=self._protocol(root),
                    minimum_archive_bytes=0,
                )

    def test_rejects_candidate_inference_enabled_protocol(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = root / "fixture.zip"
            with zipfile.ZipFile(archive, "w") as zf:
                zf.writestr("README.md", "instructions")
                zf.writestr("data.csv", "label\nsecurity\n")
            protocol = self._protocol(root)
            data = json.loads(protocol.read_text(encoding="utf-8"))
            data["candidate_inference_allowed"] = True
            protocol.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaisesRegex(PreflightError, "safety gate"):
                inspect_archive(
                    archive,
                    root / "README.md",
                    protocol_path=protocol,
                    minimum_archive_bytes=0,
                )


if __name__ == "__main__":
    unittest.main()
