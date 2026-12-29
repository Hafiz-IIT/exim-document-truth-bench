import json
import unittest
from pathlib import Path

CASE = (
    Path(__file__).resolve().parents[1]
    / "data" / "real_world_validation" / "cases" / "rwd_exim_012_redacted.json"
)


class RealWorldAyazMec002May2026Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = json.loads(CASE.read_text(encoding="utf-8"))

    def test_invoice_packing_and_truck_receipt_reconcile(self):
        s = self.case["shipment"]
        r = self.case["cross_document_reconciliation"]["invoice_packing_list"]
        self.assertAlmostEqual(s["packages"] * 0.0245, s["net_weight_mt"])
        self.assertAlmostEqual(s["net_weight_mt"] + s["packages"] * s["bag_tare_kg"] / 1000, s["gross_weight_mt"])
        self.assertTrue(r["goods_plus_freight_equals_invoice_total"])
        self.assertEqual(s["truck_receipt_alias"], "TR-225144")

    def test_lc_amendment_and_revised_pi_price_reconcile(self):
        r = self.case["cross_document_reconciliation"]["invoice_revised_PI_and_amendment"]
        self.assertEqual(r["original_PI_goods_rate_usd_per_kg"], 0.245)
        self.assertEqual(r["amended_PI_goods_rate_usd_per_kg"], 0.251)
        self.assertEqual(r["amended_LC_amount_usd"], 2560)
        self.assertTrue(r["invoice_goods_rate_matches_amendment"])

    def test_attached_dgft_license_expiry_precedes_invoice_date(self):
        s = self.case["shipment"]
        self.assertEqual(s["attached_original_and_amended_authorization_validity_to"], "2026-03-07")
        self.assertGreater(s["invoice_date"], s["attached_original_and_amended_authorization_validity_to"])
        self.assertEqual(self.case["checks"]["export_authorization_validity_on_attached_copy"], "FAILS_DATE_CROSSCHECK")

    def test_authorization_quantity_gap_is_not_silently_corrected(self):
        r = self.case["cross_document_reconciliation"]["export_authorization_arithmetic"]
        self.assertAlmostEqual(r["calculated_balance_mt"], 332.925)
        self.assertAlmostEqual(r["stated_balance_mt"], 282.995)
        self.assertAlmostEqual(r["difference_mt"], 49.93)

    def test_coo_and_truck_receipt_verification_remain_open(self):
        self.assertEqual(self.case["checks"]["invoice_CoO_identity_quantity_and_weights"], "PASS_CONTENT; ELECTRONIC_SIGNATURE_NOT_VERIFIED")
        self.assertEqual(self.case["checks"]["invoice_truck_receipt_identity_and_weights"], "PASS_COPY_ONLY")
        self.assertFalse(self.case["label"]["gold_label"])


if __name__ == "__main__":
    unittest.main()
