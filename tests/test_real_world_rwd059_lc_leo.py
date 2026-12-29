import json,unittest
from pathlib import Path
CASE=Path(__file__).resolve().parents[1]/"data"/"real_world_validation"/"cases"/"rwd_exim_059_redacted.json"
class RWDExim059Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls): cls.c=json.loads(CASE.read_text())
 def test_near_exact_lc_balance(self):
  self.assertEqual(self.c["aggregate_quantity_kg"],299500)
  self.assertEqual(self.c["aggregate_value_usd"],91907)
  self.assertEqual(self.c["remaining_quantity_kg"],500)
  self.assertEqual(self.c["remaining_value_usd"],1093)
 def test_invoice016_value_and_weight(self):
  s=self.c["shipments"][1]
  self.assertEqual(s["goods_value_usd"]+s["freight_usd"],s["invoice_value_usd"])
  self.assertEqual(s["quantity_kg"],149850)
  self.assertEqual(s["invoice_value_usd"],46453.50)
 def test_invoice015_split_is_not_inferred(self):
  self.assertIn("did not contain a clean commercial invoice",self.c["findings"][1]["claim"])
if __name__=="__main__":unittest.main()
