import unittest

from document_dataset_benchmark import box_iou, edit_distance, levenshtein_tokens, normalize, score_document


class DocumentBenchmarkMetricTests(unittest.TestCase):
    def test_normalization(self):
        self.assertEqual(normalize("Invoice #A-12"), "invoicea12")

    def test_edit_distance(self):
        self.assertEqual(edit_distance("kitten", "sitting"), 3)
        self.assertEqual(levenshtein_tokens(["a", "b"], ["a", "c"]), 1)

    def test_box_iou(self):
        self.assertAlmostEqual(box_iou([0, 0, 10, 10], [5, 5, 15, 15]), 25 / 175)
        self.assertEqual(box_iou([0, 0, 10, 10], [20, 20, 30, 30]), 0.0)

    def test_exact_token_spatial_metrics(self):
        reference = [{"text": "Invoice", "box": [0, 0, 10, 10]}, {"text": "Total", "box": [20, 0, 30, 10]}]
        predicted = [{"text": "invoice", "box": [0, 0, 10, 10]}, {"text": "totai", "box": [20, 0, 30, 10]}]
        result = score_document(reference, predicted)
        self.assertEqual(result["exact_word_matches"], 1)
        self.assertEqual(result["word_recall"], 0.5)
        self.assertEqual(result["mean_iou_for_exact_token_matches"], 1.0)
        self.assertEqual(result["exact_token_box_iou_at_0_5"], 1.0)


if __name__ == "__main__":
    unittest.main()
