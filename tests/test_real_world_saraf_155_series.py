import json
import unittest
from pathlib import Path

CASE = (
    Path(__file__).resolve().parents[1]
    / "data" / "real_world_validation" / "cases" / "rwd_exim_009_redacted.json"
)


class RealWorldSaraf155SeriesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = json.loads(CASE.read_text(encoding="utf-8"))

    def test_invoice_arithmetic_and_cross_invoice_totals(self):
        shipments = self.case["shipments"]
        for shipment in shipments:
            with self.subTest(invoice=shipment["invoice_alias"]):
                self.assertAlmostEqual(shipment["goods_value_usd"] + shipment["freight_usd"], shipment["invoice_total_usd"])
        totals = self.case["cross_invoice_reconciliation"]
        self.assertAlmostEqual(sum(x["invoice_total_usd"] for x in shipments), totals["total_invoice_value_usd"])
        self.assertAlmostEqual(sum(x["net_mt"] for x in shipments), totals["total_net_mt"])

    def test_export_checklists_are_incomplete(self):
        for shipment in self.case["shipments"]:
            self.assertEqual(shipment["export_checklist_page_observed"], "1_of_2")
            self.assertIn("PAGE_2_NOT_ATTACHED", shipment["export_checklist_complete_package_total"])

    def test_two_shipping_bills_are_distinct_and_match_rodtep_list(self):
        shipments = self.case["shipments"]
        self.assertEqual(shipments[0]["shipping_bill_alias"], "SB-5985400")
        self.assertEqual(shipments[1]["shipping_bill_alias"], "SB-5985424")
        self.assertEqual(
            self.case["document_observations"]["RODTEP_pending_list"]["both_statuses"],
            "Pending With Customs",
        )

    def test_credit_limit_not_invented(self):
        self.assertEqual(
            self.case["cross_invoice_reconciliation"]["aggregate_credit_utilization"],
            "NOT_DETERMINED",
        )
        self.assertFalse(self.case["label"]["gold_label"])
        self.assertEqual(self.case["checks"]["overall_documentary_compliance"], "NOT_DETERMINED")


if __name__ == "__main__":
    unittest.main()
