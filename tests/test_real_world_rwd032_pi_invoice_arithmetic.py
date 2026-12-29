import json
import unittest
from pathlib import Path
CASE = Path(__file__).resolve().parents[1] / "data" / "real_world_validation" / "cases" / "rwd_exim_032_redacted.json"
class RWDExim032Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.case=json.loads(CASE.read_text(encoding="utf-8"))
    def test_invoice_and_pi_arithmetic(self):
        s=self.case["shipment"];c=self.case["credit"]
        self.assertEqual(s["bags"]*s["bag_weight_kg"],s["quantity_kg"])
        self.assertEqual(round(s["quantity_kg"]*(s["goods_rate_usd_per_kg"]+s["freight_rate_usd_per_kg"]),2),s["total_usd"])
        self.assertEqual(c["pi_quantity_kg"],250000)
        self.assertEqual(c["pi_total_usd"],71250)
    def test_lc_is_not_mislabelled_as_acknowledged(self):
        self.assertIn("preparation report",self.case["credit"]["message_status"])
        self.assertIn("message_preparation_report",self.case["source_documents"][1]["kind"])
if __name__=="__main__": unittest.main()
