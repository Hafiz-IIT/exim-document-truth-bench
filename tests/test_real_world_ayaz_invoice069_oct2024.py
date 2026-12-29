import json
import unittest
from pathlib import Path


CASE = Path(__file__).parents[1] / "data" / "real_world_validation" / "cases" / "rwd_exim_027_redacted.json"


class AyazInvoice069ProformaConflictTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = json.loads(CASE.read_text(encoding="utf-8"))

    def test_invoice_packing_and_value_arithmetic_reconcile(self):
        s = self.case["shipment"]
        self.assertEqual(s["packages"], 1351)
        self.assertAlmostEqual(s["packages"] * s["bag_net_weight_kg"], s["net_weight_kg"])
        self.assertAlmostEqual(s["net_weight_kg"] + 13.51, s["gross_weight_kg"])
        self.assertAlmostEqual(s["net_weight_kg"] * (s["goods_rate_usd_per_kg"] + s["freight_rate_usd_per_kg"]), s["invoice_total_usd"])

    def test_same_proforma_reference_has_unresolved_goods_rate_conflict(self):
        s = self.case["shipment"]
        pi = self.case["referenced_pi"]
        self.assertEqual(s["pi_reference"], pi["pi_alias"])
        self.assertNotEqual(s["goods_rate_usd_per_kg"], pi["goods_rate_usd_per_kg"])
        self.assertAlmostEqual(pi["goods_rate_usd_per_kg"] - s["goods_rate_usd_per_kg"], 0.02)
        self.assertEqual(self.case["reconciliations"]["proforma_reference"]["status"],
                         "SAME_PI_REFERENCE_ACROSS_MULTIPLE_LC_CHAINS; GOODS_RATE_CONFLICT_AND_CONDITIONAL_CUMULATIVE_PI_OVERRUN_UNRESOLVED")

    def test_email_body_document_list_exceeds_observed_attachments(self):
        manifest = self.case["reconciliations"]["email_attachment_manifest"]
        self.assertEqual(len(manifest["email_body_lists"]), 5)
        self.assertEqual(len(manifest["attachments_observed"]), 3)
        self.assertEqual(set(manifest["unattached_from_this_message"]), {"LC_copy", "proforma_invoice"})


    def test_prior_invoice_chain_visually_reconciles_to_same_pi_rate(self):
        pi = self.case["referenced_pi"]
        prior = pi["prior_shipments"]
        self.assertEqual([x["bags"] for x in prior[:3]], [1866, 1500, 1500])
        self.assertEqual([x["quantity_kg"] for x in prior[:3]], [6904.2, 7500, 7500])
        self.assertAlmostEqual(sum(x["quantity_kg"] for x in prior[:3]), 21904.2)
        self.assertAlmostEqual(sum(x["invoice_value_usd"] for x in prior[:3]), 6571.26)
        self.assertTrue(all(x["goods_rate_usd_per_kg"] == 0.295 for x in prior[:3]))
        self.assertAlmostEqual(pi["quantity_kg"] - pi["prior_shipments_total_quantity_kg"], 8095.8)
        self.assertAlmostEqual(pi["all_linked_invoice_quantity_kg"], 41901.6)
        self.assertAlmostEqual(pi["quantity_overrun_kg"], 11901.6)
        self.assertAlmostEqual(pi["all_linked_invoice_value_usd"], 12170.532)
        self.assertAlmostEqual(pi["value_overrun_usd"], 3170.532)
        self.assertEqual([x["invoice_alias"] for x in prior[-3:]], ["INV-GAMMA-069", "INV-GAMMA-073A", "INV-GAMMA-073B"])
        self.assertEqual(prior[-2]["quantity_kg"], 7100)
        self.assertEqual(prior[-1]["quantity_kg"], 7898.7)

    def test_invoice_069_lc_terms_are_not_inferred(self):
        receipt = self.case["reconciliations"]["receipt_form"]
        self.assertEqual(receipt["status"], "DO_NOT_INFER_INVOICE_069_LC_NONCOMPLIANCE_WITHOUT_ITS_MT700")
        self.assertFalse(self.case["label"]["gold_label"])


if __name__ == "__main__":
    unittest.main()
