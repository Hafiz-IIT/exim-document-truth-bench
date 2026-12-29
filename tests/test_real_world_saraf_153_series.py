import json
import unittest
from pathlib import Path

CASE = (
    Path(__file__).resolve().parents[1]
    / "data" / "real_world_validation" / "cases" / "rwd_exim_008_redacted.json"
)


class RealWorldSaraf153SeriesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = json.loads(CASE.read_text(encoding="utf-8"))

    def test_invoice_153d_vehicle_checklist_preserves_15kg_difference(self):
        r = self.case["cross_document_reconciliation"]
        self.assertAlmostEqual(r["invoice_153D_gross_difference_mt"], 0.0075)
        self.assertEqual(r["invoice_153D_gross_difference_kg"], 7.5)
        self.assertEqual(self.case["shipments"][0]["export_checklist_packages"], 2700)

    def test_invoice_153e_checklist_reconciles(self):
        r = self.case["cross_document_reconciliation"]
        self.assertEqual(r["invoice_153E_gross_difference_mt"], 0)
        self.assertEqual(self.case["shipments"][1]["export_checklist_packages"], 985)

    def test_email_subject_153c_attachment_153e_is_not_silently_merged(self):
        separate = self.case["separate_invoice_153C_record"]
        self.assertEqual(separate["shipping_bill_alias"], "SB-5993591")
        self.assertFalse(separate["original_invoice_attachment_observed"])
        self.assertIn("attached four-page PDF is invoice 153E", separate["relation_to_email_subject"])

    def test_rodtep_status_is_historical_snapshot(self):
        obs = self.case["document_observations"]["RODTEP_pending_list"]
        self.assertEqual(obs["email_date"], "2021-12-20")
        self.assertEqual(obs["invoice_153D_status"], "Pending With Customs")
        self.assertEqual(obs["invoice_153E_status"], "Pending With Customs")

    def test_credit_terms_and_compliance_are_not_invented(self):
        self.assertFalse(self.case["documentary_credit"]["credit_document_attached"])
        self.assertEqual(self.case["checks"]["overall_documentary_compliance"], "NOT_DETERMINED")
        self.assertFalse(self.case["label"]["gold_label"])


if __name__ == "__main__":
    unittest.main()
