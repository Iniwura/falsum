import unittest
from falsum.finding_consensus import Finding, corroboration, evaluate, normalize

class ConsensusTests(unittest.TestCase):
    def test_exact_path_cwe_and_line(self):
        p=[Finding("a.js","CWE-89",10)]
        for r in (Finding("b.js","CWE-89",10),Finding("a.js","CWE-79",10),
                  Finding("a.js","CWE-89",16),Finding("a.js","CWE-89",None)):
            self.assertEqual(corroboration(p,[r]),set())
        self.assertEqual(corroboration(p,[Finding("a.js","CWE-89",15)]),{0})

    def test_single_support_cannot_be_reused(self):
        p=[Finding("a.js","CWE-89",10),Finding("a.js","CWE-89",11)]
        r=Finding("a.js","CWE-89",10)
        self.assertEqual(len(corroboration(p,[r,r])),1)

    def test_maximum_matching_not_first_greedy(self):
        p=[Finding("a.js","CWE-89",10),Finding("a.js","CWE-89",15)]
        r=[Finding("a.js","CWE-89",10),Finding("a.js","CWE-89",5)]
        self.assertEqual(corroboration(p,r),{0,1})

    def test_missing_line_holds(self):
        r=Finding("a.js","CWE-89",None)
        self.assertEqual(evaluate([r],{"other":[r]})[0]["decision"],"HOLD_UNCORROBORATED")

    def test_agreement_never_grants_clearance(self):
        r=Finding("a.js","CWE-89",10)
        o=evaluate([r,r],{"other":[r],"third":[r]})
        self.assertEqual(len(o),1)
        self.assertEqual(o[0]["supporters"],["other","third"])
        self.assertFalse(o[0]["security_clearance"])
        self.assertFalse(o[0]["automatic_remediation_authorized"])

    def test_normalize_and_reject_traversal(self):
        row={"path":"repos/x/app.js","start":{"line":12},"extra":{"metadata":{"cwe":["CWE-89: SQL injection"]}}}
        self.assertEqual(normalize({"results":[row]},prefix="repos/x/"),[Finding("app.js","CWE-89",12)])
        row["path"]="../bad.js"
        with self.assertRaises(ValueError):normalize({"results":[row]})

if __name__=="__main__":unittest.main()
