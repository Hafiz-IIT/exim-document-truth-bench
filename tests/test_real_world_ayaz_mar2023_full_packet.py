import json
import unittest
from pathlib import Path

CASE = Path(__file__).resolve().parents[1] / "data" / "real_world_validation" / "cases" / "rwd_exim_022_redacted.json"

class AyazMarch2023FullPacketTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = json.loads(CASE.read_text(encoding="utf-8"))

    def test_invoice_packing_arithmetic(self):
        s = self.case["shipment"]
        self.assertAlmostEqual(s["packages"] * s["bag_net_kg"] / 1000, s["net_weight_mt"])
        self.assertAlmostEqual(s["net_weight_mt"] + s["packages"] * s["bag_tare_kg"] / 1000, s["gross_weight_mt"])
        self.assertAlmostEqual(s["goods_value_usd"] + s["freight_usd"], s["invoice_total_usd"])

    def test_invoice_value_within_authenticated_LC(self):
        s = self.case["shipment"]
        self.assertLess(s["invoice_total_usd"], s["lc_amount_usd"])
        self.assertTrue(s["partial_shipments_allowed"])

    def test_invoice_PI_LC_and_receipt_references_reconcile(self):
        r = self.case["reconciliations"]
        self.assertTrue(r["invoice_LC"]["credit_number_match"])
        self.assertTrue(r["invoice_PI"]["PI_reference_match"])
        self.assertTrue(r["invoice_transport_receipt"]["receipt_number_and_date_match"])

    def test_final_negotiation_not_claimed(self):
        self.assertFalse(self.case["label"]["gold_label"])

if __name__ == "__main__":
    unittest.main()
