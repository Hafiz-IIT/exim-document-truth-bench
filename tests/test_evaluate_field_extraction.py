import unittest

from evaluate_field_extraction import evaluate


def pred(doc, field, value, grounded=True):
    row = {"document_id": doc, "field_name": field, "value": value}
    if grounded:
        row.update({"evidence_span": f"{field}: {value}", "grounding_status": "DERIVED_VERBATIM_LINE_MATCH"})
    return row


class FieldExtractionEvaluationTests(unittest.TestCase):
    def test_exact_and_numeric_normalized_metrics_are_distinct(self):
        gold = [
            {"document_id": "d1", "field_name": "invoice_number", "value": "INV/001"},
            {"document_id": "d1", "field_name": "net_weight_kg", "value": "60,000.00"},
        ]
        predictions = [
            pred("d1", "invoice_number", "INV/001"),
            pred("d1", "net_weight_kg", "60000"),
        ]
        result = evaluate(gold, predictions)
        self.assertEqual(result["micro"]["exact"]["recall"], 0.5)
        self.assertEqual(result["micro"]["normalized"]["recall"], 1.0)

    def test_identifier_casefolding_is_normalized_but_exact_metric_is_strict(self):
        result = evaluate(
            [{"document_id": "d1", "field_name": "invoice_number", "value": "INV/001"}],
            [pred("d1", "invoice_number", "inv/001")],
        )
        self.assertEqual(result["micro"]["exact"]["recall"], 0.0)
        self.assertEqual(result["micro"]["normalized"]["recall"], 1.0)

    def test_leading_zero_identifier_is_not_numeric_normalized(self):
        result = evaluate(
            [{"document_id": "d1", "field_name": "invoice_number", "value": "00123"}],
            [pred("d1", "invoice_number", "123")],
        )
        self.assertEqual(result["micro"]["normalized"]["recall"], 0.0)

    def test_missing_and_spurious_predictions_are_counted(self):
        result = evaluate(
            [
                {"document_id": "d1", "field_name": "invoice_number", "value": "INV-1"},
                {"document_id": "d1", "field_name": "lc_number", "value": None},
            ],
            [pred("d1", "invoice_number", None), pred("d1", "lc_number", "LC-EXTRA")],
        )
        self.assertEqual(result["counts"]["gold_present"], 1)
        self.assertEqual(result["counts"]["predicted_present"], 1)
        self.assertEqual(result["micro"]["normalized"]["precision"], 0.0)
        self.assertEqual(result["micro"]["normalized"]["recall"], 0.0)

    def test_grounding_coverage_is_separate_from_correctness(self):
        result = evaluate(
            [{"document_id": "d1", "field_name": "invoice_number", "value": "INV-1"}],
            [pred("d1", "invoice_number", "INV-2", grounded=False)],
        )
        self.assertEqual(result["micro"]["normalized"]["recall"], 0.0)
        self.assertEqual(result["counts"]["ungrounded_predictions"], 1)

    def test_rejects_boolean_and_nonfinite_values(self):
        with self.assertRaisesRegex(ValueError, "invalid scalar"):
            evaluate(
                [{"document_id": "d1", "field_name": "invoice_number", "value": True}],
                [],
            )
        with self.assertRaisesRegex(ValueError, "invalid scalar"):
            evaluate(
                [{"document_id": "d1", "field_name": "invoice_number", "value": float("nan")}],
                [],
            )

    def test_rejects_duplicate_or_out_of_scope_keys(self):
        gold = [{"document_id": "d1", "field_name": "invoice_number", "value": "INV-1"}]
        with self.assertRaisesRegex(ValueError, "duplicate"):
            evaluate(gold + gold, [])
        with self.assertRaisesRegex(ValueError, "absent from gold scope"):
            evaluate(gold, [pred("d2", "invoice_number", "INV-2")])


if __name__ == "__main__":
    unittest.main()
