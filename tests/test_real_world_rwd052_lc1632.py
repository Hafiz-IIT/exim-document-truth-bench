import json,unittest
from pathlib import Path
CASE=Path(__file__).resolve().parents[1]/"data"/"real_world_validation"/"cases"/"rwd_exim_052_redacted.json"
class RWDExim052Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls): cls.c=json.loads(CASE.read_text())
 def test_aggregate_is_within_tolerance(self):
  self.assertEqual(self.c["aggregate_quantity_kg"],202060)
  self.assertEqual(self.c["aggregate_value_usd"],58597.40)
  self.assertEqual(self.c["quantity_tolerance_ceiling_kg"],209000)
  self.assertEqual(self.c["value_tolerance_ceiling_usd"],60610)
 def test_invoice_values_match_rate(self):
  for s in self.c["shipments"]: self.assertEqual(round(s["quantity_kg"]*0.290,2),s["value_usd"])
if __name__=="__main__":unittest.main()
