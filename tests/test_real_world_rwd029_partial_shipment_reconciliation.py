import json
import unittest
from pathlib import Path

CASE = Path(__file__).resolve().parents[1] / "data" / "real_world_validation" / "cases" / "rwd_exim_029_redacted.json"

class RWDExim029Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = json.loads(CASE.read_text(encoding="utf-8"))

    def test_four_partial_shipments_reconcile_to_lc_and_pi(self):
        self.assertEqual(len(self.case["shipments"]), 4)
        self.assertEqual(self.case["aggregate_source_quantity_kg"], 299972)
        self.assertEqual(self.case["credit"]["source_quantity_kg"], 300000)
        self.assertEqual(self.case["remaining_source_quantity_kg"], 28)
        self.assertEqual(self.case["aggregate_source_invoice_value_usd"], 89991.6)
        self.assertEqual(self.case["credit"]["source_lc_amount_usd"], 90000)
        self.assertEqual(self.case["remaining_source_value_usd"], 8.4)

    def test_each_invoice_value_reconciles_to_goods_and_freight(self):
        for item in self.case["shipments"]:
            expected = round(item["source_quantity_kg"] * 0.300, 2)
            self.assertEqual(item["source_invoice_value_usd"], expected)

    def test_case_is_not_gold_labelled(self):
        self.assertFalse(self.case["label"]["gold_label"])

if __name__ == "__main__":
    unittest.main()
