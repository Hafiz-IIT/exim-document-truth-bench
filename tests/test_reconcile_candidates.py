import unittest

from reconcile_candidates import reconcile_candidates


def row(value, doc="invoice", field="invoice_number", page=1, evidence_id=None):
    return {
        "field_name": field,
        "value": value,
        "document_id": doc,
        "document_type": "commercial_invoice" if doc == "invoice" else "packing_list",
        "evidence_id": evidence_id or f"{doc}-{field}-{value}",
        "source_sha256": "a" * 64 if doc == "invoice" else "b" * 64,
        "page": page,
        "evidence_span": f"{field}: {value}",
        "grounding_status": "DERIVED_VERBATIM_LINE_MATCH",
    }


class ReconciliationTests(unittest.TestCase):
    def test_same_identifier_across_documents_agrees(self):
        result = reconcile_candidates([row("INV-001"), row("INV-001", "packing")])[0]
        self.assertEqual(result["status"], "AGREEMENT")
        self.assertEqual(result["document_count"], 2)
        self.assertFalse(result["adjudication_required"])

    def test_identifier_conflict_is_never_silently_resolved(self):
        result = reconcile_candidates([row("INV-001"), row("INV-002", "packing")])[0]
        self.assertEqual(result["status"], "CONFLICT")
        self.assertTrue(result["adjudication_required"])
        self.assertEqual(set(result["values"]), {"INV-001", "INV-002"})
        self.assertEqual(len(result["evidence"]), 2)

    def test_numeric_equivalence_does_not_create_false_conflict(self):
        result = reconcile_candidates([
            row("60,000.00", field="net_weight_kg"),
            row("60000", "packing", field="net_weight_kg"),
        ])[0]
        self.assertEqual(result["status"], "AGREEMENT")
        self.assertEqual(set(result["values"]), {"60,000.00", "60000"})

    def test_same_document_duplicate_disagreement_is_conflict(self):
        result = reconcile_candidates([
            row("INV-001"), row("INV-002", page=2),
        ])[0]
        self.assertEqual(result["status"], "CONFLICT")
        self.assertEqual(result["document_count"], 1)

    def test_one_document_is_single_source_not_verified(self):
        result = reconcile_candidates([row("INV-001")])[0]
        self.assertEqual(result["status"], "SINGLE_SOURCE")

    def test_missing_expected_field_is_explicit(self):
        result = reconcile_candidates([], expected_fields=("invoice_number",))[0]
        self.assertEqual(result["status"], "MISSING")

    def test_rejects_candidate_without_provenance(self):
        with self.assertRaisesRegex(ValueError, "provenance"):
            reconcile_candidates([{"field_name": "invoice_number", "value": "INV-1"}])

    def test_rejects_invalid_page(self):
        candidate = row("INV-001")
        candidate["page"] = 0
        with self.assertRaisesRegex(ValueError, "page"):
            reconcile_candidates([candidate])

    def test_rejects_invalid_source_digest(self):
        candidate = row("INV-001")
        candidate["source_sha256"] = "not-a-digest"
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            reconcile_candidates([candidate])


if __name__ == "__main__":
    unittest.main()
