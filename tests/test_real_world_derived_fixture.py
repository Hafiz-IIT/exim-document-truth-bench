import json
import unittest
from pathlib import Path


CASE_PATH = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "real_world_validation"
    / "cases"
    / "rwd_exim_002_redacted.json"
)


class RealWorldDerivedFixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = json.loads(CASE_PATH.read_text(encoding="utf-8"))

    def test_package_breakdown_reconciles_to_net_weight(self):
        shipment = self.case["shipment"]
        computed = sum(
            item["count"] * item["net_kg_each"]
            for item in shipment["package_breakdown"]
        )
        self.assertEqual(computed, shipment["current_partial_shipment_net_kg"])
        self.assertEqual(sum(x["count"] for x in shipment["package_breakdown"]), shipment["packages"])

    def test_gross_weight_reconciles_to_declared_tare(self):
        shipment = self.case["shipment"]
        expected = shipment["current_partial_shipment_net_kg"] + (
            shipment["packages"] * shipment["tare_kg_each"]
        )
        self.assertAlmostEqual(expected, shipment["gross_kg"], places=6)

    def test_invoice_arithmetic_reconciles(self):
        obs = self.case["document_observations"]["invoice"]
        self.assertAlmostEqual(
            obs["goods_value_usd"] + obs["freight_usd"],
            obs["total_usd"],
            places=6,
        )
        self.assertEqual(obs["net_kg"], self.case["shipment"]["current_partial_shipment_net_kg"])

    def test_cross_email_authorization_usage_reconciles(self):
        auth = self.case["authorization"]
        self.assertAlmostEqual(
            auth["first_partial_shipment_invoice_019_mt"] + auth["second_partial_shipment_invoice_020_mt"],
            auth["cumulative_used_after_two_shipments_mt"],
            places=6,
        )
        self.assertAlmostEqual(
            auth["authorized_quantity_mt"] - auth["cumulative_used_after_two_shipments_mt"],
            auth["balance_mt"],
            places=6,
        )

    def test_documentary_form_mismatch_is_not_silently_approved(self):
        receipt = self.case["document_observations"]["truck_receipt"]
        self.assertEqual(receipt["negotiability_marking"], "NON-NEGOTIABLE COPY")
        self.assertFalse(receipt["satisfies_original_to_order_requirement"])
        self.assertFalse(self.case["label"]["gold_label"])
        self.assertEqual(
            self.case["checks"]["overall_documentary_compliance"],
            "NOT_DETERMINED",
        )

    def test_health_issuer_authority_remains_unverified(self):
        health = self.case["document_observations"]["health_certificate"]
        self.assertEqual(health["authority_status"], "REQUIRES_INDEPENDENT_VERIFICATION")

    def test_fixture_declares_transformation_and_excludes_source_pdfs(self):
        redaction = self.case["redaction"]
        self.assertTrue(redaction["source_pdfs_committed"] is False)
        self.assertTrue(redaction["all_numeric_transaction_values_consistently_transformed"])
        self.assertTrue(redaction["public_values_are_not_source_values"])


if __name__ == "__main__":
    unittest.main()
