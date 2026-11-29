#!/usr/bin/env python3
"""Apply a narrowly scoped SolSec reentrancy guard-release regression proposal.

This script is intentionally pinned to one upstream commit and fails closed if
its source anchors drift. It does not modify the upstream repository.
"""
from __future__ import annotations

import hashlib
import subprocess
import sys
from pathlib import Path

PINNED_COMMIT = "98df9dda6f5c1572c0cb785b3e2048b6a1be52da"


def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count != 1:
        raise SystemExit(
            f"refusing to patch: expected exactly one {label} anchor, found {count}"
        )
    return source.replace(old, new, 1)


def main() -> int:
    if len(sys.argv) != 2:
        raise SystemExit("usage: apply_phase5da_solsec_patch.py /path/to/solsec")
    root = Path(sys.argv[1]).resolve(strict=True)
    analyzer = root / "src" / "analyzer.rs"
    if not analyzer.is_file():
        raise SystemExit("refusing to patch: src/analyzer.rs is missing")

    revision = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    if revision != PINNED_COMMIT:
        raise SystemExit(
            f"refusing to patch unexpected SolSec revision {revision}; expected {PINNED_COMMIT}"
        )

    original = analyzer.read_text(encoding="utf-8")
    patched = original

    constructor = """impl ReentrancyRule {
    pub fn new() -> Self {
        Self
    }
}
"""
    constructor_with_helper = """impl ReentrancyRule {
    pub fn new() -> Self {
        Self
    }

    // A matching guard release after an external call is expected when the
    // same guard was set before the call. Do not classify that release alone
    // as a checks-effects-interactions violation.
    fn is_guard_release_after_call(
        check_line: &str,
        lines: &[&str],
        call_line: usize,
    ) -> bool {
        let statement = check_line
            .split("//")
            .next()
            .unwrap_or("")
            .trim()
            .trim_end_matches(';');
        let Some((lhs, rhs)) = statement.split_once('=') else {
            return false;
        };
        let lhs = lhs.trim();
        if rhs.trim() != "false"
            || !(lhs.ends_with(".is_locked") || lhs.ends_with(".is_processing"))
        {
            return false;
        }

        let start = call_line.saturating_sub(20);
        for prior_line in lines[start..call_line].iter().rev() {
            let prior_trimmed = prior_line.trim();
            if prior_trimmed.starts_with("pub fn ")
                || prior_trimmed.starts_with("fn ")
                || prior_trimmed.starts_with("pub async fn ")
                || prior_trimmed.starts_with("async fn ")
            {
                break;
            }

            let prior = prior_trimmed
                .split("//")
                .next()
                .unwrap_or("")
                .trim()
                .trim_end_matches(';');
            if prior.split_once('=').is_some_and(|(prior_lhs, prior_rhs)| {
                prior_lhs.trim() == lhs && prior_rhs.trim() == "true"
            }) {
                return true;
            }
        }
        false
    }
}
"""
    patched = replace_once(
        patched, constructor, constructor_with_helper, "ReentrancyRule constructor"
    )

    comment_anchor = """                    if trimmed.starts_with("//") || trimmed.is_empty() {
                        continue;
                    }

                    // Look for state modifications after invoke
"""
    comment_replacement = """                    if trimmed.starts_with("//") || trimmed.is_empty() {
                        continue;
                    }

                    if Self::is_guard_release_after_call(trimmed, &lines, line_num) {
                        continue;
                    }

                    // Look for state modifications after invoke
"""
    patched = replace_once(
        patched, comment_anchor, comment_replacement, "post-invoke scan loop"
    )

    test_anchor = """    #[tokio::test]
    async fn test_file_filtering() {
"""
    regression_test = """    #[test]
    fn test_reentrancy_rule_published_guarded_and_vulnerable_fixtures() {
        let rule = ReentrancyRule::new();
        let secure_code = include_str!("../examples/reentrancy/secure.rs");
        let vulnerable_code = include_str!("../examples/reentrancy/vulnerable.rs");

        let secure_results = rule.check(secure_code, Path::new("secure.rs")).unwrap();
        let vulnerable_results = rule
            .check(vulnerable_code, Path::new("vulnerable.rs"))
            .unwrap();

        assert!(
            secure_results.is_empty(),
            "matching pre-call guard releases should not trigger reentrancy findings: {secure_results:?}"
        );
        assert_eq!(
            vulnerable_results.len(),
            4,
            "post-call balance/counter mutations must remain detectable: {vulnerable_results:?}"
        );
    }

    #[tokio::test]
    async fn test_file_filtering() {
"""
    patched = replace_once(
        patched, test_anchor, regression_test, "upstream test insertion"
    )

    if patched == original:
        raise SystemExit("refusing to write an empty patch")
    analyzer.write_text(patched, encoding="utf-8", newline="\n")

    print(
        "PHASE5DA_PATCH_APPLIED "
        f"source_sha256={hashlib.sha256(original.encode('utf-8')).hexdigest()} "
        f"patched_sha256={hashlib.sha256(patched.encode('utf-8')).hexdigest()}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
