import json,unittest
from pathlib import Path
CASE=Path(__file__).resolve().parents[1]/"data"/"real_world_validation"/"cases"/"rwd_exim_036_redacted.json"
class RWDExim036Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls): cls.c=json.loads(CASE.read_text())
 def test_same_workbook_contains_conflicting_lc_ids(self):
  x=self.c["related_credit_context"]
  self.assertEqual(x["invoice_120_workbook_top_lc_tab"]["lc_alias"],"LC-LAMBDA-2162")
  self.assertEqual(x["invoice_120_invoice_and_packing_tabs"]["lc_alias"],"LC-LAMBDA-2204")
 def test_stale_truck_receipt_and_third_party_packing_sheet_are_recorded(self):
  variants=x=self.c["related_credit_context"]["workbook_other_sheet_variants"]
  self.assertEqual(variants[0]["exporter_alias"],"THIRD-PARTY-EXPORTER")
  self.assertEqual(variants[2]["lc_alias"],"LC-LAMBDA-0632")
 def test_exact_four_formula_errors(self):
  e=self.c["related_credit_context"]["workbook_formula_errors"]
  self.assertEqual(e["error_cell_count"],4)
  self.assertEqual({(x["sheet"],x["cell"]) for x in e["cells"]},{("LC","BC11"),("PACKING LIST","E39"),("T.R.1","BL29"),("T.R.1","BL30")})
 def test_case_not_gold_labelled(self): self.assertFalse(self.c["label"]["gold_label"])
if __name__=="__main__":unittest.main()
