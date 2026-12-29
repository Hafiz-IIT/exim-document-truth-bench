import json,unittest
from pathlib import Path
CASE=Path(__file__).resolve().parents[1]/"data"/"real_world_validation"/"cases"/"rwd_exim_055_redacted.json"
class RWDExim055Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls): cls.c=json.loads(CASE.read_text())
 def test_aggregate_within_tolerance_with_35kg_headroom(self):
  self.assertEqual(self.c["aggregate_quantity_kg"],219965)
  self.assertEqual(self.c["aggregate_value_usd"],65488.62)
  self.assertEqual(self.c["quantity_tolerance_ceiling_kg"],220000)
  self.assertEqual(self.c["remaining_to_tolerance_quantity_kg"],35)
 def test_invoice_values_match_rate(self):
  for s in self.c["shipments"]: self.assertEqual(round(s["quantity_kg"]*0.325,2),s["value_usd"])
if __name__=="__main__":unittest.main()
