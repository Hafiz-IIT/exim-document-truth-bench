import json
import unittest
from pathlib import Path
CASE = Path(__file__).resolve().parents[1] / "data" / "real_world_validation" / "cases" / "rwd_exim_031_redacted.json"
class RWDExim031Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.case=json.loads(CASE.read_text(encoding="utf-8"))
    def test_mt707_revised_rate_and_amount_reconcile(self):
        self.assertEqual(self.case["credit"]["amended_amount_usd"],25600)
        self.assertEqual(self.case["credit"]["goods_rate_amended_usd_per_kg"],0.251)
        self.assertEqual(self.case["shipment"]["total_usd"],22077.44)
        self.assertEqual(self.case["reconciliation"]["quantity_remaining_kg"],13760)
        self.assertEqual(self.case["reconciliation"]["value_remaining_usd"],3522.56)
    def test_bag_and_freight_arithmetic(self):
        self.assertEqual(1760*49,86240)
        self.assertEqual(round(86240*(0.251+0.005),2),22077.44)
    def test_unverified_amendment_ack_is_explicit(self):
        self.assertIn("not included",self.case["credit"]["amendment_network_status"])
if __name__=="__main__": unittest.main()
