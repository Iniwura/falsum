import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from scripts import phase5dx_resq_local_identity_build as dx


class LocalIdentityTests(unittest.TestCase):
    def fixture(self, repo):
        config = '[provider]\ncluster = "Localnet"\n'
        for cluster in ("localnet", "devnet"):
            config += f"\n[programs.{cluster}]\n"
            for name, (crate, old) in dx.PROGRAMS.items():
                config += f'{name} = "{old}"\n'
                path = repo / crate / "src/lib.rs"
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(f'declare_id!("{old}");\n// unchanged control\n')
        (repo / "Anchor.toml").write_text(config)
        (repo / "Cargo.lock").write_text("frozen")

    def test_preexisting_deploy_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "target/deploy").mkdir(parents=True)
            with self.assertRaisesRegex(RuntimeError, "preexisting"):
                dx.rebind(repo, {})

    def test_rebind_only_declared_identities(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            self.fixture(repo)
            identities = iter(["2"*43, "3"*43, "4"*43])
            def mock_call(args, *unused, **kwargs):
                if args[1] == "new":
                    import json
                    Path(args[-1]).write_text(json.dumps([0] * 64))
                    return subprocess.CompletedProcess(args, 0, "", "")
                return subprocess.CompletedProcess(args, 0, next(identities), "")
            with patch.object(dx, "call", side_effect=mock_call), patch.object(
                dx, "tracked_state", return_value=dx.ALLOWED
            ):
                self.assertEqual(dx.rebind(repo, {}), 3)
            for i, (name, (crate, old)) in enumerate(dx.PROGRAMS.items(), 2):
                self.assertEqual((repo / crate / "src/lib.rs").read_text(),
                                 f'declare_id!("{str(i)*43}");\n// unchanged control\n')
                self.assertEqual((repo / "Anchor.toml").read_text().count(f'{name} = "{str(i)*43}"'), 2)

    def test_malformed_ephemeral_keypair_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            self.fixture(repo)
            def mock_call(args, *unused, **kwargs):
                if args[1] == "new":
                    Path(args[-1]).write_text("not-json")
                    return subprocess.CompletedProcess(args, 0, "", "")
                self.fail("pubkey must not be queried for malformed keypair")
            with patch.object(dx, "call", side_effect=mock_call):
                with self.assertRaisesRegex(RuntimeError, "valid JSON"):
                    dx.rebind(repo, {})

    def test_zero_exit_without_binaries_not_success(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            self.fixture(repo)
            with patch.object(dx, "call", return_value=subprocess.CompletedProcess([], 0, "", "")), patch.object(
                dx, "tracked_state", return_value=dx.ALLOWED
            ):
                report = dx.observe(repo, {}, repo)
            self.assertEqual(report["verified_elf_count"], 0)
            self.assertNotEqual(report["classification"], "LOCAL_IDENTITY_BUILD_SUCCEEDED")

    def test_three_binary_control_and_normal_build_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            self.fixture(repo)
            deploy = repo / "target/deploy"
            deploy.mkdir(parents=True)
            for name in dx.PROGRAMS:
                (deploy / f"{name}.so").write_bytes(b"\x7fELF" + bytes(100))
            with patch.object(dx, "call", return_value=subprocess.CompletedProcess([], 0, "", "")) as call, patch.object(
                dx, "tracked_state", return_value=dx.ALLOWED
            ):
                report = dx.observe(repo, {}, repo)
            self.assertEqual(report["verified_elf_count"], 3)
            self.assertEqual(report["classification"], "LOCAL_IDENTITY_BUILD_SUCCEEDED")
            self.assertEqual(call.call_args_list[-1].args[0], ["anchor", "build"])


if __name__ == "__main__":
    unittest.main()
