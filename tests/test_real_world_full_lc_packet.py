import json
import unittest
from pathlib import Path

CASE_PATH = (
    Path(__file__).resolve().parents[1]
    / "data" / "real_world_validation" / "cases" / "rwd_exim_005_redacted.json"
)


class RealWorldFullLCPacketTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = json.loads(CASE_PATH.read_text(encoding="utf-8"))

    def test_invoice_and_packing_arithmetic(self):
        s = self.case["shipment_063"]
        self.assertEqual(s["packages"] * s["package_weight_kg"], s["net_kg"])
        self.assertAlmostEqual(s["net_kg"] + s["packages"] * s["tare_kg_each"], s["gross_kg"])
        self.assertAlmostEqual(
            s["goods_value_usd"] + s["freight_usd"],
            s["invoice_total_usd"],
        )

    def test_lc_date_window_and_partial_shipment(self):
        s = self.case["shipment_063"]
        self.assertEqual(s["partial_shipments"], "allowed")
        self.assertLessEqual(s["net_kg"] / 1000, s["lc_quantity_mt"] * 1.1)
        self.assertLess(s["lc_issue_relative_day"], s["invoice_and_shipment_document_relative_day"])
        self.assertLess(s["invoice_and_shipment_document_relative_day"], s["latest_shipment_relative_day"])
        self.assertLess(s["invoice_and_shipment_document_relative_day"], s["lc_expiry_relative_day"])

    def test_strict_radiation_threshold_is_not_proven(self):
        radiation = self.case["document_observations"]["certificates"]["radiation"]
        self.assertEqual(radiation["certificate_wording"], "The radiation level is not above 50 Bq/kg.")
        self.assertEqual(radiation["lc_wording"], "less than 50 Bq/kg")
        self.assertFalse(radiation["strict_threshold_proven"])

    def test_three_certificates_are_one_shared_issuer_cluster(self):
        cluster = self.case["document_observations"]["certificates"]["shared_issuer_cluster"]
        self.assertTrue(cluster["same_issuer_for_phyto_health_radiation"])
        self.assertEqual(cluster["evidence_independence"], "ONE_SHARED_ISSUER_CLUSTER")

    def test_original_truck_receipt_is_not_in_packet(self):
        receipt = self.case["document_observations"]["truck_receipt"]
        self.assertEqual(receipt["marking"], "NON-NEGOTIABLE COPY")
        self.assertFalse(receipt["original_receipt_present_in_packet"])
        self.assertTrue(receipt["LC_requires_original_plus_three_copies"])

    def test_authorization_usage_outlier_and_later_reconciliation(self):
        ledger = self.case["authorization"]["ledger_analysis"]
        self.assertAlmostEqual(ledger["invoice_065_intermediate_excess_mt"], 0.29)
        self.assertAlmostEqual(
            ledger["after_invoice_065_expected_used_mt"],
            ledger["invoice_066_reported_used_mt"],
        )
        self.assertEqual(ledger["status"], "ONE_INTERMEDIATE_0.29_MT_USAGE_OUTLIER; LATER_INVOICES_066_AND_067_RECONCILE")
        self.assertTrue(ledger["invoice_067_delta_matches_invoice_066_quantity"])

    def test_customs_LEO_is_present_but_not_overclaimed(self):
        leo = self.case["document_observations"]["customs_LEO"]
        self.assertTrue(leo["shipping_bill_record_present"])
        self.assertEqual(leo["LEO_date_relative_to_invoice"], 5)

    def test_case_is_not_gold(self):
        self.assertFalse(self.case["label"]["gold_label"])
        self.assertEqual(self.case["checks"]["overall_documentary_compliance"], "NOT_DETERMINED")


if __name__ == "__main__":
    unittest.main()
