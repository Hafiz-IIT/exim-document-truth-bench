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
        self.assertEqual(result["status"], "PROVISIONAL_OCR_CANDIDATE_CONFLICTS")
        finding = next(x for x in self.case["findings"] if x["id"] == "F-2402")
        self.assertEqual(finding["status"], "ocr_candidate_conflict")
        self.assertIn("VISUALLY", finding["action"])

    def test_missing_packet_documents_are_not_claimed_absent_globally(self):
        completeness = self.case["reconciliations"]["lc_document_completeness"]
        self.assertEqual(completeness["status"], "INCOMPLETE_PACKET_RELATIVE_TO_REVIEWED_MT700_REQUIREMENTS")
        self.assertIn("NOT_OBSERVED_IN_THIS_PACKET", completeness["certificate_of_origin"])
        self.assertFalse(self.case["label"]["gold_label"])


if __name__ == "__main__":
    unittest.main()
