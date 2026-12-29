import json
import unittest
from pathlib import Path

CASE_PATH = (
    Path(__file__).resolve().parents[1]
    / "data" / "real_world_validation" / "cases" / "rwd_exim_003_redacted.json"
)


class RealWorldAuthorizationValidityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = json.loads(CASE_PATH.read_text(encoding="utf-8"))

    def test_authorization_expiry_conflict_is_not_silently_accepted(self):
        auth = self.case["document_observations"]["export_authorization"]
        self.assertEqual(auth["stated_validity_period_months"], 6)
        self.assertFalse(auth["amendment_extends_expiry"])
        self.assertEqual(auth["printed_signature_status"], "Signature Not Verified")
        self.assertEqual(auth["status"], "REQUIRES_CURRENT_AUTHORIZATION_OR_EXTENSION")
        self.assertEqual(
            self.case["checks"]["authorization_valid_on_shipment_date"],
            "CONFLICTING_DOCUMENTS",
        )

    def test_authorization_expiry_requires_external_evidence(self):
        self.assertIn(
            "locate a current DGFT authorization or formal extension covering the shipment date; verify the official digital signature/QR record",
            self.case["label"]["adjudication_required"],
        )


if __name__ == "__main__":
    unittest.main()
