import json,unittest
from pathlib import Path
CASE=Path(__file__).resolve().parents[1]/"data"/"real_world_validation"/"cases"/"rwd_exim_040_redacted.json"
class RWDExim040Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls): cls.c=json.loads(CASE.read_text())
 def test_two_shipments_near_full_lc(self):
  self.assertEqual(self.c["aggregate_quantity_kg"],147560)
  self.assertEqual(self.c["aggregate_value_usd"],49432.60)
  self.assertEqual(self.c["remaining_quantity_kg"],2440)
  self.assertEqual(self.c["remaining_value_usd"],817.40)
 def test_rate_arithmetic(self):
  for s in self.c["shipments"]: self.assertEqual(round(s["quantity_kg"]*0.335,2),s["value_usd"])
if __name__=="__main__":unittest.main()
