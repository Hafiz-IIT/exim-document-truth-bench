import json
import unittest
from pathlib import Path

CASE = Path(__file__).resolve().parents[1] / "data" / "real_world_validation" / "cases" / "rwd_exim_017_redacted.json"

class AyazInvoice120WorkbookIntegrityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = json.loads(CASE.read_text(encoding="utf-8"))

    def test_public_transform_preserves_bag_count_and_weight(self):
        s = self.case["workbook_summary"]
        self.assertEqual(s["packages"], 1000)
        self.assertEqual(s["bag_net_kg"], 25)
        self.assertAlmostEqual(s["net_weight_mt"], 25)
        self.assertAlmostEqual(s["gross_weight_mt"], 25.05)

    def test_lc_references_conflict_across_sheets(self):
        self.assertEqual(self.case["workbook_summary"]["invoice_declared_credit_alias"], "LC-086324012204")
        self.assertEqual(self.case["workbook_summary"]["lc_tab_credit_alias"], "LC-086324012162")

    def test_stale_transport_tabs_are_not_accepted_as_final_receipt(self):
        self.assertIn("stale prior-transaction references", self.case["observed_internal_conflicts"][1]["assessment"])
        self.assertFalse(self.case["label"]["gold_label"])

    def test_authorization_usage_progression_is_supported_by_invoice115(self):
        self.assertIn("82.843 MT increase", self.case["observed_internal_conflicts"][6]["assessment"])

    def test_duplicate_packing_list_and_unsigned_certificates_are_flagged(self):
        fields = {x["field"] for x in self.case["observed_internal_conflicts"]}
        self.assertIn("duplicate_packing_list_sheets", fields)
        self.assertIn("certificate_tabs_not_finally_issued", fields)

if __name__ == "__main__":
    unittest.main()
