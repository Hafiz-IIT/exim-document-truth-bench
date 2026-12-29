import json
import unittest
from pathlib import Path

CASE = (
    Path(__file__).resolve().parents[1]
    / "data" / "real_world_validation" / "cases" / "rwd_exim_014_redacted.json"
)


class RealWorldVamaVe004Oct2026Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = json.loads(CASE.read_text(encoding="utf-8"))

    def test_mixed_package_weights_and_invoice_arithmetic(self):
        s = self.case["shipment"]
        self.assertAlmostEqual(1000 * 0.025 + 2700 * 0.0185, s["net_weight_mt"])
        self.assertAlmostEqual(s["net_weight_mt"] + s["packages"] * s["bag_tare_kg"] / 1000, s["gross_weight_mt"])
        self.assertAlmostEqual(s["goods_value_usd"] + s["freight_usd"], s["invoice_total_usd"])

    def test_original_LC_and_revised_PI_are_distinct_until_MT707_is_seen(self):
        r = self.case["cross_document_reconciliation"]["invoice_revised_PI_and_original_LC"]
        self.assertEqual(r["original_LC_amount_usd"], 15250)
        self.assertEqual(r["revised_PI_amount_usd"], 16012.5)
        self.assertFalse(r["amendment_copy_present"])
        self.assertIn("MT707_NOT_ATTACHED", r["status"])

    def test_attached_authorization_expired_before_invoice(self):
        s = self.case["shipment"]
        self.assertEqual(s["attached_authorization_validity_to"], "2026-09-25")
        self.assertGreater(s["invoice_date"], s["attached_authorization_validity_to"])
        self.assertEqual(self.case["checks"]["export_authorization_validity_on_attached_copy"], "FAILS_DATE_CROSSCHECK")

    def test_authorization_usage_and_balance_sum_to_total(self):
        r = self.case["cross_document_reconciliation"]["export_authorization_arithmetic"]
        self.assertAlmostEqual(r["total_mt"] - r["used_mt"], r["stated_balance_mt"])
        self.assertAlmostEqual(r["arithmetic_difference_mt"], 0)

    def test_truck_receipt_copy_and_customs_packet_scope_are_preserved(self):
        self.assertEqual(self.case["shipment"]["truck_receipt_copy_status"], "NON_NEGOTIABLE_COPY")
        self.assertEqual(self.case["checks"]["full_LC_negotiation_set"], "NOT_OBSERVED_IN_THIS_CUSTOMS_CLEARANCE_PACKET")
        self.assertFalse(self.case["label"]["gold_label"])


if __name__ == "__main__":
    unittest.main()
