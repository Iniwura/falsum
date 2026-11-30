#!/usr/bin/env python3
"""Separate local-only ResQ build diagnostic; never deploy or export keys."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import phase5dk_resq_anchor_build as dk
from scripts import phase5dl_resq_anchor_workspace_build as dl
from scripts import phase5dm_resq_anchor_rust100_build as dm
from scripts import phase5dn_resq_anchor_rc4_build as dn

PROGRAMS = {
    "resq_delivery": ("resq-delivery", "DeL1v3ry111111111111111111111111111111111111"),
    "resq_airspace": ("resq-airspace", "A1rSpAcE111111111111111111111111111111111111"),
    "resq_gating": ("resq-gating", "GaT1ngA1rSpAcE111111111111111111111111111111"),
}
BASE58 = re.compile(r"[1-9A-HJ-NP-Za-km-z]{32,44}")
CONFIG = Path("Anchor.toml")
ALLOWED = {"Anchor.toml", *(f"{crate}/src/lib.rs" for crate, _ in PROGRAMS.values())}


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def call(args, cwd, env, timeout=120):
    return subprocess.run(args, cwd=cwd, env=env, capture_output=True,
                          text=True, encoding="utf-8", errors="replace",
                          timeout=timeout, check=False)


def tracked_state(repo, env):
    result = call(["git", "diff", "--name-only", "HEAD"], repo, env)
    check(result.returncode == 0, "cannot inspect tracked diff")
    return set(result.stdout.splitlines())


def rebind(repo, env):
    deploy = repo / "target" / "deploy"
    check(not deploy.exists(), "unexpected preexisting deploy directory")
    deploy.mkdir(parents=True, mode=0o700)
    original_config = (repo / CONFIG).read_text()
    config = original_config
    parsed = tomllib.loads(config)
    check(str(parsed["provider"]["cluster"]).lower() == "localnet",
          "provider cluster is not localnet")
    public_keys = set()
    for name, (crate, old) in PROGRAMS.items():
        key = deploy / f"{name}-keypair.json"
        result = call(["solana-keygen", "new", "--no-bip39-passphrase",
                       "--silent", "--outfile", str(key)], repo, env)
        check(result.returncode == 0 and key.is_file() and not key.is_symlink(),
              "ephemeral key generation failed")
        key.chmod(0o600)
        try:
            key_bytes = json.loads(key.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            raise RuntimeError("ephemeral keypair file is not valid JSON") from None
        check(
            isinstance(key_bytes, list) and len(key_bytes) == 64
            and all(type(value) is int and 0 <= value <= 255 for value in key_bytes),
            "ephemeral keypair file does not contain a valid 64-byte Solana keypair",
        )
        del key_bytes
        result = call(["solana-keygen", "pubkey", str(key)], repo, env)
        new = result.stdout.strip()
        check(result.returncode == 0 and BASE58.fullmatch(new) and new != old
              and new not in public_keys, "invalid ephemeral identity")
        public_keys.add(new)
        source = repo / crate / "src/lib.rs"
        text = source.read_text()
        needle = f'declare_id!("{old}");'
        check(text.count(needle) == 1, "original declaration not unique")
        source.write_text(text.replace(needle, f'declare_id!("{new}");'))
        old_line = f'{name} = "{old}"'
        check(config.count(old_line) == 2, "cluster entry not unique per cluster")
        config = config.replace(old_line, f'{name} = "{new}"')
        check(tomllib.loads(config)["programs"]["localnet"][name] == new
              and tomllib.loads(config)["programs"]["devnet"][name] == new,
              "cluster identity mismatch")
        check(source.read_text().count(f'declare_id!("{new}");') == 1,
              "source identity mismatch")
    (repo / CONFIG).write_text(config)
    check(tracked_state(repo, env) == ALLOWED, "unexpected identity patch paths")
    return len(public_keys)


def observe(repo, env, temporary):
    metadata = call(["cargo", "metadata", "--no-deps", "--format-version", "1",
                     "--locked"], repo, env)
    check(metadata.returncode == 0, "locked metadata preflight failed")
    before = {name: hashlib.sha256((repo / name).read_bytes()).hexdigest()
              for name in ALLOWED | {"Cargo.lock"}}
    # Keep normal key checks enabled. Do not run deployment or validator.
    try:
        result = call(["anchor", "build"], repo, env, timeout=3600)
        status = result.returncode
        log = result.stdout + "\n" + result.stderr
    except subprocess.TimeoutExpired as exc:
        status = None
        def decode(value):
            return value.decode("utf-8", "replace") if isinstance(value, bytes) else (value or "")
        log = decode(exc.stdout) + "\n" + decode(exc.stderr)
    after = {name: hashlib.sha256((repo / name).read_bytes()).hexdigest()
             for name in before}
    binaries = {}
    for name in PROGRAMS:
        file = repo / "target" / "deploy" / f"{name}.so"
        if file.is_file() and not file.is_symlink():
            with file.open("rb") as stream:
                magic = stream.read(4)
            if magic == b"\x7fELF" and file.stat().st_size > 64:
                binaries[name] = {"size_bytes": file.stat().st_size,
                                  "sha256": hashlib.sha256(file.read_bytes()).hexdigest()}
    unchanged = before == after and tracked_state(repo, env) == ALLOWED
    return {"exit_code": status, "expected_binary_count": 3,
            "verified_elf_count": len(binaries), "binaries": binaries,
            "source_and_lock_unchanged_during_build": unchanged,
            "diagnostic_tail": dm._diagnostics(log, temporary),
            "classification": ("LOCAL_IDENTITY_BUILD_SUCCEEDED"
                               if status == 0 and len(binaries) == 3 and unchanged
                               else "LOCAL_IDENTITY_BUILD_INCONCLUSIVE_OR_BLOCKED")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    check(not args.output.exists() and not args.output.is_symlink(), "output must be fresh")
    toolchain = dn.verify_toolchain()
    check(toolchain["sbf_platform_tools"] == "1.52", "platform tools mismatch")
    with tempfile.TemporaryDirectory(prefix="falsum-local-identity-") as tmp:
        temporary = Path(tmp)
        repo = dk._clone_source(temporary, "local-identity")
        dl._apply_combined_patch(repo, ROOT / dn.WORKSPACE_PATCH_PATH)
        env = os.environ.copy()
        env["ANCHOR_WALLET"] = str(temporary / "no-wallet.json")
        env["SOLANA_CONFIG_FILE"] = str(temporary / "empty-config.yml")
        Path(env["SOLANA_CONFIG_FILE"]).write_text("")
        count = rebind(repo, env)
        result = observe(repo, env, temporary)
        report = {"scope": "modified disposable local identity build only",
                  "source_commit": dk.SOURCE_COMMIT, "toolchain": toolchain,
                  "ephemeral_identity_checks_passed": count,
                  "normal_anchor_key_check_enabled": True,
                  "deployment": False, "transactions": False,
                  "original_identity_build_proven": False,
                  "runtime_correctness_proven": False,
                  "independent_adoption": False, **result}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x") as out:
        json.dump(report, out, indent=2, sort_keys=True)
        out.write("\n")
    print(json.dumps({k: report[k] for k in ("classification", "exit_code",
          "verified_elf_count", "ephemeral_identity_checks_passed")}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
