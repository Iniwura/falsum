from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from falsum.phase5ds_foundation_release_lock import (
    load_release_lock,
    verify_foundation_release_assets,
    verify_parent_protocol_blob,
)


class Phase5DSFoundationReleaseLockTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.manifest = self.root / "foundation.json"
        self.tokenizer = self.root / "tokenizer.json"
        self.sums = self.root / "SHA256SUMS"
        self.lock_path = self.root / "release-lock.json"
        self.tokenizer_bytes = b'{"version":"test-tokenizer","model":{"vocab":{}}}'
        self.tokenizer_hash = hashlib.sha256(self.tokenizer_bytes).hexdigest()
        self.manifest_bytes = json.dumps(
            {"tokenizer_sha256": self.tokenizer_hash}, sort_keys=True
        ).encode("utf-8")
        self.manifest_hash = hashlib.sha256(self.manifest_bytes).hexdigest()
        self.tokenizer.write_bytes(self.tokenizer_bytes)
        self.manifest.write_bytes(self.manifest_bytes)
        self.sums.write_text(
            f"{self.manifest_hash}  foundation.json\n"
            f"{self.tokenizer_hash}  tokenizer.json\n",
            encoding="utf-8",
        )
        self.lock = {
            "schema_version": 2,
            "parent_protocol": {
                "path": "data/phase5ds-minicheck-tokenizer-protocol.json",
                "git_blob_sha1": "a" * 40,
            },
            "foundation_release": {
                "expected_sha256": {
                    "foundation.json": self.manifest_hash,
                    "tokenizer.json": self.tokenizer_hash,
                }
            },
        }
        self.write_lock()

    def tearDown(self):
        self.temp.cleanup()

    def write_lock(self):
        self.lock_path.write_text(
            json.dumps(self.lock, sort_keys=True), encoding="utf-8"
        )

    def test_valid_release_assets_match_independent_lock(self):
        lock, lock_hash = load_release_lock(self.lock_path)
        self.assertEqual(len(lock_hash), 64)
        report = verify_foundation_release_assets(
            lock, self.manifest, self.tokenizer, self.sums
        )
        self.assertEqual(report["status"], "PASS")
        self.assertEqual(report["actual_sha256"]["foundation.json"], self.manifest_hash)
        self.assertEqual(report["actual_sha256"]["tokenizer.json"], self.tokenizer_hash)

    def test_manifest_drift_fails_even_if_checksum_file_is_updated(self):
        self.manifest.write_text('{"tokenizer_sha256":"different"}', encoding="utf-8")
        changed_hash = hashlib.sha256(self.manifest.read_bytes()).hexdigest()
        self.sums.write_text(
            f"{changed_hash}  foundation.json\n"
            f"{self.tokenizer_hash}  tokenizer.json\n",
            encoding="utf-8",
        )
        with self.assertRaisesRegex(ValueError, "SHA256SUMS value differs from frozen release lock for foundation.json"):
            verify_foundation_release_assets(
                self.lock, self.manifest, self.tokenizer, self.sums
            )

    def test_tokenizer_drift_cannot_be_authorized_by_updated_checksum_file(self):
        changed = b'{"version":"changed-tokenizer"}'
        self.tokenizer.write_bytes(changed)
        changed_hash = hashlib.sha256(changed).hexdigest()
        self.sums.write_text(
            f"{self.manifest_hash}  foundation.json\n"
            f"{changed_hash}  tokenizer.json\n",
            encoding="utf-8",
        )
        with self.assertRaisesRegex(ValueError, "SHA256SUMS value differs from frozen release lock for tokenizer.json"):
            verify_foundation_release_assets(
                self.lock, self.manifest, self.tokenizer, self.sums
            )

    def test_changed_checksum_file_cannot_redefine_frozen_hashes(self):
        self.sums.write_text(
            f"{'0' * 64}  foundation.json\n"
            f"{self.tokenizer_hash}  tokenizer.json\n",
            encoding="utf-8",
        )
        with self.assertRaisesRegex(ValueError, "SHA256SUMS value differs from frozen release lock"):
            verify_foundation_release_assets(
                self.lock, self.manifest, self.tokenizer, self.sums
            )

    def test_manifest_tokenizer_field_must_match_frozen_tokenizer(self):
        self.manifest.write_text(
            '{"tokenizer_sha256":"' + "0" * 64 + '"}', encoding="utf-8"
        )
        changed_manifest_hash = hashlib.sha256(self.manifest.read_bytes()).hexdigest()
        self.sums.write_text(
            f"{changed_manifest_hash}  foundation.json\n"
            f"{self.tokenizer_hash}  tokenizer.json\n",
            encoding="utf-8",
        )
        self.lock["foundation_release"]["expected_sha256"]["foundation.json"] = changed_manifest_hash
        with self.assertRaisesRegex(ValueError, "manifest_tokenizer_digest"):
            verify_foundation_release_assets(
                self.lock, self.manifest, self.tokenizer, self.sums
            )

    def test_missing_duplicate_extra_and_malformed_checksum_entries_fail(self):
        cases = [
            (f"{self.manifest_hash}  foundation.json\n", "missing required entries"),
            (
                f"{self.manifest_hash}  foundation.json\n"
                f"{self.manifest_hash}  foundation.json\n"
                f"{self.tokenizer_hash}  tokenizer.json\n",
                "duplicate SHA256SUMS entry",
            ),
            (
                f"{self.manifest_hash}  foundation.json\n"
                f"{self.tokenizer_hash}  tokenizer.json\n"
                f"{'0' * 64}  extra.bin\n",
                "unexpected SHA256SUMS filename",
            ),
            ("not-a-checksum-line\n", "malformed SHA256SUMS entry"),
        ]
        for content, message in cases:
            with self.subTest(message=message):
                self.sums.write_text(content, encoding="utf-8")
                with self.assertRaisesRegex(ValueError, message):
                    verify_foundation_release_assets(
                        self.lock, self.manifest, self.tokenizer, self.sums
                    )

    def test_lock_requires_exact_files_and_valid_digests(self):
        self.lock["foundation_release"]["expected_sha256"]["extra.bin"] = "0" * 64
        self.write_lock()
        with self.assertRaisesRegex(ValueError, "must pin exactly"):
            load_release_lock(self.lock_path)

    def test_parent_protocol_git_blob_is_verified(self):
        repo = self.root / "repo"
        repo.mkdir()
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        subprocess.run(["git", "-C", str(repo), "config", "user.email", "test@example.invalid"], check=True)
        subprocess.run(["git", "-C", str(repo), "config", "user.name", "Test"], check=True)
        parent = repo / "data/phase5ds-minicheck-tokenizer-protocol.json"
        parent.parent.mkdir(parents=True)
        parent.write_text("immutable protocol\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-qm", "fixture"], check=True)
        blob = subprocess.check_output(
            ["git", "-C", str(repo), "rev-parse", "HEAD:data/phase5ds-minicheck-tokenizer-protocol.json"],
            text=True,
        ).strip()
        self.lock["parent_protocol"]["git_blob_sha1"] = blob
        self.write_lock()
        lock, _ = load_release_lock(self.lock_path)
        self.assertEqual(verify_parent_protocol_blob(lock, repo), blob)
        parent.write_text("changed protocol\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-qm", "change parent"], check=True)
        with self.assertRaisesRegex(ValueError, "differs from frozen release-lock provenance"):
            verify_parent_protocol_blob(lock, repo)


if __name__ == "__main__":
    unittest.main()
