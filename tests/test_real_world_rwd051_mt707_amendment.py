import json,unittest
from pathlib import Path
CASE=Path(__file__).resolve().parents[1]/"data"/"real_world_validation"/"cases"/"rwd_exim_051_redacted.json"
class RWDExim051Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls): cls.c=json.loads(CASE.read_text())
 def test_two_invoices_reconcile_to_lc(self):
  self.assertEqual(self.c["aggregate_quantity_kg"],144810)
  self.assertEqual(self.c["aggregate_value_usd"],38374.65)
  self.assertEqual(self.c["remaining_quantity_kg"],5190)
  self.assertEqual(self.c["remaining_value_usd"],1375.35)
 def test_invoice_values_match_rate(self):
  for s in self.c["shipments"]: self.assertEqual(round(s["quantity_kg"]*0.265,2),s["value_usd"])
 def test_amendment_extends_invoice011_shipment_window(self):
  self.assertEqual(self.c["credit"]["original_latest_shipment"],"2026-01-13")
  self.assertEqual(self.c["credit"]["amended_latest_shipment"],"2026-02-23")
  self.assertLessEqual(self.c["shipments"][1]["date"],self.c["credit"]["amended_latest_shipment"])
if __name__=="__main__":unittest.main()
