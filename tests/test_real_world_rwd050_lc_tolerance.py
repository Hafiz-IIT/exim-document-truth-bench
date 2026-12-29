import json,unittest
from pathlib import Path
CASE=Path(__file__).resolve().parents[1]/"data"/"real_world_validation"/"cases"/"rwd_exim_050_redacted.json"
class RWDExim050Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls): cls.c=json.loads(CASE.read_text())
 def test_aggregate_is_within_10pct_ceiling(self):
  self.assertEqual(self.c["aggregate_quantity_kg"],274997)
  self.assertEqual(self.c["aggregate_value_usd"],79749.13)
  self.assertEqual(self.c["quantity_tolerance_ceiling_kg"],275000)
  self.assertEqual(self.c["value_tolerance_ceiling_usd"],79750)
  self.assertEqual(self.c["remaining_to_tolerance_quantity_kg"],3)
  self.assertEqual(self.c["remaining_to_tolerance_value_usd"],0.87)
 def test_all_invoice_values_match_rate(self):
  for s in self.c["shipments"]: self.assertEqual(round(s["quantity_kg"]*0.290,2),s["value_usd"])
 def test_fresh_invoice027_is_not_double_counted(self): self.assertEqual(len(self.c["shipments"]),4)
if __name__=="__main__":unittest.main()
