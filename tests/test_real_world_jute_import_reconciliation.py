import json
import unittest
from pathlib import Path

CASE = (
    Path(__file__).resolve().parents[1]
    / "data" / "real_world_validation" / "cases" / "rwd_exim_007_redacted.json"
)


class RealWorldJuteImportReconciliationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = json.loads(CASE.read_text(encoding="utf-8"))

    def test_two_lots_are_separate_and_reconcile(self):
        lots = self.case["shipments"]
        self.assertEqual([x["invoice_alias"] for x in lots], ["02", "03"])
        self.assertEqual(len({x["truck_receipt_alias"] for x in lots}), 2)
        self.assertEqual(len({x["SAFTA_certificate_alias"] for x in lots}), 2)
        self.assertEqual(len({x["Indian_bill_of_entry_alias"] for x in lots}), 2)
        for lot in lots:
            with self.subTest(invoice=lot["invoice_alias"]):
                self.assertEqual(lot["net_kg"], lot["pieces"] * lot["weight_per_bag_kg"])
                self.assertEqual(lot["Indian_customs_net_kg"], lot["net_kg"])
                self.assertEqual(lot["Indian_customs_gross_kg"], lot["gross_kg"])
                self.assertEqual(lot["Indian_customs_invoice_value_usd"], lot["invoice_value_usd"])

    def test_combined_quantity_and_value(self):
        r = self.case["cross_document_reconciliation"]
        self.assertEqual(r["total_bales"], 84)
        self.assertEqual(r["total_pieces"], 33600)
        self.assertEqual(r["total_net_kg"], 13944)
        self.assertEqual(r["total_gross_kg"], 14448)
        self.assertAlmostEqual(r["total_invoice_value_usd"], 3595.2)

    def test_origin_and_oil_test_records_are_lot_specific(self):
        lots = self.case["shipments"]
        self.assertEqual(lots[0]["oil_content_percent_dry_basis"], 1.92)
        self.assertEqual(lots[1]["oil_content_percent_dry_basis"], 1.86)
        self.assertNotEqual(lots[0]["SAFTA_certificate_alias"], lots[1]["SAFTA_certificate_alias"])

    def test_tariff_code_difference_is_not_called_misclassification(self):
        finding = self.case["findings"][0]
        self.assertEqual(finding["status"], "requires_classification_review")
        self.assertIn("may explain", finding["caveat"])
        self.assertEqual(self.case["checks"]["tariff_code_crosswalk"], "REVIEW_REQUIRED")

    def test_customs_completion_is_not_overstated(self):
        self.assertEqual(
            self.case["checks"]["customs_payment_and_out_of_charge"],
            "NOT_DETERMINED",
        )
        self.assertFalse(self.case["label"]["gold_label"])


if __name__ == "__main__":
    unittest.main()
