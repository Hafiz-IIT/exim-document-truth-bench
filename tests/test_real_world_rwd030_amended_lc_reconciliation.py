import json
import unittest
from pathlib import Path

CASE = Path(__file__).resolve().parents[1] / "data" / "real_world_validation" / "cases" / "rwd_exim_030_redacted.json"

class RWDExim030Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = json.loads(CASE.read_text(encoding="utf-8"))

    def test_two_partial_shipments_reconcile(self):
        self.assertEqual(self.case["aggregate_source_quantity_kg"], 144810)
        self.assertEqual(self.case["aggregate_source_invoice_value_usd"], 38374.65)
        self.assertEqual(self.case["remaining_source_quantity_kg"], 5190)
        self.assertEqual(self.case["remaining_source_value_usd"], 1375.35)

    def test_amendment_makes_second_shipment_date_valid(self):
        amendment = self.case["credit"]["amendment_01"]
        self.assertEqual(amendment["latest_shipment_new"], "2026-02-23")
        self.assertLessEqual("2026-02-15", amendment["latest_shipment_new"])
        self.assertEqual(amendment["expiry_new"], "2026-03-16")
        self.assertIn("reconciled_by_bank_swift_amendment", [f["status"] for f in self.case["findings"]])

    def test_invoice_bag_arithmetic_and_unit_price(self):
        self.assertEqual(1130 * 37 + 700 * 40, 69810)
        for shipment in self.case["shipments"]:
            self.assertEqual(round(shipment["source_quantity_kg"] * 0.265, 2), shipment["source_total_usd"])

    def test_original_truck_receipt_remains_unverified(self):
        self.assertTrue(all(s["truck_receipt_copy_marked_non_negotiable"] for s in self.case["shipments"]))
        self.assertIn("original_presentation_unverified", self.case["findings"][3]["status"])

    def test_case_not_gold_labelled(self):
        self.assertFalse(self.case["label"]["gold_label"])

if __name__ == "__main__":
    unittest.main()
