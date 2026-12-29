import json,unittest
from pathlib import Path
CASE=Path(__file__).resolve().parents[1]/"data"/"real_world_validation"/"cases"/"rwd_exim_039_redacted.json"
class RWDExim039Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls): cls.c=json.loads(CASE.read_text())
 def test_invoice035_email_and_scan_differ_by_400(self):
  s=self.c["shipments"][0]
  self.assertEqual(s["email_body_value_usd"]-s["scanned_invoice_value_usd"],400)
  self.assertEqual(s["scanned_invoice_value_usd"],33100)
 def test_scanned_invoices_reconcile_to_credit_rate(self):
  for s in self.c["shipments"]:
   self.assertEqual(round(s["quantity_kg"]*0.331,2),s["scanned_invoice_value_usd"])
 def test_email_body_conflict_is_not_counted_as_fourth_shipment(self):
  self.assertEqual(len(self.c["shipments"]),3)
if __name__=="__main__":unittest.main()
