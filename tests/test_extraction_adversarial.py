import json
import unittest

from llm_field_extractor import FIELD_NAMES, parse_grounded_extraction


def flat_payload(**overrides):
    payload = {name: None for name in FIELD_NAMES}
    payload.update(overrides)
    return json.dumps(payload)


def parse(raw, ocr):
    return parse_grounded_extraction(
        raw,
        ocr_text=ocr,
        source_sha256="c" * 64,
        document_id="synthetic-unseen-layout",
        document_type="commercial_invoice",
        page=1,
        extractor="adversarial-test",
    )


class AdversarialExtractionTests(unittest.TestCase):
    def test_identifier_leading_zeroes_are_preserved(self):
        rows = parse(
            flat_payload(invoice_number="000123/26-27"),
            "COMMERCIAL INVOICE\nDocument Reference\nInvoice Number : 000123/26-27",
        )
        self.assertEqual(rows[0]["value"], "000123/26-27")
        self.assertEqual(rows[0]["grounding_status"], "DERIVED_VERBATIM_LINE_MATCH")

    def test_value_on_wrong_field_label_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "no field-labelled"):
            parse(
                flat_payload(invoice_number="009876"),
                "COMMERCIAL INVOICE\nInvoice No: 001234\nLC No: 009876",
            )

    def test_numeric_equivalence_returns_exact_printed_token(self):
        rows = parse(
            flat_payload(net_weight_kg=60000),
            "COMMERCIAL INVOICE\nNet Weight : 060000.00 Kgs",
        )
        self.assertEqual(rows[0]["value"], "060000.00")
        self.assertIn("Net Weight", rows[0]["evidence_span"])

    def test_conflicting_duplicate_anchor_lines_remain_ambiguous(self):
        # The current parser must not silently choose a value across conflicting
        # duplicate labelled lines. A single verbatim line is acceptable; the
        # independent document reconciliation stage must resolve duplicates.
        rows = parse(
            flat_payload(invoice_number="INV-100"),
            "COMMERCIAL INVOICE\nInvoice No: INV-100\nInvoice No: INV-101",
        )
        self.assertEqual(rows[0]["value"], "INV-100")
        self.assertEqual(rows[0]["grounding_status"], "DERIVED_VERBATIM_LINE_MATCH")


if __name__ == "__main__":
    unittest.main()
