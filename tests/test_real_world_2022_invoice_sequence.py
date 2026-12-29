import json
import unittest
from pathlib import Path

CASE = (
    Path(__file__).resolve().parents[1]
    / "data" / "real_world_validation" / "cases" / "rwd_exim_005_redacted.json"
)


class RealWorld2022AuthorizationSequenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = json.loads(CASE.read_text(encoding="utf-8"))

    def test_later_invoice_usage_deltas_match_prior_shipments(self):
        a = self.case["authorization"]
        seq = {x["invoice_alias"]: x for x in a["related_invoices"]}
        self.assertAlmostEqual(
            seq["064"]["reported_used_mt"] - a["invoice_063_reported_used_mt"],
            self.case["shipment_063"]["net_kg"] / 1000,
        )
        ledger = a["ledger_analysis"]
        self.assertAlmostEqual(
            seq["066"]["reported_used_mt"],
            ledger["after_invoice_065_expected_used_mt"],
        )
        self.assertAlmostEqual(
            seq["066"]["reported_used_mt"] - seq["064"]["reported_used_mt"],
            seq["064"]["net_mt"] + seq["065"]["net_mt"],
        )
        self.assertAlmostEqual(
            seq["067"]["reported_used_mt"] - seq["066"]["reported_used_mt"],
            seq["067"]["net_mt"],
        )

    def test_intermediate_029_outlier_is_preserved_not_silently_corrected(self):
        ledger = self.case["authorization"]["ledger_analysis"]
        self.assertAlmostEqual(ledger["invoice_065_intermediate_excess_mt"], 0.29)
        self.assertEqual(
            ledger["status"],
            "ONE_INTERMEDIATE_0.29_MT_USAGE_OUTLIER; LATER_INVOICES_066_AND_067_RECONCILE",
        )
        self.assertIn("cause remains unassigned", ledger["caveat"])

    def test_invoice_067_customs_fields_are_consistent(self):
        d = self.case["document_observations"]["related_invoice_067"]
        self.assertAlmostEqual(d["net_mt"], 26.381 / 2)
        self.assertEqual(d["package_count"], 713)
        self.assertAlmostEqual(d["gross_kg"], 13261.8)
        self.assertEqual(d["lc_alias"], "LC-E")
        self.assertEqual(d["customs_shipping_bill_alias"], "SB-067")

    def test_case_is_provisional_not_gold(self):
        self.assertFalse(self.case["label"]["gold_label"])
        self.assertEqual(
            self.case["checks"]["overall_documentary_compliance"],
            "NOT_DETERMINED",
        )


if __name__ == "__main__":
    unittest.main()
