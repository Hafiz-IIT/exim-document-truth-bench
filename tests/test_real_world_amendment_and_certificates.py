import json
import unittest
from pathlib import Path

CASE_PATH = (
    Path(__file__).resolve().parents[1]
    / "data" / "real_world_validation" / "cases" / "rwd_exim_003_redacted.json"
)


class RealWorldDerivedAmendmentAndCertificateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = json.loads(CASE_PATH.read_text(encoding="utf-8"))

    def test_package_and_gross_weight_arithmetic(self):
        s = self.case["shipment"]
        self.assertEqual(sum(x["count"] for x in s["package_breakdown"]), s["packages"])
        self.assertEqual(sum(x["count"] * x["net_kg_each"] for x in s["package_breakdown"]), s["net_kg"])
        self.assertAlmostEqual(s["net_kg"] + s["packages"] * s["tare_kg_each"], s["gross_kg"])

    def test_invoice_goods_freight_total(self):
        s = self.case["shipment"]
        self.assertAlmostEqual(s["goods_value_usd"] + s["freight_usd"], s["invoice_total_usd"])

    def test_amendment_changes_deadline_and_is_applied(self):
        t = self.case["timeline"]
        self.assertGreater(t["shipment_document_date_relative_day"], t["original_latest_shipment_relative_day"])
        self.assertLessEqual(t["shipment_document_date_relative_day"], t["amended_latest_shipment_relative_day"])
        self.assertLessEqual(t["shipment_document_date_relative_day"], t["amended_expiry_relative_day"])

    def test_not_above_does_not_prove_strictly_less(self):
        radiation = self.case["document_observations"]["radiation_certificate"]
        self.assertEqual(radiation["wording_of_result"], "not above 50 Bq/kg")
        self.assertEqual(radiation["lc_threshold_wording"], "strictly less than 50 Bq/kg")
        self.assertFalse(radiation["strict_lc_threshold_proven"])

    def test_certificates_from_same_issuer_are_not_independent(self):
        shared = self.case["document_observations"]["shared_certificate_issuer"]
        self.assertTrue(shared["same_named_individual_and_license_appear_on_all_three_certificates"])
        self.assertEqual(shared["evidence_independence"], "NOT_INDEPENDENT_BY_ISSUER_IDENTITY")

    def test_truck_receipt_copy_does_not_satisfy_original_requirement(self):
        receipt = self.case["document_observations"]["truck_receipt"]
        self.assertEqual(receipt["negotiability_marking"], "NON-NEGOTIABLE COPY")
        self.assertFalse(receipt["satisfies_original_clean_receipt_requirement"])

    def test_case_is_not_gold_or_fully_compliant(self):
        self.assertFalse(self.case["label"]["gold_label"])
        self.assertEqual(self.case["checks"]["overall_documentary_compliance"], "NOT_DETERMINED")


if __name__ == "__main__":
    unittest.main()
