import json
from pathlib import Path
import unittest


CASE = Path(__file__).parents[1] / "data" / "real_world_validation" / "cases" / "rwd_exim_026_redacted.json"


class InvoiceReissueOct2025Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = json.loads(CASE.read_text(encoding="utf-8"))

    def test_fresh_invoice_corrects_one_cent_arithmetic_difference(self):
        v1, v2 = self.case["invoice_versions"]
        self.assertAlmostEqual(v1["displayed_arithmetic_sum_usd"] - v1["invoice_total_usd"], 0.001, places=8)
        self.assertAlmostEqual(v2["displayed_arithmetic_sum_usd"], v2["invoice_total_usd"], places=8)
        self.assertEqual(v1["invoice_total_usd"], v2["invoice_total_usd"])

    def test_shipment_package_and_weight_arithmetic(self):
        s = self.case["shipment"]
        self.assertAlmostEqual(s["packages"] * s["bag_net_weight_kg"], s["net_weight_kg"], places=6)
        self.assertAlmostEqual(s["net_weight_kg"] + 20.25, s["gross_weight_kg"], places=6)

    def test_non_negotiable_receipt_does_not_establish_lc_full_set(self):
        receipt = self.case["reconciliations"]["lc_receipt_form"]
        self.assertEqual(self.case["shipment"]["truck_receipt_form"], "NON-NEGOTIABLE COPY")
        self.assertEqual(receipt["status"], "ORIGINAL_AND_FULL_SET_NOT_ESTABLISHED")
        self.assertFalse(self.case["label"]["gold_label"])

    def test_authorization_arithmetic_is_not_overstated(self):
        s = self.case["shipment"]
        self.assertAlmostEqual(s["authorization_used_mt"] + s["authorization_balance_mt"], s["authorization_total_mt"], places=8)
        self.assertEqual(self.case["reconciliations"]["authorization"]["status"], "PER_INVOICE_ARITHMETIC_PASS; CURRENT_INCREMENT_RECONCILES; EARLIER_CROSS_INVOICE_LEDGER_GAPS_REMAIN_OPEN")


if __name__ == "__main__":
    unittest.main()
