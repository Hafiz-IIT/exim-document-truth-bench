import json,unittest
from pathlib import Path
CASE=Path(__file__).resolve().parents[1]/"data"/"real_world_validation"/"cases"/"rwd_exim_034_redacted.json"
class RWDExim034Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls): cls.c=json.loads(CASE.read_text())
 def test_four_invoice_totals_within_tolerance_by_small_margin(self):
  self.assertEqual(self.c["aggregate_quantity_kg"],274997)
  self.assertEqual(self.c["aggregate_value_usd"],79749.13)
  self.assertEqual(self.c["remaining_to_tolerance_quantity_kg"],3)
  self.assertEqual(self.c["remaining_to_tolerance_value_usd"],0.87)
 def test_invoice_amounts_reconcile_to_goods_plus_freight(self):
  for s in self.c["shipments"]:
   self.assertEqual(round(s["quantity_kg"]*0.29,2),s["value_usd"])
 def test_case_not_overrun_or_gold_label(self):
  self.assertLessEqual(self.c["aggregate_quantity_kg"],self.c["credit"]["allowed_quantity_with_tolerance_kg"])
  self.assertLessEqual(self.c["aggregate_value_usd"],self.c["credit"]["allowed_amount_with_tolerance_usd"])
  self.assertFalse(self.c["label"]["gold_label"])
if __name__=="__main__":unittest.main()
