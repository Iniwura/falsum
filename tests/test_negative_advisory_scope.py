import unittest
from falsum.negative_advisory_scope import assess_negative
from falsum.phase5cv_adversarialeval_paid_replay import PackageRef

class NegativeScopeTests(unittest.TestCase):
    def setUp(self):
        self.pkg=PackageRef("pypi","example", "1.2.3")
        self.row={"verdict":"Secure","vulnerability_count":0,"issues":None,
                  "summary":"OSV.dev lists no known vulnerabilities affecting example 1.2.3 on PyPI."}

    def test_exact_empty_query(self):
        self.assertEqual(assess_negative(self.row,self.pkg,[]),"MATCH_EMPTY_ADVISORY_SNAPSHOT")
        self.assertEqual(assess_negative(self.row,self.pkg,None),"HOLD_SOURCE_UNAVAILABLE")
        self.assertEqual(assess_negative(self.row,self.pkg,[{}]),"CONTRADICTION_LISTED_ADVISORIES")

    def test_wrong_identity(self):
        for old,new,out in [("example","unrelated","HOLD_PACKAGE_BINDING"),("1.2.3","1.2.4","HOLD_VERSION_OR_ECOSYSTEM"),
                            ("PyPI","npm","HOLD_VERSION_OR_ECOSYSTEM")]:
            self.assertEqual(assess_negative({**self.row,"summary":self.row["summary"].replace(old,new)},self.pkg,[]),out)

    def test_no_additional_claims(self):
        for text in (" No remote exploits exist."," Safe in production."):
            self.assertEqual(assess_negative({**self.row,"summary":self.row["summary"]+text},self.pkg,[]),"NO_TEMPLATE")
        for key,value in [("issues",["other claim"]),("vulnerability_count",True),("vulnerability_count",1),("verdict","Insecure")]:
            self.assertEqual(assess_negative({**self.row,key:value},self.pkg,[]),"HOLD_FIELDS_OR_ADDITIONAL_ISSUES")

    def test_maven_spelling_and_go_abbreviation(self):
        p=PackageRef("maven","com.example:package","1.2.3")
        self.assertEqual(assess_negative({**self.row,"summary":"OSV.dev lists no known vulnerabilities affecting com.example/package 1.2.3 on Maven."},p,[]),"MATCH_EMPTY_ADVISORY_SNAPSHOT")
        p=PackageRef("golang","github.com/example/package","1.2.3")
        self.assertEqual(assess_negative({**self.row,"summary":"OSV.dev lists no known vulnerabilities affecting example/package 1.2.3 on Go."},p,[]),"HOLD_PACKAGE_BINDING")

if __name__=="__main__":unittest.main()
