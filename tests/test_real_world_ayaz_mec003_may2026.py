import json
import unittest
from pathlib import Path

CASE = (
    Path(__file__).resolve().parents[1]
    / "data" / "real_world_validation" / "cases" / "rwd_exim_013_redacted.json"
)


class RealWorldAyazMec003May2026Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = json.loads(CASE.read_text(encoding="utf-8"))

    def test_invoice_packing_and_truck_receipt_reconcile(self):
        s = self.case["shipment"]
        self.assertAlmostEqual(s["packages"] * 0.025, s["net_weight_mt"])
        self.assertAlmostEqual(s["net_weight_mt"] + s["packages"] * s["bag_tare_kg"] / 1000, s["gross_weight_mt"])
        self.assertEqual(s["truck_receipt_alias"], "TR-225145")
        self.assertEqual(s["truck_receipt_copy_status"], "NON_NEGOTIABLE_COPY")

    def test_invoice_goods_and_freight_match_LC_and_PI(self):
        r = self.case["cross_document_reconciliation"]["invoice_proforma_and_LC"]
        self.assertTrue(r["goods_rate_matches"])
        self.assertTrue(r["freight_rate_matches"])
        self.assertTrue(r["total_rate_matches"])
        self.assertTrue(r["invoice_goods_value_and_freight_arithmetic_matches"])

    def test_current_authorization_balance_is_arithmetic_consistent(self):
        r = self.case["cross_document_reconciliation"]["export_authorization_arithmetic"]
        self.assertAlmostEqual(r["total_mt"] - r["used_mt"], r["stated_balance_mt"])
        self.assertAlmostEqual(r["arithmetic_difference_mt"], 0)

    def test_adjacent_invoice_usage_delta_is_not_silently_assumed(self):
        r = self.case["cross_document_reconciliation"]["export_authorization_arithmetic"]
        self.assertAlmostEqual(r["increase_since_invoice_002_mt"], 40.95)
        self.assertAlmostEqual(r["invoice_003_shipment_mt"], 41.0)
        self.assertAlmostEqual(r["delta_vs_shipment_mt"], -0.05)
        self.assertEqual(
            r["status"],
            "current_invoice_arithmetic_balances_but_cross_invoice_sequence_needs_official_ledger_reconciliation",
        )

    def test_license_validity_and_final_document_set_remain_open(self):
        self.assertEqual(self.case["checks"]["authorization_validity_on_related_attached_copy"], "REVIEW_REQUIRED")
        self.assertEqual(self.case["checks"]["full_LC_negotiation_set"], "NOT_OBSERVED_IN_THIS_CUSTOMS_CLEARANCE_PACKET")
        self.assertFalse(self.case["label"]["gold_label"])


if __name__ == "__main__":
    unittest.main()
