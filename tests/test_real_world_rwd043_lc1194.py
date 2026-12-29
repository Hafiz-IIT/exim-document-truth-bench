import json,unittest
from pathlib import Path
CASE=Path(__file__).resolve().parents[1]/"data"/"real_world_validation"/"cases"/"rwd_exim_043_redacted.json"
class RWDExim043Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls): cls.c=json.loads(CASE.read_text())
 def test_cumulative_quantity_and_value(self):
  self.assertEqual(self.c["aggregate_quantity_kg"],237023)
  self.assertEqual(self.c["aggregate_value_usd"],78317.67)
  self.assertEqual(self.c["remaining_quantity_kg"],62977)
  self.assertEqual(self.c["remaining_value_usd"],20982.33)
 def test_invoice039_and_040_rate_variance_are_explicit(self):
  for s,expected in zip(self.c["shipments"][:2],[-61.95,-75.00]):
   self.assertEqual(round(s["quantity_kg"]*0.331,2),s["lc_rate_value_usd"])
   self.assertEqual(s["rate_variance_usd"],expected)
   self.assertEqual(s["invoice_combined_rate_usd_per_kg"],0.330)
 def test_invoice044_matches_lc_rate(self):
  s=self.c["shipments"][2]
  self.assertEqual(round(s["quantity_kg"]*0.331,2),s["value_usd"])
if __name__=="__main__":unittest.main()
