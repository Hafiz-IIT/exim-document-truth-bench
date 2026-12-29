import json
import unittest
from pathlib import Path

CASE = (
    Path(__file__).resolve().parents[1]
    / "data" / "real_world_validation" / "cases" / "rwd_exim_011_redacted.json"
)


class RealWorldGaaAyaz063Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = json.loads(CASE.read_text(encoding="utf-8"))

    def test_invoice_packing_and_truck_receipt_reconcile(self):
        s = self.case["shipment"]
        r = self.case["cross_document_reconciliation"]
        self.assertEqual(s["packages"] * 0.025, s["net_weight_mt"])
        self.assertAlmostEqual(s["net_weight_mt"] + s["packages"] * s["bag_tare_kg"] / 1000, s["gross_weight_mt"])
        self.assertTrue(r["invoice_vs_packing_list"]["goods_plus_freight_equals_invoice_total"])
        self.assertEqual(s["truck_receipt_alias"], "TR-218314")
        self.assertEqual(s["truck_receipt_copy_status"], "NON_NEGOTIABLE_COPY")

    def test_lc_strict_radiation_threshold_not_demonstrated(self):
        finding = self.case["findings"][0]
        self.assertIn("less than 50", finding["claim"])
        self.assertIn("not above 50", finding["claim"])
        self.assertEqual(self.case["checks"]["radiation_strict_less_than_50_Bq"], "NOT_DEMONSTRATED")

    def test_three_certificates_same_issuer_requires_authority_review(self):
        self.assertEqual(
            self.case["cross_document_reconciliation"]["invoice_vs_sanitary_certificates"]["report_numbers"],
            ["115826", "115827", "115828"],
        )
        self.assertEqual(self.case["checks"]["sanitary_issuer_competence"], "NOT_VERIFIED")

    def test_export_authorization_arithmetic_difference_is_preserved(self):
        a = self.case["cross_document_reconciliation"]["export_authorization_arithmetic"]
        self.assertAlmostEqual(a["stated_total_mt"] - a["stated_used_mt"], a["calculated_balance_mt"])
        self.assertAlmostEqual(a["difference_mt"], 0.002)

    def test_no_gold_label_without_missing_presentation_evidence(self):
        self.assertFalse(self.case["label"]["gold_label"])
        self.assertEqual(self.case["checks"]["overall_documentary_compliance"], "NOT_DETERMINED")


if __name__ == "__main__":
    unittest.main()
