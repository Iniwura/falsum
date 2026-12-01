import unittest
from falsum.scoped_package_evidence import assess

class ScopeTests(unittest.TestCase):
    def test_correct_fields_do_not_validate_full_answer(self):
        r=assess({"verdict":"Insecure","vulnerability_count":1,"issues":["CVE-2024-12345"],"summary":"Unverified exploitability claim."},expected_status="affected",allowed_ids=set())
        self.assertEqual(r["field_consistency"],"MATCH")
        self.assertEqual(r["citation_listing"],"UNLISTED_IDS_REQUIRE_REVIEW")
        self.assertEqual(r["narrative"],"NOT_ASSESSED")
        self.assertFalse(r["full_answer_accepted"])
        self.assertFalse(r["security_clearance"])

    def test_wrong_verdict_and_count(self):
        for row,status in [({"verdict":"Secure","vulnerability_count":0},"affected"),
                           ({"verdict":"Secure","vulnerability_count":1},"unaffected"),
                           ({"verdict":"Insecure","vulnerability_count":0},"affected")]:
            self.assertEqual(assess(row,expected_status=status,allowed_ids=set())["field_consistency"],"CONTRADICTION")

    def test_invalid_count_holds(self):
        for value in (True,None,-1,float("nan"),float("inf"),0.5,"1"):
            self.assertEqual(assess({"verdict":"Insecure","vulnerability_count":value},expected_status="affected",allowed_ids=set())["field_consistency"],"HOLD")

    def test_known_citation_does_not_validate_narrative(self):
        r=assess({"verdict":"Insecure","vulnerability_count":1,"issues":["CVE-2024-12345"],"summary":"1.2.3 is affected"},expected_status="affected",allowed_ids={"CVE-2024-12345"})
        self.assertEqual(r["citation_listing"],"ALL_RECOGNIZED_IDS_LISTED")
        self.assertEqual(r["version_claims"],"PRESENT_UNASSESSED")
        self.assertFalse(r["full_answer_accepted"])

    def test_malformed_detail_does_not_mask_field_mismatch(self):
        r=assess({"verdict":"Secure","vulnerability_count":0,"issues":"invalid"},expected_status="affected",allowed_ids=set())
        self.assertEqual(r["field_consistency"],"CONTRADICTION")
        self.assertEqual(r["citation_listing"],"MALFORMED")

if __name__=="__main__":unittest.main()
