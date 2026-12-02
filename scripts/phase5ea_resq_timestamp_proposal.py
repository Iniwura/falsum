#!/usr/bin/env python3
"""Read-only pinned ResQ timestamp arithmetic proposal; no deployment or upstream writes."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import urllib.request
import difflib

COMMIT = "76ac2d3765b7d5defa403c1b141e898782b4c923"
SOURCES = [
    ("resq-airspace/src/instructions/record_crossing.rs", "5a9e3edb634ad745c0d4cfa35fb6141d16791f8a", "crossed_at", "AirspaceError"),
    ("resq-delivery/src/instructions/record_delivery.rs", "2ed3c7a5c79d9474451115f6f76dc93f018417c7", "delivered_at", "DeliveryError"),
]

def git_blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()

def replace_once(source, old, new):
    if source.count(old) != 1:
        raise ValueError("source anchor missing or ambiguous")
    return source.replace(old, new, 1)

def proposal(source, arg, error):
    # Keep existing validation order and ordinary failure codes.
    result = replace_once(source, "clock.unix_timestamp - 300",
                          "clock.unix_timestamp.checked_sub(300).ok_or(" + error + "::InvalidTimestamp)?")
    result = replace_once(result, "clock.unix_timestamp + 60",
                          "clock.unix_timestamp.checked_add(60).ok_or(" + error + "::InvalidTimestamp)?")
    anchor = f"require!({arg} > 0, {error}::InvalidTimestamp);"
    start = result.index(anchor)
    end = result.index("    );", result.index(f"{error}::TimestampInFuture", start)) + len("    );")
    return result, result[start:end]

def main():
    patches = []
    blocks = []
    for name, expected, arg, error in SOURCES:
        url = f"https://raw.githubusercontent.com/resq-software/programs/{COMMIT}/{name}"
        with urllib.request.urlopen(url, timeout=30) as response:
            raw = response.read(100001)
        if len(raw) > 100000 or git_blob(raw) != expected:
            raise ValueError(f"pinned source mismatch: {name}")
        source = raw.decode("utf-8")
        patched, predicate = proposal(source, arg, error)
        patches.extend(difflib.unified_diff(source.splitlines(True), patched.splitlines(True),
                      fromfile="a/" + name, tofile="b/" + name))
        blocks.append(f"fn {arg}(now: i64, {arg}: i64) -> Result<(), {error}> {{\n"
                      f"let clock = Clock {{ unix_timestamp: now }};\n{predicate}\nOk(())\n}}\n")
    # Compile the actual extracted proposed timestamp predicates, not a Python approximation.
    # Minimal stubs model only require! and the error values; no claim of Anchor runtime compilation.
    rust = """struct Clock { unix_timestamp: i64 }
#[derive(Debug, PartialEq, Eq)]
enum AirspaceError { InvalidTimestamp, TimestampTooOld, TimestampInFuture }
#[derive(Debug, PartialEq, Eq)]
enum DeliveryError { InvalidTimestamp, TimestampTooOld, TimestampInFuture }
macro_rules! require { ($cond:expr, $err:expr) => { if !$cond { return Err($err); } }; }
""" + "\n".join(blocks)
    for _, _, fn, error in SOURCES:
        rust += f"""
#[test] fn {fn}_normal_boundaries() {{
    let now=1_800_000_000i64;
    assert_eq!({fn}(now, now-301), Err({error}::TimestampTooOld));
    assert_eq!({fn}(now, now-300), Ok(()));
    assert_eq!({fn}(now, now), Ok(()));
    assert_eq!({fn}(now, now+60), Ok(()));
    assert_eq!({fn}(now, now+61), Err({error}::TimestampInFuture));
    assert_eq!({fn}(now, 0), Err({error}::InvalidTimestamp));
    assert_eq!({fn}(now, -1), Err({error}::InvalidTimestamp));
}}
#[test] fn {fn}_extreme_clock() {{
    assert_eq!({fn}(i64::MIN, 1), Err({error}::InvalidTimestamp));
    assert_eq!({fn}(i64::MIN+299, 1), Err({error}::InvalidTimestamp));
    assert_eq!({fn}(i64::MIN+300, 1), Err({error}::TimestampInFuture));
    assert_eq!({fn}(i64::MAX, i64::MAX), Err({error}::InvalidTimestamp));
    assert_eq!({fn}(i64::MAX-59, i64::MAX), Err({error}::InvalidTimestamp));
    assert_eq!({fn}(i64::MAX-60, i64::MAX), Ok(()));
}}
"""
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        src = root / "predicates.rs"
        src.write_text(rust, encoding="utf-8")
        for opt in ("yes", "no"):
            exe = root / ("probe-" + opt)
            subprocess.run(["rustc", "--test", "--edition=2021", "-C", "overflow-checks=" + opt, str(src), "-o", str(exe)], check=True, timeout=60)
            subprocess.run([str(exe), "--test-threads=1"], check=True, timeout=60)
    print("".join(patches))
    print(json.dumps({"classification": "PINNED_TIMESTAMP_PREDICATE_PATCH_PROPOSAL",
                      "sources_authenticated": 2, "arithmetic_sites": 4,
                      "test_functions_per_mode": 4, "assertions_per_mode": 26,
                      "overflow_check_modes": ["yes", "no"],
                      "source_commit": COMMIT, "upstream_modified": False,
                      "anchor_runtime_verified": False, "exploitability_demonstrated": False,
                      "independent_review": False, "security_clearance": False}, sort_keys=True))

if __name__ == "__main__":
    main()
