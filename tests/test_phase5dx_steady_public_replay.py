from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


BRANCH = "feat/phase5dx-steady-solana-public-replay-20261130"
ROOT = Path(__file__).resolve().parents[1]


class Phase5DXSteadyPublicReplayTests(unittest.TestCase):
    def test_live_steady_and_solana_replay_on_designated_pr_only(self) -> None:
        if (
            os.environ.get("GITHUB_ACTIONS") != "true"
            or os.environ.get("GITHUB_EVENT_NAME") != "pull_request"
            or os.environ.get("GITHUB_HEAD_REF") != BRANCH
            or sys.version_info[:2] != (3, 11)
        ):
            self.skipTest("live external replay is scoped to the designated PR and Python 3.11")

        with tempfile.TemporaryDirectory(prefix="phase5dx-") as temp:
            temp_path = Path(temp)
            (temp_path / "package.json").write_text('{"private":true}\n', encoding="utf-8")
            install = subprocess.run(
                [
                    "npm", "install", "--prefix", str(temp_path),
                    "--no-save", "--package-lock=false", "--ignore-scripts",
                    "--no-audit", "--no-fund", "viem@2.58.6",
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                timeout=180,
                check=False,
            )
            self.assertEqual(install.returncode, 0, "pinned viem installation failed")

            report_path = temp_path / "phase5dx-steady-public-replay.json"
            env = os.environ.copy()
            env["PHASE5DX_VIEM_ROOT"] = str(temp_path)
            env["PHASE5DX_REPORT_PATH"] = str(report_path)
            run = subprocess.run(
                ["node", str(ROOT / "scripts" / "phase5dx_steady_public_replay.mjs")],
                cwd=ROOT,
                env=env,
                capture_output=True,
                text=True,
                timeout=180,
                check=False,
            )
            self.assertEqual(
                run.returncode,
                0,
                f"live replay failed with sanitized output: {(run.stderr or run.stdout)[-500:]}",
            )
            self.assertTrue(report_path.is_file(), "sanitized report was not written")
            report = json.loads(report_path.read_text(encoding="utf-8"))

            self.assertEqual(report["status"], "PASS")
            self.assertGreater(report["ledger"]["entries"], 0)
            self.assertEqual(
                report["ledger"]["current_memos_verified"],
                report["ledger"]["entries"],
            )
            self.assertEqual(
                report["ledger"]["first_memos_verified"],
                report["ledger"]["entries"],
            )
            self.assertEqual(
                report["ledger"]["settlement_memos_verified"],
                report["ledger"]["settled"],
            )
            self.assertEqual(
                report["ledger"]["settlement_links_verified"],
                report["ledger"]["settled"],
            )
            self.assertEqual(report["ledger"]["signature_failures"], 0)
            self.assertEqual(report["ledger"]["linkage_failures"], 0)
            self.assertEqual(report["solana"]["slot"], 475692597)
            self.assertTrue(report["solana"]["finalized"])
            self.assertTrue(report["solana"]["meta_err_null"])
            self.assertTrue(report["solana"]["transaction_signature_present"])

            print("PHASE5DX_SANITIZED_REPORT " + json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    unittest.main()
