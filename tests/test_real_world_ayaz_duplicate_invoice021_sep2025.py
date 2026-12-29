import json
from pathlib import Path
import unittest


CASE = Path(__file__).parents[1] / "data" / "real_world_validation" / "cases" / "rwd_exim_025_redacted.json"


class AyazDuplicateInvoice021Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = json.loads(CASE.read_text(encoding="utf-8"))

    def test_both_shipments_have_valid_internal_package_and_value_arithmetic(self):
        for shipment in self.case["shipments"]:
            with self.subTest(shipment=shipment["alias"]):
                self.assertEqual(sum(x["bags"] for x in shipment["package_mix"]), shipment["packages"])
                net = sum(x["bags"] * x["net_kg_each"] for x in shipment["package_mix"])
                self.assertAlmostEqual(net, shipment["net_weight_kg"], places=6)
                goods = net * shipment["goods_rate_usd_per_kg"]
                freight = net * shipment["freight_rate_usd_per_kg"]
                self.assertAlmostEqual(goods, shipment["goods_value_usd"], places=2)
                self.assertAlmostEqual(freight, shipment["freight_usd"], places=2)
                self.assertAlmostEqual(goods + freight, shipment["invoice_total_usd"], places=2)

    def test_duplicate_invoice_number_is_explicit_and_not_resolved_by_guess(self):
        a, b = self.case["shipments"]
        self.assertEqual(a["invoice_number"], b["invoice_number"])
        self.assertNotEqual(a["invoice_date"], b["invoice_date"])
        self.assertNotEqual(a["lc_alias"], b["lc_alias"])
        finding = next(x for x in self.case["findings"] if x["id"] == "F-2501")
        self.assertEqual(finding["status"], "confirmed_collision")
        self.assertFalse(self.case["label"]["gold_label"])

    def test_duplicate_truck_receipt_number_has_distinct_dates_and_weights(self):
        a, b = self.case["shipments"]
        self.assertEqual(a["truck_receipt_number"], b["truck_receipt_number"])
        self.assertNotEqual(a["truck_receipt_date"], b["truck_receipt_date"])
        self.assertNotEqual(a["net_weight_kg"], b["net_weight_kg"])
        self.assertEqual(a["truck_receipt_form"], "NON-NEGOTIABLE COPY")
        self.assertEqual(b["truck_receipt_form"], "NON-NEGOTIABLE COPY")

    def test_authorization_discrepancy_is_preserved(self):
        auth = self.case["reconciliations"]["authorization_progression"]
        self.assertAlmostEqual(auth["shipment_A_used_mt_transformed"] + self.case["shipments"][0]["authorization_balance_mt"], 100.0)
        self.assertAlmostEqual(auth["shipment_B_used_mt_transformed"] + self.case["shipments"][1]["authorization_balance_mt"], 100.0)
        self.assertAlmostEqual(auth["unexplained_delta_mt_transformed"], 19.5936)
        self.assertEqual(auth["status"], "PER_INVOICE_ARITHMETIC_PASS; CROSS_INVOICE_USAGE_AND_ISSUE_DATE_CONFLICT_UNRESOLVED")


    def test_extended_authorization_sequence_preserves_version_conflict_and_gaps(self):
        auth = self.case["reconciliations"]["authorization_progression"]
        deltas = auth["observed_deltas"]
        self.assertAlmostEqual(deltas[1]["delta_used_mt_transformed"], -8.3073, places=8)
        self.assertAlmostEqual(deltas[2]["difference_mt_transformed"], 0.4551, places=8)
        self.assertAlmostEqual(deltas[3]["difference_mt_transformed"], 0.0, places=8)
        self.assertAlmostEqual(deltas[4]["difference_mt_transformed"], 0.0, places=8)
        self.assertEqual(auth["status"], "AUTHORIZATION_VERSION_CONFLICT_AND_LEDGER_GAPS_CONFIRMED_IN_PRINTED_DOCUMENTS; CAUSE_UNRESOLVED")

    def test_both_receipt_forms_fail_to_establish_required_full_set(self):
        form = self.case["reconciliations"]["lc_document_form"]
        self.assertIn("non-negotiable copy", form["shipment_A"].lower())
        self.assertIn("does not establish the original", form["shipment_B"])
        self.assertEqual(self.case["checks"]["receipt_LC_compliance"], "NOT_ESTABLISHED_NON_NEGOTIABLE_COPIES")


if __name__ == "__main__":
    unittest.main()
