"""Exercise the actual polling CLI as its operator-owned snapshot changes."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from falsum.mission33_demo import build_demo


class Monitor(unittest.TestCase):
    def test_updated_snapshot_is_read_by_actual_cli(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "snapshot.json"
            p.write_text(json.dumps(build_demo(datetime.now(timezone.utc))), encoding="utf-8")
            cmd = [sys.executable, "-m", "falsum.mission33_soc", "--snapshot", str(p),
                   "--watch", "2", "--interval", "3"]
            with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                  text=True, env=os.environ.copy()) as proc:
                try:
                    first = json.loads(proc.stdout.readline())
                    replacement = p.with_suffix(".tmp")
                    replacement.write_text(json.dumps(build_demo(datetime.now(timezone.utc), patched=True)),
                                           encoding="utf-8")
                    replacement.replace(p)
                    stdout, stderr = proc.communicate(timeout=20)
                    self.assertEqual(proc.returncode, 0, stderr)
                    second = json.loads(stdout.strip())
                finally:
                    if proc.poll() is None:
                        proc.kill()
                        proc.communicate()
            def dep(result):
                return next(x for x in result["investigations"] if x["alert_id"] == "dependency")
            self.assertEqual(dep(first)["decision"], "PINNED_ADVISORY_APPLIES")
            self.assertEqual(dep(second)["decision"], "PINNED_ADVISORY_NOT_APPLICABLE")
            self.assertNotEqual(first["snapshot_sha256"], second["snapshot_sha256"])
            self.assertEqual((first["cycle"], second["cycle"]), (1, 2))
            self.assertFalse(second["security_clearance"])
            self.assertEqual(second["hunyuan"]["status"], "NOT_REQUESTED")


if __name__ == "__main__":
    unittest.main()
