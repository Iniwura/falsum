import unittest
from falsum.python_flow_evidence import assess

class FlowTests(unittest.TestCase):
    def test_direct_request_assignment(self):
        s = "from flask import request\ndef handler():\n    value = request.form['expression']\n    return eval(value)\n"
        self.assertTrue(assess(s,4)["flow"])
        self.assertFalse(assess(s,4)["security_clearance"])
        self.assertFalse(assess(s,3)["flow"])

    def test_literal_not_tainted(self):
        s = "from flask import request\ndef handler():\n    return eval('1+1')\n"
        self.assertTrue(assess(s,3)["sink_only"])
        self.assertFalse(assess(s,3)["flow"])

    def test_overwrite(self):
        s = "from flask import request\ndef handler():\n    value = request.args.get('value')\n    value = 'constant'\n    return eval(value)\n"
        self.assertFalse(assess(s,5)["flow"])

    def test_shadowed_binding(self):
        for name in ("eval","request"):
            s = "from flask import request\ndef handler("+name+"):\n    return eval(request.args['value'])\n"
            self.assertFalse(assess(s,3)["flow"])

    def test_missing_import(self):
        self.assertFalse(assess("def handler():\n    return eval(request.args['x'])\n",2)["flow"])

    def test_branch_and_unknown_call_hold(self):
        for middle in ("    if flag:\n        value = 'constant'","    unknown()"):
            s = "from flask import request\ndef handler():\n    value = request.args['x']\n"+middle+"\n    return eval(value)\n"
            self.assertFalse(assess(s,len(s.splitlines()))["flow"])

    def test_comment_and_string_not_code(self):
        s = "from flask import request\ndef handler():\n    return 'eval(request.args)'\n"
        self.assertFalse(assess(s,3)["sink_only"])

    def test_alias_copy(self):
        s = "from flask import request\ndef handler():\n    a = request.get_json()\n    b = a\n    return eval(b)\n"
        self.assertTrue(assess(s,5)["flow"])

if __name__=="__main__":unittest.main()
