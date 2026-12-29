import json,unittest
from pathlib import Path
CASE=Path(__file__).resolve().parents[1]/"data"/"real_world_validation"/"cases"/"rwd_exim_041_redacted.json"
class RWDExim041Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls): cls.c=json.loads(CASE.read_text())
 def test_two_distinct_shipments_reconcile(self):
  self.assertEqual(self.c["aggregate_quantity_kg"],146076)
  self.assertEqual(self.c["aggregate_value_usd"],48935.46)
  self.assertEqual(self.c["remaining_quantity_kg"],3924)
  self.assertEqual(self.c["remaining_value_usd"],1314.54)
 def test_invoice_values_match_rate(self):
  for s in self.c["shipments"]: self.assertEqual(round(s["quantity_kg"]*0.335,2),s["value_usd"])
 def test_fresh_packet_is_not_double_counted(self):
  self.assertEqual(len(self.c["shipments"]),2)
  self.assertIn("supersedes_original",self.c["shipments"][1]["version"])
if __name__=="__main__":unittest.main()
