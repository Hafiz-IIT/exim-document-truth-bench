import json,unittest
from pathlib import Path
CASE=Path(__file__).resolve().parents[1]/"data"/"real_world_validation"/"cases"/"rwd_exim_058_redacted.json"
class RWDExim058Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls): cls.c=json.loads(CASE.read_text())
 def test_invoice_value_arithmetic(self):
  s=self.c["shipment"]
  self.assertEqual(s["goods_value_usd"]+s["freight_usd"],s["total_invoice_usd"])
  self.assertEqual(round(s["quantity_kg"]*0.310,2),s["total_invoice_usd"])
 def test_packing_weight_and_bill_match(self):
  s=self.c["shipment"]
  self.assertEqual(s["packages"]*s["bag_net_weight_kg"],s["net_weight_kg"])
  self.assertEqual(s["net_weight_kg"],149850)
  self.assertEqual(s["gross_weight_kg"],150053)
  self.assertEqual(s["shipping_bill_number"],"5779538")
 def test_license_rate_mismatch_is_documented(self):
  self.assertEqual(self.c["license"]["license_fob_rate_usd_per_mt"],315)
  self.assertEqual(self.c["shipment"]["goods_rate_usd_per_kg"]*1000,300)
  self.assertIn("customs",self.c["findings"][0]["claim"].lower())
if __name__=="__main__":unittest.main()
