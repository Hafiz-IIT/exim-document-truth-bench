import json,unittest
from pathlib import Path
CASE=Path(__file__).resolve().parents[1]/"data"/"real_world_validation"/"cases"/"rwd_exim_046_redacted.json"
class RWDExim046Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls): cls.c=json.loads(CASE.read_text())
 def test_conditional_aggregate_excess(self):
  self.assertEqual(self.c["aggregate_quantity_kg"],151931)
  self.assertEqual(self.c["aggregate_value_usd"],56214.47)
  self.assertEqual(self.c["quantity_over_lc_kg"],1931)
  self.assertEqual(self.c["value_over_lc_usd"],714.47)
 def test_individual_invoices_match_rate(self):
  for s in self.c["shipments"]: self.assertEqual(round(s["quantity_kg"]*0.370,2),s["value_usd"])
 def test_case_does_not_assert_final_overdraw_without_amendments(self):
  self.assertIn("conditional",self.c["findings"][0]["claim"])
if __name__=="__main__":unittest.main()
