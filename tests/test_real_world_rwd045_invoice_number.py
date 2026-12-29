import json,unittest
from pathlib import Path
CASE=Path(__file__).resolve().parents[1]/"data"/"real_world_validation"/"cases"/"rwd_exim_045_redacted.json"
class RWDExim045Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls): cls.c=json.loads(CASE.read_text())
 def test_near_full_lc_utilization(self):
  self.assertEqual(self.c["aggregate_quantity_kg"],147814)
  self.assertEqual(self.c["aggregate_value_usd"],49517.69)
  self.assertEqual(self.c["remaining_quantity_kg"],2186)
  self.assertEqual(self.c["remaining_value_usd"],732.31)
 def test_invoice_values_match_rate(self):
  for s in self.c["shipments"]: self.assertEqual(round(s["quantity_kg"]*0.335,2),s["value_usd"])
 def test_invoice045_email_identifier_conflict_is_preserved(self):
  s=self.c["shipments"][0]
  self.assertEqual(s["email_subject_invoice_number"],"045")
  self.assertEqual(s["email_body_invoice_number"],"MEC/044/2024-25")
if __name__=="__main__":unittest.main()
