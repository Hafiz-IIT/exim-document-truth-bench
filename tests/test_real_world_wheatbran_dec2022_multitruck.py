import json
import unittest
from pathlib import Path

CASE = Path(__file__).resolve().parents[1] / "data" / "real_world_validation" / "cases" / "rwd_exim_021_redacted.json"

class WheatBranDecember2022MultiTruckTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = json.loads(CASE.read_text(encoding="utf-8"))

    def test_invoice_arithmetic(self):
        s = self.case["shipment"]
        self.assertAlmostEqual(s["packages"] * s["bag_net_kg"] / 1000, s["net_weight_mt"])
        self.assertAlmostEqual(s["net_weight_mt"] + s["packages"] * s["bag_tare_kg"] / 1000, s["gross_weight_mt"])
        self.assertAlmostEqual(s["goods_value_usd"] + s["freight_usd"], s["invoice_total_usd"])

    def test_LEO_totals_match_invoice(self):
        s = self.case["shipment"]
        self.assertEqual(s["packages"], s["shipping_bill_packages"])
        self.assertAlmostEqual(s["gross_weight_mt"], s["shipping_bill_gross_weight_mt"])

    def test_truck_allocations_sum_to_shipment(self):
        s = self.case["shipment"]
        self.assertEqual(sum(x["packages"] for x in s["truck_allocations"]), s["packages"])
        self.assertAlmostEqual(sum(x["gross_weight_mt"] for x in s["truck_allocations"]), s["gross_weight_mt"])

    def test_no_gold_label_without_full_receipt_set(self):
        self.assertFalse(self.case["label"]["gold_label"])

if __name__ == "__main__":
    unittest.main()
