import json
import unittest
from pathlib import Path


CASE = Path(__file__).parents[1] / "data" / "real_world_validation" / "cases" / "rwd_exim_026_redacted.json"


class October2025FreshInvoiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = json.loads(CASE.read_text(encoding="utf-8"))

    def test_invoice_versions_preserve_reissue_and_one_cent_difference(self):
        versions = self.case["invoice_versions"]
        self.assertEqual(len(versions), 2)
        self.assertEqual(versions[0]["invoice_total_usd"], versions[1]["invoice_total_usd"])
        self.assertAlmostEqual(versions[0]["source_freight_usd"] - versions[1]["source_freight_usd"], 0.01)
        self.assertAlmostEqual(versions[0]["freight_usd"] - versions[1]["freight_usd"], 0.001)
        self.assertAlmostEqual(versions[0]["arithmetic_difference_usd"], 0.001)
        self.assertEqual(versions[1]["arithmetic_difference_usd"], 0)

    def test_invoice_packing_weights_and_authorization_arithmetic(self):
        s = self.case["shipment"]
        self.assertAlmostEqual(s["packages"] * s["bag_net_weight_kg"], s["net_weight_kg"])
        self.assertAlmostEqual(s["net_weight_kg"] + s["packages"] * 0.01, s["gross_weight_kg"])
        self.assertAlmostEqual(s["authorization_used_mt"] + s["authorization_balance_mt"], s["authorization_total_mt"])

    def test_non_negotiable_receipt_does_not_satisfy_original_requirement(self):
        s = self.case["shipment"]
        self.assertEqual(s["truck_receipt_form"], "NON-NEGOTIABLE COPY")
        lc = self.case["reconciliations"]["lc_receipt_form"]
        self.assertIn("one original truck receipt plus three non-negotiable copies", lc["lc_requirement"])
        self.assertEqual(lc["status"], "ORIGINAL_AND_FULL_SET_NOT_ESTABLISHED")

    def test_case_is_provisional_not_gold_label(self):
        self.assertFalse(self.case["label"]["gold_label"])
        self.assertEqual(self.case["checks"]["overall_documentary_compliance"], "NOT_DETERMINED")


if __name__ == "__main__":
    unittest.main()
