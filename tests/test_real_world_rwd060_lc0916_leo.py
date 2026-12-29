import json,unittest
from pathlib import Path
CASE=Path(__file__).resolve().parents[1]/"data"/"real_world_validation"/"cases"/"rwd_exim_060_redacted.json"
class RWDExim060Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls): cls.c=json.loads(CASE.read_text())
 def test_three_leo_shipments_reconcile(self):
  self.assertEqual(self.c["aggregate_quantity_kg"],292892)
  self.assertEqual(self.c["aggregate_value_usd"],90796.52)
  self.assertEqual(self.c["remaining_quantity_kg"],7108)
  self.assertEqual(self.c["remaining_value_usd"],2203.48)
 def test_invoice_values_match_rate(self):
  for s in self.c["shipments"]: self.assertEqual(round(s["net_quantity_kg"]*0.310,2),s["invoice_value_usd"])
 def test_final_leo_ids_are_preserved(self):
  self.assertEqual({s["shipping_bill_number"] for s in self.c["shipments"]},{"4985520","5028303","5188964"})
if __name__=="__main__":unittest.main()
