import json
import unittest
from pathlib import Path

CASE = Path(__file__).resolve().parents[1] / "data" / "real_world_validation" / "cases" / "rwd_exim_023_redacted.json"

class WheatBranDecember2023SixTruckTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = json.loads(CASE.read_text(encoding="utf-8"))

    def test_invoice_arithmetic(self):
        s = self.case["shipment"]
        self.assertAlmostEqual(s["packages"] * s["bag_net_kg"] / 1000, s["net_weight_mt"])
        self.assertAlmostEqual(s["goods_value_usd"] + s["freight_usd"], s["invoice_total_usd"])

    def test_LEO_matches_packages_and_gross(self):
        s = self.case["shipment"]
        self.assertEqual(s["packages"], s["shipping_bill_packages"])
        self.assertAlmostEqual(s["gross_weight_mt"], s["shipping_bill_gross_weight_mt"])

    def test_six_vehicle_package_and_weight_totals(self):
        r = self.case["reconciliations"]["invoice_transport_checklist"]
        self.assertEqual(sum(r["packages_per_vehicle"]), r["package_sum"])
        self.assertEqual(sum(r["gross_weights_original_kg"]), r["gross_weight_sum_original_kg"])
        self.assertEqual(r["package_sum"], self.case["shipment"]["packages"])

    def test_LC_not_claimed_verified(self):
        self.assertTrue(self.case["reconciliations"]["LC_reference"]["LC_SWIFT_not_attached"])
        self.assertFalse(self.case["label"]["gold_label"])

if __name__ == "__main__":
    unittest.main()
