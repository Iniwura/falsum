import unittest
from unittest.mock import patch
from falsum.solana_dependency_source_review import assess_snapshot,parse_target,retrieve,review

class SourceReviewTests(unittest.TestCase):
    def setUp(self):
        self.target="pkg:npm/example@1.2.3"
        self.reg={"versionKey":{"system":"NPM","name":"example","version":"1.2.3"}}
        self.record={"id":"GHSA-test","affected":[{"package":{"ecosystem":"npm","name":"example"},"versions":["1.2.3"]}]}

    def check(self,registry,osv,decision):
        r=assess_snapshot(self.target,registry,osv)
        self.assertEqual(r["decision"],decision)
        for k in ("install_authorized","security_clearance","payment_release_authorized"):self.assertFalse(r[k])

    def test_listed_and_empty(self):
        self.check(self.reg,{"vulns":[self.record]},"ADVISORIES_LISTED")
        self.check(self.reg,{},"NO_LISTED_ADVISORIES")

    def test_unpublished_not_clean(self):
        self.check(None,{},"HOLD")
        self.check({"versionKey":{**self.reg["versionKey"],"version":"1.2.4"}},{},"HOLD")

    def test_explicit_historical_release(self):
        self.check(None,{"vulns":[self.record]},"ADVISORIES_LISTED")
        self.check(None,{"vulns":[{**self.record,"affected":[{"package":{"ecosystem":"npm","name":"example"},"ranges":[]}]}]},"HOLD")

    def test_source_failures(self):
        for osv in (None,{"error":"unavailable"},{"vulns":None},{"next_page_token":"next"},{"vulns":[self.record,self.record]},
                    {"vulns":[{**self.record,"withdrawn":"2026-01-01"}]},
                    {"vulns":[{**self.record,"affected":[{"package":{"ecosystem":"npm","name":"different"}}]}]}):
            self.check(self.reg,osv,"HOLD")

    def test_npm_history_exact_identity_and_time(self):
        osv={"vulns":[{**self.record,"affected":[{"package":{"ecosystem":"npm","name":"example"},"ranges":[]}]}]}
        history={"_id":"example","name":"example","time":{"1.2.3":"2021-06-01T12:00:00Z"}}
        r=assess_snapshot(self.target,None,osv,history)
        self.assertEqual(r["decision"],"ADVISORIES_LISTED")
        self.assertTrue(r["npm_publication_history"])
        self.assertFalse(r["registry_exact_version"])
        self.assertFalse(r["install_authorized"])
        self.assertEqual(assess_snapshot(self.target,None,{},history)["decision"],"HOLD")
        for bad in (
            {"name":"different","time":history["time"]},
            {**history,"_id":"different"},
            {"name":"example","time":{"1.2.4":"2021-06-01T12:00:00Z"}},
            {"name":"example","time":{"1.2.3":"not-a-date"}},
            {"name":"example","time":{"1.2.3":"2021-06-01"}},
            {"name":"example","time":{"1.2.3":"9999-01-01T00:00:00Z"}},
        ):
            self.assertEqual(assess_snapshot(self.target,None,osv,bad)["decision"],"HOLD")

    def test_history_never_overrides_source_failure(self):
        history={"name":"example","time":{"1.2.3":"2021-06-01T12:00:00Z"}}
        for osv in (None,{"next_page_token":"next"},{"vulns":[{**self.record,"withdrawn":"2026-01-01"}]}):
            self.assertEqual(assess_snapshot(self.target,None,osv,history)["decision"],"HOLD")

    def test_bounded_retrieval_reports_oversize(self):
        url="https://registry.npmjs.org/example"
        with patch("falsum.solana_dependency_source_review.urlopen") as open_url:
            response=open_url.return_value.__enter__.return_value
            response.status=200
            response.geturl.return_value=url
            response.read.return_value=b"123456"
            doc,meta=retrieve(url,max_bytes=5)
            self.assertIsNone(doc)
            self.assertEqual(meta["error"],"response_exceeds_bound")
            response.read.assert_called_once_with(6)
            with self.assertRaises(ValueError):
                retrieve(url,max_bytes=32_000_001)

    def test_retry_only_on_size_failure(self):
        osv={"vulns":[{**self.record,"affected":[{"package":{"ecosystem":"npm","name":"example"},"ranges":[]}]}]}
        history={"name":"example","time":{"1.2.3":"2021-06-01T12:00:00Z"}}
        with patch("falsum.solana_dependency_source_review.retrieve",side_effect=[
            (None,{"http":404}),(osv,{"http":200}),
            (None,{"error":"response_exceeds_bound","max_bytes":8_000_000}),
            (history,{"http":200})]) as fetch:
            result=review(self.target)
            self.assertEqual(result["decision"],"ADVISORIES_LISTED")
            self.assertEqual(fetch.call_args.kwargs,{"max_bytes":32_000_000})
            self.assertEqual(fetch.call_count,4)
        with patch("falsum.solana_dependency_source_review.retrieve",side_effect=[
            (None,{"http":404}),(osv,{"http":200}),(None,{"error":"unexpected_http_response"})]) as fetch:
            self.assertEqual(review(self.target)["decision"],"HOLD")
            self.assertEqual(fetch.call_count,3)

    def test_target_validation(self):
        for target in ("pkg:npm/../a@1","pkg:cargo/a/b@1","pkg:pypi/a@1","pkg:npm/a@1?x"):
            with self.assertRaises(ValueError):parse_target(target)

if __name__=="__main__":unittest.main()
