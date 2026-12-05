import json
import tempfile
import unittest
from pathlib import Path
from test_mission01_live_listing import fixture_fetcher
from falsum import mission01_live_listing as m
from falsum.mission01_supply_evaluator import compare

class SupplyEvaluationTests(unittest.TestCase):
    def test_match_difference_missing_invalid_and_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"capture"
            r=m.prepare_listing(output=root,base_url="https://node.test",fetcher=fixture_fetcher(),rpc_fetcher=fixture_fetcher(),captured_at_epoch=1000)
            self.assertEqual(r["status"],"UNPAID_PREPARATION_COMPLETE")
            p=Path(d)/"response.json"
            for raw,status in [
                ('{"result":{"total_supply":8174006658.804059}}',"MATCH_FROZEN_OBSERVATION_FRESHNESS_UNVERIFIED"),
                ('{"result":{"total_supply":42}}',"HOLD_TEMPORAL_OR_SCOPE_DIFFERENCE"),
                ('{"result":{}}',"HOLD_MISSING_SUPPLY"),
                ('{"result":{"total_supply":"42"}}',"HOLD_INVALID_SUPPLY")]:
                p.write_text(raw)
                result=compare(p,root)["memo"]
                self.assertEqual(result["status"],status)
                self.assertEqual(result["decision"],"REVIEW")
                self.assertFalse(result["listing_authorized"])
            (root/"onchain-supply.rpc.json").write_text("{}")
            self.assertEqual(compare(p,root)["memo"]["status"],"HOLD_REFERENCE_UNAVAILABLE_OR_INVALID")
