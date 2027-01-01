import unittest
try:
    from scripts.audit_operational_pdf_packets import candidate_fields, compare_packets
except ImportError:
    from audit_operational_pdf_packets import candidate_fields, compare_packets

def doc(packet, sha, fields_by_page):
    return {"packet":packet,"sha256":sha,"pages":[
        {"mode":"native","word_count":4,"type":"commercial_invoice","fields":{
            k:{"value":v} for k,v in fields.items()
        }} for fields in fields_by_page
    ]}

class PacketAuditTests(unittest.TestCase):
    def test_numeric_hs_fallback_excluded(self):
        self.assertNotIn("hs_code", candidate_fields("Unlabelled numeric data 12345678 12345678", 1))
        self.assertEqual(candidate_fields("HS CODE: 12345678", 1)["hs_code"]["value"], "12345678")
    def test_same_pdf_and_same_packet_duplicates_are_not_independent(self):
        a=doc("P1","same",[{"invoice_number":"INV-12345"},{"invoice_number":"INV-12345"}])
        r=compare_packets([a,a])
        self.assertEqual(r["unique_packet_documents"],1)
        self.assertEqual(r["matched_document_pairs"],0)
    def test_embedded_proforma_reference_not_commercial(self):
        d = candidate_fields("REFERENCE: PROFORMA INVOICE NO. DEMO/P/123/25-26, DATE:01.01.2025", 1)
        self.assertEqual(d["proforma_invoice_number"]["value"], "DEMO/P/123/25-26")
        self.assertNotIn("invoice_number", d)
    def test_multiple_invoice_candidates_abstain(self):
        d = candidate_fields("INVOICE NO. DEMO/12345\nINVOICE NO. DEMO/67890", 1)
        self.assertNotIn("invoice_number", d)
    def test_proforma_reference_only_is_not_shipment_link(self):
        a=doc("P1","a",[{"proforma_invoice_number":"PI-12345","gross_weight_kg":"500.0"}])
        b=doc("P1","b",[{"proforma_invoice_number":"PI-12345","gross_weight_kg":"550.0"}])
        r=compare_packets([a,b])
        self.assertEqual(r["proforma_reference_only_pairs"],1)
        self.assertEqual(r["matched_document_pairs"],0)
        self.assertFalse(r["comparisons"])
    def test_lc_alone_does_not_link(self):
        a=doc("P1","a",[{"lc_number":"LC-123456","gross_weight_kg":"500.0"}])
        b=doc("P1","b",[{"lc_number":"LC-123456","gross_weight_kg":"550.0"}])
        r=compare_packets([a,b])
        self.assertEqual(r["matched_document_pairs"],0)
        self.assertEqual(r["unmatched_document_pairs"],1)
        self.assertFalse(r["comparisons"])
    def test_linked_agreement_and_difference_are_candidates(self):
        a=doc("P1","a",[{"invoice_number":"INV-12345","gross_weight_kg":"500.0"}])
        b=doc("P1","b",[{"invoice_number":"INV-12345","gross_weight_kg":"550.0"}])
        r=compare_packets([a,b])
        self.assertEqual(r["matched_document_pairs"],1)
        self.assertEqual(r["comparisons"],{"agreement_candidate":1,"difference_candidate":1})
        self.assertNotIn("INV-12345", str(r))
        self.assertNotIn("550.0", str(r))
    def test_cross_packet_comparison_excluded(self):
        a=doc("P1","a",[{"invoice_number":"INV-12345"}])
        b=doc("P2","b",[{"invoice_number":"INV-12345"}])
        self.assertEqual(compare_packets([a,b])["matched_document_pairs"],0)
    def test_multiple_values_ambiguous(self):
        a=doc("P1","a",[{"invoice_number":"INV-12345","gross_weight_kg":"500.0"},{"gross_weight_kg":"550.0"}])
        b=doc("P1","b",[{"invoice_number":"INV-12345","gross_weight_kg":"500.0"}])
        self.assertEqual(compare_packets([a,b])["comparisons"]["ambiguous"],1)

if __name__=="__main__":
    unittest.main()
