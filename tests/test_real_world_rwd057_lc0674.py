import json,unittest
from pathlib import Path
CASE=Path(__file__).resolve().parents[1]/"data"/"real_world_validation"/"cases"/"rwd_exim_057_redacted.json"
class RWDExim057Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls): cls.c=json.loads(CASE.read_text())
 def test_aggregate_within_tolerance(self):
  self.assertEqual(self.c["aggregate_quantity_kg"],543188)
  self.assertEqual(self.c["aggregate_value_usd"],176536.10)
  self.assertEqual(self.c["quantity_tolerance_ceiling_kg"],550000)
  self.assertEqual(self.c["value_tolerance_ceiling_usd"],178750)
 def test_invoice_values_match_rate(self):
  for s in self.c["shipments"]: self.assertEqual(round(s["quantity_kg"]*0.325,2),s["value_usd"])
 def test_invoice014_email_mismatch_preserved(self):
  s=self.c["shipments"][2]
  self.assertEqual(s["email_subject_invoice_number"],"014")
  self.assertEqual(s["email_body_document_label"],"Inv. No. 013")
if __name__=="__main__":unittest.main()
