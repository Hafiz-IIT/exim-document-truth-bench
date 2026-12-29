import json
import unittest
from pathlib import Path

CASE = (
    Path(__file__).resolve().parents[1]
    / "data" / "real_world_validation" / "cases" / "rwd_exim_010_redacted.json"
)


class RealWorldJanataJute168Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = json.loads(CASE.read_text(encoding="utf-8"))

    def test_invoice_and_cross_document_weights_match(self):
        s = self.case["shipment"]
        self.assertEqual(s["pieces"] * s["package_weight_kg"], s["net_kg"])
        self.assertEqual(s["net_kg"], 13020)
        self.assertEqual(s["gross_kg"], 13314)
        self.assertTrue(self.case["cross_document_reconciliation"]["invoice_packing_truck_challan_Bangladesh_export_and_Indian_BOE_match_on_net_gross_weights"])

    def test_origin_reference_conflict_is_preserved(self):
        r = self.case["origin_reference_reconciliation"]
        self.assertEqual(r["SAFTA_certificate_visible_reference"], "SAFTA-11731")
        self.assertIn("11734", r["Indian_BOE_info_type_COO_text"])
        self.assertIn("1173", r["Indian_BOE_eSANCHIT_SAFTA_DRN"])
        self.assertIn("POTENTIAL_REFERENCE_MISMATCH", r["status"])
        self.assertFalse(self.case["label"]["gold_label"])

    def test_tariff_subheading_difference_is_not_called_wrong(self):
        f = self.case["findings"][1]
        self.assertEqual(f["status"], "requires_classification_review")
        self.assertIn("may explain", f["caveat"])

    def test_customs_assessment_is_not_mistaken_for_out_of_charge(self):
        c = self.case["customs"]
        self.assertFalse(c["final_payment_receipt_observed"])
        self.assertFalse(c["out_of_charge_observed"])
        self.assertEqual(self.case["checks"]["overall_documentary_compliance"], "NOT_DETERMINED")

    def test_oil_test_is_reported_without_invented_threshold(self):
        self.assertEqual(self.case["shipment"]["oil_content_percent_dry_basis"], 1.64)
        self.assertEqual(self.case["checks"]["oil_test_acceptance"], "NO_THRESHOLD_FOUND")


if __name__ == "__main__":
    unittest.main()
