import json,unittest
from pathlib import Path
CASE=Path(__file__).resolve().parents[1]/"data"/"real_world_validation"/"cases"/"rwd_exim_035_redacted.json"
class RWDExim035Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls): cls.c=json.loads(CASE.read_text())
 def test_two_shipments_within_tolerance(self):
  self.assertEqual(self.c["aggregate_quantity_kg"],202060)
  self.assertEqual(self.c["aggregate_value_usd"],58597.40)
  self.assertEqual(self.c["remaining_to_tolerance_quantity_kg"],6940)
  self.assertEqual(self.c["remaining_to_tolerance_value_usd"],2012.60)
 def test_values_reconcile_to_unit_rates(self):
  for s in self.c["shipments"]: self.assertEqual(round(s["quantity_kg"]*0.29,2),s["value_usd"])
 def test_not_gold_labelled(self): self.assertFalse(self.c["label"]["gold_label"])
if __name__=="__main__":unittest.main()
