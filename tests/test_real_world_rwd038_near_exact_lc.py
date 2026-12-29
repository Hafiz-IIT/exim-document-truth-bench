import json,unittest
from pathlib import Path
CASE=Path(__file__).resolve().parents[1]/"data"/"real_world_validation"/"cases"/"rwd_exim_038_redacted.json"
class RWDExim038Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls): cls.c=json.loads(CASE.read_text())
 def test_two_shipments_nearly_exhaust_lc(self):
  self.assertEqual(self.c["aggregate_quantity_kg"],149998)
  self.assertEqual(self.c["aggregate_value_usd"],50249.34)
  self.assertEqual(self.c["remaining_quantity_kg"],2)
  self.assertEqual(self.c["remaining_value_usd"],0.66)
 def test_invoice_values_match_rate(self):
  for s in self.c["shipments"]: self.assertEqual(round(s["quantity_kg"]*0.335,2),s["value_usd"])
if __name__=="__main__":unittest.main()
