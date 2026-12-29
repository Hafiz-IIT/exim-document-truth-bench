import json
import unittest
from pathlib import Path

CASE = (
    Path(__file__).resolve().parents[1]
    / "data" / "real_world_validation" / "cases" / "rwd_exim_015_redacted.json"
)


class RealWorldMuddassirChickPeaBranNov2026Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = json.loads(CASE.read_text(encoding="utf-8"))

    def test_invoice_packing_and_truck_receipt_reconcile(self):
        s = self.case["shipment"]
        self.assertAlmostEqual(s["packages"] * 0.0125, s["net_weight_mt"])
        self.assertAlmostEqual(s["net_weight_mt"] + s["packages"] * s["bag_tare_kg"] / 1000, s["gross_weight_mt"])
        self.assertEqual(s["truck_receipt_alias"], "TR-212714")

    def test_invoice_rates_amount_and_quantity_match_LC_and_PI(self):
        r = self.case["cross_document_reconciliation"]["invoice_proforma_and_LC"]
        self.assertTrue(r["goods_rate_matches"])
        self.assertTrue(r["freight_rate_matches"])
        self.assertTrue(r["total_rate_matches"])
        self.assertTrue(r["invoice_total_matches_LC_amount"])
        self.assertTrue(r["invoice_quantity_matches_LC_quantity"])

    def test_truck_receipt_references_PI_not_commercial_invoice(self):
        r = self.case["cross_document_reconciliation"]["PI_reference_clarification"]
        self.assertEqual(r["PI_number"], "TOGE/P/013/26-27")
        self.assertEqual(r["commercial_invoice_number"], "TOGE/003/2026-27")
        self.assertIn("NO_INVOICE_NUMBER_CONFLICT", r["status"])

    def test_original_truck_receipt_and_full_LC_set_remain_open(self):
        self.assertEqual(self.case["shipment"]["truck_receipt_copy_status"], "NON_NEGOTIABLE_COPY")
        self.assertEqual(self.case["checks"]["original_truck_receipt"], "NOT_OBSERVED_IN_THIS_PACKET")
        self.assertFalse(self.case["label"]["gold_label"])


if __name__ == "__main__":
    unittest.main()
