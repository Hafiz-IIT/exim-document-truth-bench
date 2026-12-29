import json
from pathlib import Path
import unittest


CASE = Path(__file__).parents[1] / "data" / "real_world_validation" / "cases" / "rwd_exim_024_redacted.json"


class VamaSep2026Invoice003Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = json.loads(CASE.read_text(encoding="utf-8"))

    def test_package_and_net_weight_arithmetic(self):
        shipment = self.case["shipment"]
        self.assertEqual(sum(shipment["bag_counts"]), shipment["packages"])
        self.assertAlmostEqual(
            sum(c * w for c, w in zip(shipment["bag_counts"], shipment["bag_net_weights_kg"])),
            shipment["net_weight_kg"],
            places=6,
        )

    def test_invoice_goods_freight_and_total_reconcile(self):
        s = self.case["shipment"]
        goods = s["net_weight_kg"] * s["goods_rate_usd_per_kg"]
        freight = s["net_weight_kg"] * s["freight_rate_usd_per_kg"]
        self.assertAlmostEqual(goods, s["goods_value_usd"], places=2)
        self.assertAlmostEqual(freight, s["freight_usd"], places=2)
        self.assertAlmostEqual(goods + freight, s["invoice_total_usd"], places=2)

    def test_authorization_arithmetic_and_validity(self):
        s = self.case["shipment"]
        self.assertAlmostEqual(s["authorization_used_mt"] + s["authorization_balance_mt"],
                               s["authorization_total_mt"], places=8)
        self.assertLessEqual(s["invoice_date"], s["authorization_valid_until"])
        self.assertGreaterEqual(s["invoice_date"], s["authorization_date"])

    def test_ocr_candidate_conflicts_are_not_asserted_as_confirmed(self):
        result = self.case["reconciliations"]["invoice_packing"]
        self.assertEqual(result["status"], "PASS_VISUAL_PAGE_REVIEW")
        finding = next(x for x in self.case["findings"] if x["id"] == "F-2402")
        self.assertEqual(finding["status"], "visually_confirmed_match")
        self.assertIn("VISUALLY", finding["action"])



    def test_linked_invoice_004_authorization_delta_reconciles_but_prior_gap_remains(self):
        sequence = self.case["reconciliations"]["authorization"]["cross_invoice_progression"]
        self.assertAlmostEqual(sequence["cumulative_used_after_invoice_004_mt_transformed"] - sequence["cumulative_used_after_invoice_003_mt_transformed"], sequence["invoice_004_shipment_mt_transformed"], places=8)
        self.assertAlmostEqual(sequence["invoice_002_shipment_mt_transformed"] + sequence["invoice_003_shipment_mt_transformed"], 37.5069, places=8)
        self.assertAlmostEqual(sequence["cumulative_used_after_invoice_003_mt_transformed"] - 37.5069, 9.9999, places=8)
        self.assertEqual(sequence["status"], "INVOICE_003_TO_004_CUMULATIVE_DELTA_RECONCILES; EARLIER_USAGE_GAP_UNRESOLVED")

    def test_truck_receipt_is_visually_reviewed_but_non_negotiable_copy(self):
        receipt = self.case["reconciliations"]["transport_receipt"]
        self.assertEqual(receipt["status"], "CONTENT_REVIEWED_NON_NEGOTIABLE_COPY")
        self.assertIn("NON-NEGOTIABLE COPY", receipt["document_form"])
        self.assertIn("full negotiable set", receipt["lc_comparison"])
        self.assertFalse(self.case["label"]["gold_label"])

    def test_missing_packet_documents_are_not_claimed_absent_globally(self):
        completeness = self.case["reconciliations"]["lc_document_completeness"]
        self.assertEqual(completeness["status"], "INCOMPLETE_ORIGINAL_PRESENTATION_EVIDENCE_RELATIVE_TO_REVIEWED_MT700_REQUIREMENTS")
        self.assertIn("NOT_OBSERVED_IN_THIS_PACKET", completeness["certificate_of_origin"])
        self.assertFalse(self.case["label"]["gold_label"])


if __name__ == "__main__":
    unittest.main()
