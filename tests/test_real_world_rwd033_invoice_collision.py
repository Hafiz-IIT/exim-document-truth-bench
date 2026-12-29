import json,unittest
from pathlib import Path
CASE=Path(__file__).resolve().parents[1]/"data"/"real_world_validation"/"cases"/"rwd_exim_033_redacted.json"
class RWDExim033Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls): cls.c=json.loads(CASE.read_text())
 def test_0509_conditional_overrun_changes_if_021_excluded(self):
  x=self.c["chains"][0]
  self.assertEqual(x["aggregate_quantity_kg"],342740)
  self.assertEqual(x["excess_beyond_tolerance_quantity_kg"],67740)
  self.assertEqual(x["without_021_quantity_kg"],267716)
  self.assertEqual(x["without_021_value_usd"],77637.64)
 def test_invoice_021_identifier_reused_across_two_lcs(self):
  a=self.c["chains"][0]["invoices"][2];b=self.c["chains"][1]["invoices"][0]
  self.assertEqual(a["invoice_number"],b["invoice_number"])
  self.assertNotEqual(a["quantity_kg"],b["quantity_kg"])
  self.assertNotEqual(a["date"],b["date"])
 def test_11481_within_base_and_11512_near_tolerance(self):
  x=self.c["chains"][1];y=self.c["chains"][2]
  self.assertEqual(x["aggregate_quantity_kg"],244462)
  self.assertEqual(y["aggregate_quantity_kg"],274997)
  self.assertEqual(y["remaining_to_tolerance_quantity_kg"],3)
if __name__=="__main__":unittest.main()
