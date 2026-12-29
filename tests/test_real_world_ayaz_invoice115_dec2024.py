import json
import unittest
from pathlib import Path

CASE = Path(__file__).resolve().parents[1] / "data" / "real_world_validation" / "cases" / "rwd_exim_018_redacted.json"

class AyazInvoice115Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = json.loads(CASE.read_text(encoding="utf-8"))

    def test_invoice_and_packing_reconcile(self):
        s = self.case["shipment"]
        self.assertAlmostEqual(s["packages"] * 0.0185, s["net_weight_mt"])
        self.assertAlmostEqual(s["net_weight_mt"] + s["packages"] * s["bag_tare_kg"] / 1000, s["gross_weight_mt"])

    def test_invoice_and_truck_receipt_match(self):
        r = self.case["cross_document_reconciliation"]["invoice_truck_receipt"]
        self.assertTrue(r["receipt_number_and_date_match"])
        self.assertTrue(r["net_and_gross_weight_match"])
        self.assertEqual(self.case["shipment"]["truck_receipt_copy_status"], "NON_NEGOTIABLE_COPY")

    def test_authorization_usage_delta_matches_invoice115_quantity(self):
        r = self.case["cross_document_reconciliation"]["export_authorization_sequence_with_invoice_120"]
        self.assertAlmostEqual(r["increase_in_used_mt"], 82.843 * 0.5)
        self.assertTrue(r["progression_matches_exactly"])

    def test_email_listed_but_did_not_attach_lc_and_pi(self):
        self.assertEqual(self.case["checks"]["complete_LC_negotiation_set"], "NOT_OBSERVED")
        self.assertFalse(self.case["label"]["gold_label"])

if __name__ == "__main__":
    unittest.main()
