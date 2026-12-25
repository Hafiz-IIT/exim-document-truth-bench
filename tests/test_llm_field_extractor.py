import json
import unittest

from llm_field_extractor import FIELD_NAMES, parse_grounded_extraction


def payload_for(value, span, confidence=0.9):
    return {
        name: (
            ({"value": value, "evidence_span": span, "confidence": confidence}
             if value is not None else {"value": None, "evidence_span": None, "confidence": None})
            if name == "invoice_number"
            else {"value": None, "evidence_span": None, "confidence": None}
        )
        for name in FIELD_NAMES
    }


class GroundedLLMExtractionTests(unittest.TestCase):
    def test_accepts_field_with_verbatim_ocr_span(self):
        text = "COMMERCIAL INVOICE\nInvoice No: ABC/123/2026-27\nNet Weight: 60000.00 Kgs"
        result = parse_grounded_extraction(
            json.dumps(payload_for("ABC/123/2026-27", "Invoice No: ABC/123/2026-27")),
            ocr_text=text, source_sha256="a" * 64, document_id="doc-1",
            document_type="commercial_invoice", page=1, extractor="test-model",
        )
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["grounding_status"], "VERBATIM_SPAN_MATCH")
        self.assertEqual(result[0]["value"], "ABC/123/2026-27")

    def test_rejects_hallucinated_span_and_value(self):
        text = "COMMERCIAL INVOICE\nInvoice No: ABC/123"
        with self.assertRaisesRegex(ValueError, "not grounded"):
            parse_grounded_extraction(
                json.dumps(payload_for("XYZ/999", "Invoice No: XYZ/999")),
                ocr_text=text, source_sha256="a" * 64, document_id="doc-1",
                document_type="invoice", page=1, extractor="test-model",
            )
        with self.assertRaisesRegex(ValueError, "not present"):
            parse_grounded_extraction(
                json.dumps(payload_for("XYZ/999", "Invoice No: ABC/123")),
                ocr_text=text, source_sha256="a" * 64, document_id="doc-1",
                document_type="invoice", page=1, extractor="test-model",
            )

    def test_rejects_malformed_schema_and_confidence(self):
        payload = payload_for("ABC", "Invoice No: ABC", confidence=1.5)
        with self.assertRaisesRegex(ValueError, "confidence"):
            parse_grounded_extraction(
                json.dumps(payload), ocr_text="Invoice No: ABC", source_sha256="a" * 64,
                document_id="doc-1", document_type="invoice", page=1, extractor="test",
            )
        with self.assertRaisesRegex(ValueError, "exactly"):
            parse_grounded_extraction(
                "{}", ocr_text="Invoice No: ABC", source_sha256="a" * 64,
                document_id="doc-1", document_type="invoice", page=1, extractor="test",
            )

    def test_rejects_invalid_source_hash_and_page(self):
        payload = json.dumps(payload_for(None, None))
        for kwargs in ({"source_sha256": "not-a-hash", "page": 1},
                       {"source_sha256": "a" * 64, "page": 0}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                parse_grounded_extraction(
                    payload, ocr_text="text", document_id="doc-1",
                    document_type="invoice", extractor="test", **kwargs,
                )


if __name__ == "__main__":
    unittest.main()
