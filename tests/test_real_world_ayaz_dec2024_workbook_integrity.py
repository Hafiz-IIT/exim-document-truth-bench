import json
import unittest
from pathlib import Path

CASE = Path(__file__).resolve().parents[1] / "data" / "real_world_validation" / "cases" / "rwd_exim_017_redacted.json"

class AyazDecember2024WorkbookIntegrityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = json.loads(CASE.read_text(encoding="utf-8"))

    def test_current_invoice_quantity_and_arithmetic(self):
        s = self.case["workbook_summary"]
        a = self.case["workbook_arithmetic"]
        self.assertAlmostEqual(s["packages"] * s["bag_net_kg"] / 1000, s["net_weight_mt"])
        self.assertAlmostEqual(s["net_weight_mt"] + s["packages"] * 0.00005, s["gross_weight_mt"])
        self.assertIn("USD 1,875", a["goods_value"])
        self.assertIn("USD 25", a["freight"])

    def test_invoice_and_lc_tab_credit_references_conflict(self):
        s = self.case["workbook_summary"]
        self.assertNotEqual(s["invoice_declared_credit_alias"], s["lc_tab_credit_alias"])

    def test_truck_receipt_template_has_stale_credit_and_pi_references(self):
        findings = self.case["observed_internal_conflicts"]
        self.assertTrue(any(x["id"] == "F-1702" for x in findings))

    def test_unrelated_duplicate_packing_sheet_and_broken_refs_flagged(self):
        findings = self.case["observed_internal_conflicts"]
        self.assertTrue(any(x["id"] == "F-1704" for x in findings))

    def test_not_a_gold_label(self):
        self.assertFalse(self.case["label"]["gold_label"])

if __name__ == "__main__":
    unittest.main()
