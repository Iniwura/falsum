import copy
from datetime import datetime, timezone
from io import BytesIO
import json
from pathlib import Path
import tempfile
import unittest
from urllib import error as urlerror
from unittest.mock import patch

from falsum import mission33_soc as soc

NOW = datetime(2026, 12, 3, 18, tzinfo=timezone.utc)
STAMP = NOW.isoformat()
REFERENCE = "GHSA-wf5p-g6vw-rhxx"


def snapshot():
    return {"schema": "falsum.soc.snapshot.v1", "classification": "CONSTRUCTED_DEMO", "observed_at": STAMP,
            "assets": [
                {"id": "gateway", "components": [{"ecosystem": "npm", "package": "axios", "version": "1.5.0"}],
                 "domains": ["example.test"], "services": ["api"]},
                {"id": "patched", "components": [{"ecosystem": "npm", "package": "axios", "version": "1.6.0"}]},
            ],
            "alerts": [{"id": "vuln", "kind": "vulnerability", "ecosystem": "npm", "package": "axios",
                        "reference": REFERENCE},
                       {"id": "domain", "kind": "suspicious_domain", "domain": "EXAMPLE.test."},
                       {"id": "infra", "kind": "infrastructure", "service": "api", "observations": [
                           {"http_status": 503, "source": "health", "observed_at": STAMP},
                           {"http_status": 502, "source": "health", "observed_at": "2026-12-03T17:59:00+00:00"}]}],
            "indicators": [{"domain": "example.test", "source": "constructed-watchlist", "observed_at": STAMP}]}


def run(value):
    return soc.investigate(value, now=NOW)


class SOC(unittest.TestCase):
    def test_real_pinned_source_constructed_inventory(self):
        result = run(snapshot())
        v = next(x for x in result["investigations"] if x["alert_id"] == "vuln")
        self.assertEqual(v["decision"], "PINNED_ADVISORY_APPLIES")
        self.assertEqual(v["affected_system_candidates"], ["gateway"])
        self.assertEqual([x["evidence"]["decision"] for x in v["matches"]],
                         ["VERIFIED_APPLICABLE", "VERIFIED_INAPPLICABLE"])
        self.assertFalse(result["advisory_freshness_verified"])
        self.assertFalse(result["security_clearance"])

    def test_patch_changes_next_cycle(self):
        v = snapshot()
        v["assets"][0]["components"][0]["version"] = "1.6.0"
        result = run(v)
        self.assertEqual(next(x for x in result["investigations"] if x["alert_id"] == "vuln")["decision"],
                         "PINNED_ADVISORY_NOT_APPLICABLE")

    def test_unknown_reference_held(self):
        v = snapshot()
        v["alerts"][0]["reference"] = "GHSA-zzzz-zzzz-zzzz"
        self.assertEqual(next(x for x in run(v)["investigations"] if x["alert_id"] == "vuln")["decision"], "HOLD")

    def test_stale_and_future_snapshot_rejected(self):
        for stamp in ("2026-12-01T18:00:00Z", "2026-12-04T18:00:00Z"):
            v = snapshot()
            v["observed_at"] = stamp
            with self.assertRaises(ValueError):
                run(v)

    def test_telegraph_contradiction_and_scope_mismatch(self):
        v = snapshot()
        v["alerts"][0]["telegraph"] = {"intent": "SECURITY_REVIEW_GENERAL",
            "input": {"target": "Review axios 1.5.0 for " + REFERENCE + " applicability"},
            "result": {"verdict": "Secure", "vulnerability_count": 0, "issues": [], "summary": "No issue"}}
        m = next(x for x in run(v)["investigations"] if x["alert_id"] == "vuln")["matches"]
        self.assertEqual(m[0]["telegraph"]["status"], "CONTRADICTED_SCOPED_APPLICABILITY")
        self.assertEqual(m[1]["telegraph"]["status"], "HOLD_TARGET_MISMATCH")
        self.assertFalse(m[0]["telegraph"]["purchase_authenticated"])

    def test_domain_and_infra_are_observations_not_root_cause(self):
        result = {x["alert_id"]: x for x in run(snapshot())["investigations"]}
        self.assertEqual(result["domain"]["decision"], "OPERATOR_INDICATOR_MATCH")
        self.assertFalse(result["domain"]["malicious_domain_confirmed"])
        self.assertEqual(result["infra"]["decision"], "OPERATOR_REPORTED_REPEATED_5XX")
        self.assertFalse(result["infra"]["root_cause_confirmed"])

    def test_missing_indicator_and_duplicate_timestamp_held(self):
        v = snapshot()
        v["indicators"] = []
        v["alerts"][2]["observations"][1]["observed_at"] = STAMP
        result = {x["alert_id"]: x for x in run(v)["investigations"]}
        self.assertEqual(result["domain"]["decision"], "HOLD")
        self.assertEqual(result["infra"]["decision"], "HOLD")

    def test_model_only_reorders_same_priority_and_data_minimized(self):
        report = run(snapshot())
        safe = json.dumps(soc.model_input(report))
        for secret in ("gateway", "example.test", "axios", REFERENCE, "patched"):
            self.assertNotIn(secret, safe)
        self.assertEqual(soc.validate_model_order({"order": [1, 0, 2]}, report), [1, 0, 2])
        for bad in ({"order": [2, 0, 1]}, {"order": [0, 0, 2]}, {"order": [True, 0, 2]}):
            with self.assertRaises(ValueError):
                soc.validate_model_order(bad, report)

    def test_model_response_mock_not_live(self):
        report = run(snapshot())
        raw = json.dumps({"model": "hy3", "choices": [{"finish_reason": "stop", "message": {"content": '{"order":[0,1,2]}'}}]}).encode()
        with patch.object(soc.request, "build_opener") as opener:
            opener.return_value.open.return_value.__enter__.return_value.read.return_value = raw
            result = soc.hunyuan(report, region="international", model="hy3", key="mock-only")
            req = opener.return_value.open.call_args.args[0]
            self.assertEqual(req.full_url, "https://tokenhub-intl.tencentcloudmaas.com/v1/chat/completions")
            payload = json.loads(req.data)
            self.assertEqual(payload["model"], "hy3")
            self.assertEqual(payload["messages"][0]["role"], "user")
            self.assertEqual(payload["stream"], False)
            self.assertEqual(payload["max_tokens"], 2048)
            self.assertEqual(req.get_header("Authorization"), "Bearer mock-only")
        self.assertEqual(result["status"], "LIVE_MODEL_ORDER_VALIDATED")
        self.assertFalse(result["authority"])

    def test_http_error_captures_only_sanitized_business_code(self):
        report = run(snapshot())
        raw = json.dumps({"error": {"code": 400002, "message": "do not retain this",
                                     "message_zh": "不要保留此内容", "request_id": "private-id"}}).encode()
        http_error = urlerror.HTTPError(
            "https://tokenhub-intl.tencentcloudmaas.com/v1/chat/completions", 400,
            "Bad Request", {}, BytesIO(raw))
        with patch.object(soc.request, "build_opener") as opener:
            opener.return_value.open.side_effect = http_error
            result = soc.hunyuan(report, region="international", model="hy3", key="mock-only")
        self.assertEqual(result, {"status": "HOLD_MODEL_HTTP_ERROR", "http_status": 400,
                                  "business_error_code": "400002"})
        self.assertNotIn("message", result)
        self.assertNotIn("request_id", result)

    def test_http_error_rejects_untrusted_business_code_shape(self):
        report = run(snapshot())
        raw = json.dumps({"error": {"code": "400002;Authorization=secret",
                                     "message": "do not retain this"}}).encode()
        http_error = urlerror.HTTPError(
            "https://tokenhub-intl.tencentcloudmaas.com/v1/chat/completions", 400,
            "Bad Request", {}, BytesIO(raw))
        with patch.object(soc.request, "build_opener") as opener:
            opener.return_value.open.side_effect = http_error
            result = soc.hunyuan(report, region="international", model="hy3", key="mock-only")
        self.assertEqual(result["business_error_code"], None)
        self.assertNotIn("Authorization", json.dumps(result))

    def test_model_mismatch_and_truncation_hold(self):
        report = run(snapshot())
        for returned, reason, expected in (
            ("deepseek-v3.2", "stop", "HOLD_MODEL_IDENTITY_MISMATCH"),
            ("hy3", "length", "HOLD_MODEL_UNAVAILABLE_OR_INVALID"),
        ):
            raw = json.dumps({"model": returned, "choices": [{"finish_reason": reason,
                "message": {"content": '{"order":[0,1,2]}'}}]}).encode()
            with patch.object(soc.request, "build_opener") as opener:
                opener.return_value.open.return_value.__enter__.return_value.read.return_value = raw
                result = soc.hunyuan(report, region="international", model="hy3", key="mock-only")
            self.assertEqual(result["status"], expected)
            self.assertNotIn("order", result)

    def test_invalid_snapshot_scan_holds(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "input.json"
            p.write_text('{"schema":1,"schema":2}', encoding="utf-8")
            self.assertTrue(soc.scan_file(p)["status"].startswith("HOLD"))

    def test_unverified_anchor_bytes_not_accepted(self):
        v = snapshot()
        v["assets"][0]["components"][0] = {"ecosystem": "crates.io", "package": "anchor-lang", "version": "1.0.1"}
        v["alerts"][0].update(ecosystem="crates.io", package="anchor-lang", reference=soc.anchor.ADVISORY)
        row = next(x for x in run(v)["investigations"] if x["alert_id"] == "vuln")
        self.assertEqual(row["decision"], "HOLD")
        with self.assertRaises(ValueError):
            soc.investigate(v, now=NOW, anchor_raw=b"{}")


if __name__ == "__main__":
    unittest.main()
