import json,unittest
from pathlib import Path
CASE=Path(__file__).resolve().parents[1]/"data"/"real_world_validation"/"cases"/"rwd_exim_053_redacted.json"
class RWDExim053Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls): cls.c=json.loads(CASE.read_text())
 def test_cumulative_lc_balance(self):
  self.assertEqual(self.c["aggregate_quantity_kg"],395596)
  self.assertEqual(self.c["aggregate_value_usd"],118678.80)
  self.assertEqual(self.c["remaining_quantity_kg"],104404)
  self.assertEqual(self.c["remaining_value_usd"],31321.20)
 def test_invoice_values_match_rate(self):
  for s in self.c["shipments"]: self.assertEqual(round(s["quantity_kg"]*0.300,2),s["value_usd"])
 def test_invoice_series_boundary_keeps_four_records(self): self.assertEqual(len(self.c["shipments"]),4)
if __name__=="__main__":unittest.main()
