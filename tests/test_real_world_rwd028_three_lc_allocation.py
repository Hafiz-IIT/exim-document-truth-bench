import json
import unittest
from pathlib import Path

CASE = Path(__file__).resolve().parents[1] / "data" / "real_world_validation" / "cases" / "rwd_exim_028_redacted.json"

class RWDExim028Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = json.loads(CASE.read_text(encoding="utf-8"))

    def test_three_lc_chains_have_expected_conditional_overruns(self):
        chains = self.case["credit_chains"]
        self.assertEqual(len(chains), 3)
        self.assertEqual(
            [(c["aggregate_transformed_quantity_kg"], c["transformed_quantity_overrun_kg"]) for c in chains],
            [(21996.5, 1996.5), (53142.4, 3142.4), (54318.8, 4318.8)],
        )
        self.assertEqual(
            [(c["aggregate_transformed_invoice_value_usd"], c["transformed_value_overrun_usd"]) for c in chains],
            [(7148.862, 648.862), (17271.28, 1021.28), (17653.61, 1403.61)],
        )

    def test_duplicate_invoice_007_is_counted_once(self):
        chain = self.case["credit_chains"][1]
        invoice007 = [i for i in chain["invoices"] if i["alias"] == "INV-BETA-007"]
        self.assertEqual(len(invoice007), 1)
        self.assertTrue(invoice007[0]["count_once"])
        self.assertEqual(invoice007[0]["duplicate_email_count"], 2)

    def test_fin799_correction_and_email_mt700_amount_mismatch_are_preserved(self):
        chain = self.case["credit_chains"][0]
        self.assertIn("/2", chain["correction_reference"])
        mismatch = chain["email_field_mismatch"]
        self.assertEqual(mismatch["invoices_004_and_005_email_body_lc_amount_usd"], 150000)
        self.assertEqual(mismatch["bank_MT700_lc_amount_usd"], 65000)
        self.assertEqual(mismatch["later_invoice_016_email_lc_amount_usd"], 65000)

    def test_public_values_are_scaled_and_case_is_not_gold_labelled(self):
        self.assertEqual(self.case["redaction"]["weights_and_USD_amounts_scaled_by_0_1"], True)
        self.assertEqual(self.case["portfolio_summary"]["conditional_total_quantity_overrun_kg"], 9457.7)
        self.assertIn("does not establish over-shipment", self.case["scope"])

if __name__ == "__main__":
    unittest.main()
