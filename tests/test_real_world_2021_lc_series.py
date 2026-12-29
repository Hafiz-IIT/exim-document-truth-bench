import json
import unittest
from pathlib import Path

CASE = (
    Path(__file__).resolve().parents[1]
    / "data" / "real_world_validation" / "cases" / "rwd_exim_006_redacted.json"
)


class RealWorld2021LCSeriesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = json.loads(CASE.read_text(encoding="utf-8"))

    def test_each_partial_shipment_arithmetic(self):
        for shipment in self.case["shipments"]:
            with self.subTest(invoice=shipment["invoice_alias"]):
                self.assertAlmostEqual(
                    shipment["net_kg"] + shipment["packages"] * shipment["tare_kg_each"],
                    shipment["gross_kg"],
                )
                self.assertAlmostEqual(
                    shipment["goods_value_usd"] + shipment["freight_usd"],
                    shipment["invoice_total_usd"],
                )

    def test_all_partial_shipments_reconcile_to_credit(self):
        shipments = self.case["shipments"]
        lc = self.case["lc"]
        totals = self.case["cross_shipment_reconciliation"]
        self.assertAlmostEqual(sum(x["net_mt"] for x in shipments), totals["total_net_mt"])
        self.assertAlmostEqual(sum(x["invoice_total_usd"] for x in shipments), totals["total_invoice_value_usd"])
        self.assertLessEqual(totals["total_net_mt"], lc["goods_quantity_mt"] * (1 + lc["tolerance_percent"] / 100))
        self.assertLessEqual(totals["total_invoice_value_usd"], lc["amount_usd"])

    def test_shipment_dates_fit_lc_window(self):
        for shipment in self.case["shipments"]:
            self.assertGreaterEqual(shipment["shipment_date_relative_day"], self.case["lc"]["issue_relative_day"])
            self.assertLessEqual(shipment["shipment_date_relative_day"], self.case["lc"]["latest_shipment_relative_day"])

    def test_supplier_purchase_bills_reconcile_to_invoice_006(self):
        supplier = self.case["shipments"][1]["supplier_purchase_bills"]
        self.assertEqual(sum(supplier["package_counts"]), self.case["shipments"][1]["packages"])
        self.assertAlmostEqual(sum(supplier["quantity_quintals"]) / 10, self.case["shipments"][1]["net_mt"])

    def test_copy_receipts_and_draft_origins_are_not_overstated(self):
        obs = self.case["document_observations"]
        self.assertEqual(obs["truck_receipts"]["all_three_inspected_receipts_marked"], "NON-NEGOTIABLE COPY")
        self.assertFalse(obs["truck_receipts"]["original_clean_receipts_present_in_inspected_packets"])
        self.assertEqual(obs["certificate_of_origin"]["all_three_attached_copies_marked"], "DRAFT")
        self.assertFalse(self.case["label"]["gold_label"])

    def test_customs_coverage_is_partial(self):
        shipments = {x["invoice_alias"]: x for x in self.case["shipments"]}
        self.assertFalse(shipments["005"]["customs_LEO_observed"])
        self.assertTrue(shipments["006"]["customs_LEO_observed"])
        self.assertTrue(shipments["007"]["customs_LEO_observed"])

    def test_radiation_certificate_is_extra_not_lc_required(self):
        radiation = self.case["document_observations"]["radiation"]
        self.assertFalse(radiation["lc_requires_radiation_certificate"])
        self.assertEqual(radiation["reported_result"], "less than 10 Bq/kg for Caesium-134 and Caesium-137")

    def test_case_is_not_gold_or_compliance_pass(self):
        self.assertFalse(self.case["label"]["gold_label"])
        self.assertEqual(self.case["checks"]["overall_documentary_compliance"], "NOT_DETERMINED")


if __name__ == "__main__":
    unittest.main()
