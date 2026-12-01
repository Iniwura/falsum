"""Constructed controls for narrative review accounting, not semantic gold."""
import copy
import json
import unittest
from falsum.narrative_review import review_narrative, sha256

ID = "GHSA-aaaa-bbbb-cccc"
TARGET = {"advisory":ID,"ecosystem":"crates.io","package":"fixture-crate","version":"1.0.1"}
REPORT = b"Wrong parser root cause. Potential payment bypass. Upgrade to 1.0.2."
SOURCE = json.dumps({"id":ID,"database_specific":{"github_reviewed":True},
    "summary":"Typed account validation bypass.",
    "details":"Potential payment bypass. Fixed in 1.0.2.",
    "affected":[{"package":{"ecosystem":"crates.io","name":"fixture-crate"},
        "ranges":[{"type":"ECOSYSTEM","events":[{"introduced":"1.0.0"},{"fixed":"1.0.2"}]}]}]}).encode()


def fixture():
    claims = []
    for quote, kind, disposition, field, passage in [
        ("Wrong parser root cause.","root_cause","contradicted","summary","Typed account validation bypass."),
        ("Potential payment bypass.","impact","supported","details","Potential payment bypass."),
        ("Upgrade to 1.0.2.","remediation","supported","details","Fixed in 1.0.2."),
    ]:
        start = REPORT.decode().index(quote)
        claims.append({"start":start,"end":start+len(quote),"quote":quote,
                       "kind":kind,"disposition":disposition,"source_field":field,
                       "source_quote":passage,"rationale":"Constructed reviewer disposition."})
    return {"schema":"falsum.narrative.review.v1","target":dict(TARGET),
            "report_sha256":sha256(REPORT),"source_sha256":sha256(SOURCE),"claims":claims}


class NarrativeTests(unittest.TestCase):
    def run_review(self, review=None, report=REPORT, source=SOURCE, **kw):
        args={"advisory_id":ID,"expected_source_sha256":sha256(SOURCE),
              "ecosystem":"crates.io","package":"fixture-crate","version":"1.0.1",
              "review":fixture() if review is None else review}
        args.update(kw)
        result=review_narrative(report,source,**args)
        self.assertFalse(result["security_clearance"])
        self.assertFalse(result["semantic_correctness_verified"])
        self.assertFalse(result["reviewer_independence_verified"])
        self.assertNotEqual(result["decision"],"ACCEPT")
        return result

    def test_correct_version_does_not_override_reported_contradiction(self):
        result=self.run_review()
        self.assertEqual(result["applicability"],"affected")
        self.assertEqual(result["decision"],"REVIEW")
        self.assertIn("REVIEWER_REPORTED_CONTRADICTION",result["reasons"])

    def test_all_supported_still_not_semantic_clearance(self):
        r=fixture();r["claims"][0]["disposition"]="supported"
        result=self.run_review(r)
        self.assertEqual(result["decision"],"REVIEW")
        self.assertIn("REVIEW_ACCOUNTING_COMPLETE_SEMANTIC_JUDGMENT_NOT_VERIFIED",result["reasons"])

    def test_source_tampering(self):
        self.assertIn("SOURCE_DIGEST_MISMATCH",self.run_review(source=SOURCE+b" ")["reasons"])

    def test_report_tampering(self):
        self.assertIn("REVIEW_DIGEST_MISMATCH",self.run_review(report=REPORT+b" ")["reasons"])

    def test_target_mismatch(self):
        r=fixture();r["target"]["version"]="1.0.2"
        self.assertIn("REVIEW_TARGET_MISMATCH",self.run_review(r)["reasons"])

    def test_fake_source_quote(self):
        r=fixture();r["claims"][0]["source_quote"]="Invented source statement."
        self.assertIn("SOURCE_QUOTE_MISMATCH",self.run_review(r)["reasons"])

    def test_bad_report_span(self):
        r=fixture();r["claims"][0]["start"]=1
        self.assertIn("REPORT_QUOTE_MISMATCH",self.run_review(r)["reasons"])

    def test_duplicate(self):
        r=fixture();r["claims"].append(copy.deepcopy(r["claims"][0]))
        self.assertIn("OVERLAPPING_OR_DUPLICATE_CLAIMS",self.run_review(r)["reasons"])

    def test_missing_root_cause(self):
        r=fixture();r["claims"].pop(0)
        self.assertIn("MATERIAL_NARRATIVE_REVIEW_INCOMPLETE",self.run_review(r)["reasons"])

    def test_insufficient_evidence(self):
        r=fixture();r["claims"][0]["disposition"]="insufficient_evidence"
        r["claims"][0].pop("source_quote");r["claims"][0].pop("source_field")
        self.assertEqual(self.run_review(r)["decision"],"HOLD")

    def test_wrong_package(self):
        self.assertIn("TARGET_APPLICABILITY_UNRESOLVED",self.run_review(package="other")["reasons"])

    def test_missing_review(self):
        self.assertEqual(self.run_review({})["decision"],"HOLD")



class NarrativeCLITests(unittest.TestCase):
    def invoke(self, alter_review=False, alter_source=False):
        import contextlib
        import io
        import tempfile
        from pathlib import Path
        from falsum.narrative_review import main

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            report, source, review = (root / name for name in ("report.txt", "source.json", "review.json"))
            report.write_bytes(REPORT)
            source.write_bytes(SOURCE + (b" " if alter_source else b""))
            submission = fixture()
            if alter_review:
                submission["claims"] = []
            review.write_text(json.dumps(submission), encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                status = main(["--report", str(report), "--source", str(source),
                    "--review", str(review), "--source-sha256", sha256(SOURCE),
                    "--advisory", ID, "--ecosystem", "crates.io",
                    "--package", "fixture-crate", "--version", "1.0.1"])
            return status, json.loads(output.getvalue())

    def test_valid_accounting_is_review_not_clearance(self):
        code, result = self.invoke()
        self.assertEqual(code, 0)
        self.assertEqual(result["decision"], "REVIEW")
        self.assertFalse(result["security_clearance"])

    def test_empty_inventory_fails_closed(self):
        code, result = self.invoke(alter_review=True)
        self.assertEqual(code, 2)
        self.assertEqual(result["decision"], "HOLD")

    def test_source_tamper_fails_closed(self):
        code, result = self.invoke(alter_source=True)
        self.assertEqual(code, 2)
        self.assertIn("SOURCE_DIGEST_MISMATCH", result["reasons"])


if __name__ == "__main__":
    unittest.main()
