import json
import unittest
from pathlib import Path

CASE = Path(__file__).resolve().parents[1] / "data" / "real_world_validation" / "cases" / "rwd_exim_019_redacted.json"

class AyazDecember2021CoOMismatchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = json.loads(CASE.read_text(encoding="utf-8"))

    def test_invoice_packing_and_supporting_certificates_agree(self):
        r = self.case["reconciliations"]
        self.assertTrue(r["invoice_packing_list"]["weights_and_values_match"])
        self.assertTrue(r["invoice_phyto_radiation_fumigation"]["commodity_and_net_weight_match"])

    def test_draft_coo_has_wrong_invoice_and_quantity(self):
        r = self.case["reconciliations"]["certificate_of_origin"]
        self.assertTrue(r["mismatch"])
        self.assertNotEqual(r["invoice_reference"], r["certificate_reference"])
        self.assertNotEqual(r["invoice_packages"], r["certificate_packages"])

    def test_receipt_is_copy_and_gold_label_is_false(self):
        self.assertEqual(self.case["shipment"]["truck_receipt_status"], "NON_NEGOTIABLE_COPY")
        self.assertFalse(self.case["label"]["gold_label"])

if __name__ == "__main__":
    unittest.main()
