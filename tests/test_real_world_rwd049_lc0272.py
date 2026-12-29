import json,unittest
from pathlib import Path
CASE=Path(__file__).resolve().parents[1]/"data"/"real_world_validation"/"cases"/"rwd_exim_049_redacted.json"
class RWDExim049Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls): cls.c=json.loads(CASE.read_text())
 def test_near_exact_lc_utilization(self):
  self.assertEqual(self.c["aggregate_quantity_kg"],299972)
  self.assertEqual(self.c["aggregate_value_usd"],89991.60)
  self.assertEqual(self.c["remaining_quantity_kg"],28)
  self.assertEqual(self.c["remaining_value_usd"],8.40)
 def test_all_invoices_match_rate(self):
  for s in self.c["shipments"]: self.assertEqual(round(s["quantity_kg"]*0.300,2),s["value_usd"])
 def test_combined_email_keeps_two_invoice_records(self): self.assertEqual(len(self.c["shipments"]),4)
if __name__=="__main__":unittest.main()
