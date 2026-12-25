import unittest

from scripts.operational_pdf_probe import classify_document, extract_fields, reconcile


class OperationalPDFProbeTests(unittest.TestCase):
    def test_invoice_fields_retain_evidence_spans(self):
        text = """COMMERCIAL INVOICE
Invoice No. TOGE/003/2026-27
DOCUMENTARY CREDIT NO. 093126010527
H.S. CODE NO. 2302.50.00
Total Net Weight : 60000.00 Kgs.
CHICK PEA BRAN"""
        fields = extract_fields(text)
        self.assertEqual(fields["invoice_number"]["value"], "TOGE/003/2026-27")
        self.assertEqual(fields["lc_number"]["value"], "093126010527")
        self.assertEqual(fields["hs_code"]["value"], "2302.50.00")
        self.assertEqual(fields["net_weight_kg"]["value"], "60000.0")
        self.assertIn("evidence", fields["net_weight_kg"])

    def test_total_net_weight_handles_ocr_spacing_loss(self):
        fields = extract_fields(
            "PACKING LIST\nTotalNet Weight : 60000.00 Kgs.\nTotal Gross Weight : 60240.00 Kgs."
        )
        self.assertEqual(fields["net_weight_kg"]["value"], "60000.0")
        self.assertEqual(fields["gross_weight_kg"]["value"], "60240.0")

    def test_explicit_heading_wins_over_cross_reference_mentions(self):
        self.assertEqual(classify_document("PACKING LIST\nProforma Invoice No. XYZ"), "packing_list")
        self.assertEqual(classify_document("COMMERCIAL INVOICE\nAMOUNT CHARGEABLE"), "commercial_invoice")

    def test_jute_packing_list_ocr_variants_extract_weights_and_compact_hs(self):
        text = """PACKING LIST
        HS CODE: 63051000
        NETTWT_ : 26040.00 KGS
        GROSS WT: 26623.00 KGS"""
        fields = extract_fields(text)
        self.assertEqual(fields["hs_code"]["value"], "63051000")
        self.assertEqual(fields["net_weight_kg"]["value"], "26040.0")
        self.assertEqual(fields["gross_weight_kg"]["value"], "26623.0")

    def test_origin_certificate_and_bill_of_lading_document_types(self):
        self.assertEqual(classify_document("CERTIFICATE OF ORIGIN\nExporter: Example"), "certificate_of_origin")
        self.assertEqual(classify_document("BILL OF LADING\nShipped on board"), "bill_of_lading")

    def test_reconciliation_detects_conflicts(self):
        docs = [
            {"document_type": "commercial_invoice", "fields": {"net_weight_kg": {"value": "60000.0"}}},
            {"document_type": "packing_list", "fields": {"net_weight_kg": {"value": "61000.0"}}},
        ]
        result = reconcile(docs)
        self.assertEqual(result["field_comparisons"]["net_weight_kg"]["status"], "CONFLICT")
        self.assertEqual(result["overall_status"], "CONFLICT")

    def test_single_source_is_not_misreported_as_agreement(self):
        result = reconcile([
            {"document_type": "commercial_invoice", "fields": {"hs_code": {"value": "2302.50.00"}}}
        ])
        self.assertEqual(result["field_comparisons"]["hs_code"]["status"], "INSUFFICIENT_COVERAGE")
        self.assertEqual(result["overall_status"], "REVIEW_REQUIRED")

    def test_malformed_field_records_fail_closed(self):
        with self.assertRaises(ValueError):
            reconcile([{"fields": {"net_weight_kg": "60000"}}])


if __name__ == "__main__":
    unittest.main()
