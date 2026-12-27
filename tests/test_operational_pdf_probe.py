import unittest

from scripts.operational_pdf_probe import classify_document, extract_fields, reconcile, rotation_from_osd


class OperationalPDFProbeTests(unittest.TestCase):
    def test_tesseract_orientation_output_is_parsed_as_clockwise_correction(self):
        self.assertEqual(rotation_from_osd("Orientation in degrees: 270\nRotate: 90\nScript: Latin"), 90)
        self.assertEqual(rotation_from_osd("Orientation in degrees: 0\nRotate: 0\nScript: Latin"), 0)
        self.assertEqual(rotation_from_osd("no orientation data"), 0)

    def test_customs_form_field_number_is_not_package_count(self):
        fields = extract_fields(
            "31 Packages | Marks and numbers\nNberofPkgs 84.00\n"
            "Description of goods: sacks and bags"
        )
        self.assertEqual(fields["package_count"]["value"], "84")

    def test_export_reference_serial_matches_distinct_document_formats(self):
        bl = extract_fields("EXPORT REFERENCES NO.\nEXP NO: 2661/008897/23")
        safta = extract_fields("EXP NO. 02661/008897/2023")
        customs = extract_fields("CRF/EXP No 008897")
        self.assertEqual(bl["export_reference_serial"]["value"], "008897")
        self.assertEqual(safta["export_reference_serial"]["value"], "008897")
        self.assertEqual(customs["export_reference_serial"]["value"], "008897")

    def test_lc_station_label_is_not_misread_as_lc_number(self):
        fields = extract_fields("Bhomra LC Station\nBank Branch 00002661")
        self.assertNotIn("lc_number", fields)

    def test_total_pieces_excludes_per_bale_count(self):
        fields = extract_fields(
            "84 BALES=33,600 PCS\n400 PCS PER BALE"
        )
        self.assertEqual(fields["quantity_pcs"]["value"], "33600")

    def test_split_line_weight_tolerance_clause_is_preserved(self):
        fields = extract_fields(
            "WEIGHT OF GOODS MAY VERY +10%\n-7.5% AS PER MOISTURE CONTENT"
        )
        self.assertIn("+10%", fields["weight_tolerance_note"]["value"])
        self.assertIn("-7.5%", fields["weight_tolerance_note"]["value"])

    def test_grouped_invoice_ids_export_refs_and_tolerance_clauses(self):
        text = """TRUCK CHALLAN
Invoice No: 111 222 333 23 DT: 01.02.2023
Export Ref: 1234/005678/23
L/C No: EXP/XY/0179/23
HS CODE: 63051000
Truck Challan No: ABC/DEF/123/23
84 BALES
Net Weight: 12000.00 Kgs
Gross Weight: 12200.00 Kgs
10,000 PCS
Weight of goods may vary +/-10% due to moisture"""
        fields = extract_fields(text, page_number=2)
        self.assertEqual(fields["invoice_number"]["value"], "111 222 333 23")
        self.assertEqual(fields["export_reference"]["value"], "1234/005678/23")
        self.assertEqual(fields["lc_number"]["value"], "EXP/XY/0179/23")
        self.assertEqual(fields["truck_receipt_number"]["value"], "ABC/DEF/123/23")
        self.assertEqual(fields["package_count"]["value"], "84")
        self.assertEqual(fields["quantity_pcs"]["value"], "10000")
        self.assertIn("+/-10%", fields["weight_tolerance_note"]["value"])
        self.assertEqual(fields["invoice_number"]["page"], 2)

    def test_additional_document_types_are_classified(self):
        self.assertEqual(classify_document("TRUCK CHALLAN\nTruck Challan No. ABC/123"), "truck_receipt")
        self.assertEqual(classify_document("BILL OF EXPORT\nExport Ref 123/456"), "export_declaration")
        self.assertEqual(classify_document("SAFTA CERTIFICATE OF ORIGIN\nExporter"), "safta_certificate")

    def test_multi_page_reconciliation_keeps_page_and_source_provenance(self):
        result = reconcile([{
            "source_sha256": "a" * 64,
            "document_type": "mixed_document_pdf",
            "page_fields": [
                {"page": 1, "document_type": "commercial_invoice",
                 "fields": {"hs_code": {"value": "63051000", "page": 1, "evidence": "HS CODE 63051000"}}},
                {"page": 2, "document_type": "packing_list",
                 "fields": {"hs_code": {"value": "63051000", "page": 2, "evidence": "HS CODE 63051000"}}},
            ],
        }])
        comparison = result["field_comparisons"]["hs_code"]
        self.assertEqual(comparison["status"], "AGREES")
        self.assertEqual([item["page"] for item in comparison["observations"]], [1, 2])
        self.assertTrue(all(item["source_sha256"] == "a" * 64 for item in comparison["observations"]))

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

    def test_invoice_and_transport_receipt_operational_fields(self):
        invoice = """COMMERCIAL INVOICE
Invoice No. & Date : ABCD/003/2026-27 DATED 26.11.2026
IE Code No. 0213012901
2400 Bags
Truck Receipt No. : 123456 DATED 26.11.2026
Import Permit No. 2026-27-11098425 DATED 22.11.2026"""
        fields = extract_fields(invoice)
        self.assertEqual(fields["invoice_number"]["value"], "ABCD/003/2026-27")
        self.assertEqual(fields["invoice_date"]["value"], "26.11.2026")
        self.assertEqual(fields["iec_code"]["value"], "0213012901")
        self.assertEqual(fields["package_count"]["value"], "2400")
        self.assertEqual(fields["truck_receipt_number"]["value"], "123456")
        self.assertEqual(fields["import_permit_number"]["value"], "2026-27-11098425")

    def test_consignment_note_is_classified_as_truck_receipt(self):
        self.assertEqual(classify_document("CONSIGNMENT NOTE\nTruck Receipt No. 123456"), "truck_receipt")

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
