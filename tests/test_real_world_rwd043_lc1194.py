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
 def test_each_invoice_matches_lc_rate(self):
  for s in self.c["shipments"]: self.assertEqual(round(s["quantity_kg"]*0.331,2),s["value_usd"])
 def test_superseded_042_not_counted(self): self.assertEqual(len(self.c["shipments"]),3)
if __name__=="__main__":unittest.main()
