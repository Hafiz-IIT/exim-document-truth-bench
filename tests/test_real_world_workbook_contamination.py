import json
import unittest
from pathlib import Path

CASE_PATH = (
    Path(__file__).resolve().parents[1]
    / "data" / "real_world_validation" / "cases" / "rwd_exim_004_redacted.json"
)


class RealWorldWorkbookContaminationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = json.loads(CASE_PATH.read_text(encoding="utf-8"))

    def test_invoice_and_packing_arithmetic(self):
        s = self.case["shipment_120"]
        self.assertEqual(s["package_count"] * s["package_weight_kg"], s["net_kg"])
        self.assertAlmostEqual(s["net_kg"] + s["package_count"] * s["tare_kg_each"], s["gross_kg"])
        self.assertAlmostEqual(s["goods_value_usd"] + s["freight_usd"], s["invoice_total_usd"])

    def test_cumulative_authorization_delta_matches_prior_shipment(self):
        a = self.case["authorization"]
        self.assertAlmostEqual(
            a["used_after_shipment_120_mt"] - a["used_after_shipment_115_mt"],
            a["incremental_usage_mt"],
        )
        self.assertAlmostEqual(
            a["incremental_usage_mt"],
            self.case["related_shipment_115"]["net_kg"] / 1000,
        )
        self.assertAlmostEqual(
            a["authorized_quantity_mt"] - a["used_after_shipment_120_mt"],
            a["balance_after_shipment_120_mt"],
        )

    def test_workbook_lc_reference_conflict_is_preserved(self):
        w = self.case["workbook_structure"]
        self.assertNotEqual(w["lc_sheet_reference"], w["invoice_sheet_reference"])
        self.assertNotEqual(w["lc_sheet_reference"], w["margs_packing_list_sheet_reference"])
        self.assertEqual(
            self.case["checks"]["workbook_lc_reference_consistency"],
            "FAIL",
        )

    def test_mixed_entity_and_stale_sheet_are_not_ignored(self):
        w = self.case["workbook_structure"]
        self.assertTrue(w["other_exporter_packing_list_present"])
        self.assertTrue(w["stale_proforma_reference_in_truck_receipt_sheet"])
        self.assertTrue(w["formula_errors_in_t_r_1_sheet"])

    def test_non_negotiable_receipt_is_not_treated_as_original(self):
        receipt = self.case["document_observations"]["current_truck_receipt_docx"]
        self.assertEqual(receipt["negotiability_marking"], "NON-NEGOTIABLE COPY")

    def test_case_is_not_gold_or_compliance_pass(self):
        self.assertFalse(self.case["label"]["gold_label"])
        self.assertEqual(
            self.case["checks"]["overall_documentary_compliance"],
            "NOT_DETERMINED",
        )


if __name__ == "__main__":
    unittest.main()
