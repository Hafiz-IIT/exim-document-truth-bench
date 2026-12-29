import json,unittest
from pathlib import Path
CASE=Path(__file__).resolve().parents[1]/"data"/"real_world_validation"/"cases"/"rwd_exim_044_redacted.json"
class RWDExim044Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls): cls.c=json.loads(CASE.read_text())
 def test_cumulative_lc_utilization(self):
  self.assertEqual(self.c["aggregate_quantity_kg"],219042)
  self.assertEqual(self.c["aggregate_value_usd"],65712.60)
  self.assertEqual(self.c["remaining_quantity_kg"],80958)
  self.assertEqual(self.c["remaining_value_usd"],24287.40)
 def test_invoice_values_match_rate(self):
  for s in self.c["shipments"]: self.assertEqual(round(s["quantity_kg"]*0.300,2),s["value_usd"])
if __name__=="__main__":unittest.main()
