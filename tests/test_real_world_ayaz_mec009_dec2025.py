import json
import unittest
from pathlib import Path

CASE = Path(__file__).resolve().parents[1] / "data" / "real_world_validation" / "cases" / "rwd_exim_016_redacted.json"

class AyazDecember2025Case016Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = json.loads(CASE.read_text(encoding="utf-8"))

    def test_invoice_and_packing_reconcile(self):
        s = self.case["shipment"]
        self.assertEqual(s["packages"] * 0.025, s["net_weight_mt"])
        self.assertAlmostEqual(s["net_weight_mt"] + s["packages"] * s["bag_tare_kg"] / 1000, s["gross_weight_mt"])

    def test_invoice_and_proforma_partial_shipment_rates_match(self):
        r = self.case["cross_document_reconciliation"]["invoice_proforma_and_LC"]
        self.assertTrue(r["goods_rate_matches"])
        self.assertTrue(r["freight_rate_matches"])
        self.assertTrue(r["invoice_total_matches_partial_shipment_value"])

    def test_fin799_correction_deletes_erroneous_date(self):
        r = self.case["cross_document_reconciliation"]["LC_correction"]
        self.assertTrue(r["original_MT700_contains_date_2025_11_22_in_field_45A"])
        self.assertTrue(r["FIN799_correction_deletes_that_date"])
        self.assertTrue(r["correction_network_ACK"])

    def test_dgft_authorization_valid_for_2025_invoice(self):
        r = self.case["cross_document_reconciliation"]["export_authorization_arithmetic"]
        self.assertTrue(r["authorization_valid_on_invoice_date"])
        self.assertAlmostEqual(r["total_mt"] - r["used_mt"], r["stated_balance_mt"])

    def test_original_receipt_and_final_lc_documents_remain_open(self):
        self.assertEqual(self.case["shipment"]["truck_receipt_copy_status"], "NON_NEGOTIABLE_COPY")
        self.assertFalse(self.case["label"]["gold_label"])

if __name__ == "__main__":
    unittest.main()
