import json
import unittest
from pathlib import Path

CASE = Path(__file__).resolve().parents[1] / "data" / "real_world_validation" / "cases" / "rwd_exim_020_redacted.json"

class WheatBranDecember2022ShippingBillTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = json.loads(CASE.read_text(encoding="utf-8"))

    def test_invoice_weight_and_value_arithmetic(self):
        s = self.case["shipment"]
        self.assertAlmostEqual(s["packages"] * s["bag_net_kg"] / 1000, s["net_weight_mt"])
        self.assertAlmostEqual(s["net_weight_mt"] + s["packages"] * s["bag_tare_kg"] / 1000, s["gross_weight_mt"])
        self.assertAlmostEqual(s["goods_value_usd"] + s["freight_usd"], s["invoice_total_usd"])

    def test_LEO_matches_package_count_and_gross_weight(self):
        s = self.case["shipment"]
        self.assertEqual(s["packages"], s["shipping_bill_packages"])
        self.assertAlmostEqual(s["gross_weight_mt"], s["shipping_bill_gross_weight_mt"])

    def test_truck_receipt_is_not_claimed_as_attached(self):
        self.assertEqual(self.case["reconciliations"]["invoice_truck_receipt"]["status"], "invoice references receipt 218517; standalone receipt not included in this retrieved email packet")
        self.assertFalse(self.case["label"]["gold_label"])

if __name__ == "__main__":
    unittest.main()
