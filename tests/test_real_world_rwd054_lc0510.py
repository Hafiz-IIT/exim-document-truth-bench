import json,unittest
from pathlib import Path
CASE=Path(__file__).resolve().parents[1]/"data"/"real_world_validation"/"cases"/"rwd_exim_054_redacted.json"
class RWDExim054Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls): cls.c=json.loads(CASE.read_text())
 def test_aggregate_within_tolerance(self):
  self.assertEqual(self.c["aggregate_quantity_kg"],514390)
  self.assertEqual(self.c["aggregate_value_usd"],154317)
  self.assertEqual(self.c["quantity_tolerance_ceiling_kg"],550000)
  self.assertEqual(self.c["value_tolerance_ceiling_usd"],165000)
 def test_invoice_values_match_rate(self):
  for s in self.c["shipments"]: self.assertEqual(round(s["quantity_kg"]*0.300,2),s["value_usd"])
 def test_011_and_011a_are_distinct_records(self):
  ids={s["invoice_alias"] for s in self.c["shipments"]}
  self.assertIn("INV-OMICRON-011",ids);self.assertIn("INV-OMICRON-011A",ids)
if __name__=="__main__":unittest.main()
