import unittest
from falsum.solana_dependency_source_review import assess_snapshot,parse_target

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

    def test_target_validation(self):
        for target in ("pkg:npm/../a@1","pkg:cargo/a/b@1","pkg:pypi/a@1","pkg:npm/a@1?x"):
            with self.assertRaises(ValueError):parse_target(target)

if __name__=="__main__":unittest.main()
