import unittest
import json
import tempfile
from pathlib import Path

from document_dataset_benchmark import bootstrap_mean_ci, load_funsd_document, box_iou, edit_distance, find_funsd_split, levenshtein_tokens, normalize, run_funsd, score_document


class DocumentBenchmarkMetricTests(unittest.TestCase):
    def test_normalization(self):
        self.assertEqual(normalize("Invoice #A-12"), "invoicea12")

    def test_edit_distance(self):
        self.assertEqual(edit_distance("kitten", "sitting"), 3)
        self.assertEqual(levenshtein_tokens(["a", "b"], ["a", "c"]), 1)

    def test_box_iou(self):
        self.assertAlmostEqual(box_iou([0, 0, 10, 10], [5, 5, 15, 15]), 25 / 175)
        self.assertEqual(box_iou([0, 0, 10, 10], [20, 20, 30, 30]), 0.0)

    def test_score_document_rejects_malformed_word_records(self):
        invalid_pairs = (
            (None, []),
            ([{"text": 123, "box": [0, 0, 1, 1]}], []),
            ([{"text": "invoice"}], []),
            ([], [{"text": "invoice", "box": [0, 0, float("nan"), 1]}]),
        )
        for reference, predicted in invalid_pairs:
            with self.subTest(reference=reference, predicted=predicted), self.assertRaises(ValueError):
                score_document(reference, predicted)

    def test_normalize_rejects_non_string_input(self):
        with self.assertRaises(ValueError):
            normalize(123)

    def test_exact_token_spatial_metrics(self):
        reference = [{"text": "Invoice", "box": [0, 0, 10, 10]}, {"text": "Total", "box": [20, 0, 30, 10]}]
        predicted = [{"text": "invoice", "box": [0, 0, 10, 10]}, {"text": "totai", "box": [20, 0, 30, 10]}]
        result = score_document(reference, predicted)
        self.assertEqual(result["exact_word_matches"], 1)
        self.assertEqual(result["word_recall"], 0.5)
        self.assertEqual(result["mean_iou_for_exact_token_matches"], 1.0)
        self.assertEqual(result["exact_token_box_iou_at_0_5"], 1.0)



    def test_spatial_precision_and_recall_penalize_unmatched_boxes(self):
        reference = [
            {"text": "Invoice", "box": [0, 0, 10, 10]},
            {"text": "Total", "box": [20, 0, 30, 10]},
        ]
        predicted = [
            {"text": "Invoice", "box": [0, 0, 10, 10]},
            {"text": "Total", "box": [200, 200, 210, 210]},
            {"text": "EXTRA", "box": [40, 0, 50, 10]},
        ]
        result = score_document(reference, predicted)
        self.assertEqual(result["exact_token_box_iou_at_0_5"], 0.5)
        self.assertAlmostEqual(result["word_box_precision_at_0_5"], 1 / 3)
        self.assertEqual(result["word_box_recall_at_0_5"], 0.5)
        self.assertEqual(result["box_iou_threshold"], 0.5)

    def test_spatial_metrics_handle_empty_predictions(self):
        reference = [{"text": "Invoice", "box": [0, 0, 10, 10]}]
        result = score_document(reference, [])
        self.assertEqual(result["word_box_precision_at_0_5"], 0.0)
        self.assertEqual(result["word_box_recall_at_0_5"], 0.0)


    def test_spatial_precision_and_recall_penalize_mislocalized_and_spurious_words(self):
        reference = [
            {"text": "Invoice", "box": [0, 0, 10, 10]},
            {"text": "Total", "box": [20, 0, 30, 10]},
        ]
        predicted = [
            {"text": "Invoice", "box": [0, 0, 10, 10]},
            {"text": "Total", "box": [200, 200, 210, 210]},
            {"text": "EXTRA", "box": [40, 0, 50, 10]},
        ]
        result = score_document(reference, predicted)
        self.assertEqual(result["exact_token_box_iou_at_0_5"], 0.5)
        self.assertAlmostEqual(result["word_box_precision_at_0_5"], 1 / 3)
        self.assertEqual(result["word_box_recall_at_0_5"], 0.5)
        self.assertEqual(result["box_iou_threshold"], 0.5)

    def test_spatial_metrics_are_included_in_macro_averages(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            images = root / "test_data" / "images"
            annotations = root / "test_data" / "annotations"
            images.mkdir(parents=True)
            annotations.mkdir(parents=True)
            (annotations / "doc-1.json").write_text(
                json.dumps({"form": [{"words": [{"text": "Invoice", "box": [0, 0, 10, 10]}]}]}),
                encoding="utf-8",
            )
            # Patch OCR at the module boundary to keep this a deterministic metric test.
            from unittest.mock import patch
            with patch("document_dataset_benchmark.ocr_image", return_value=[
                {"text": "Invoice", "box": [0, 0, 10, 10]},
                {"text": "EXTRA", "box": [20, 0, 30, 10]},
            ]):
                (images / "doc-1.png").write_bytes(b"fixture")
                result = run_funsd(root, "test")
            self.assertEqual(result["metrics"]["word_box_precision_at_0_5"], 0.5)
            self.assertEqual(result["metrics"]["word_box_recall_at_0_5"], 1.0)
            self.assertIn("word_box_precision_at_0_5", result["confidence_intervals_95"])

    def test_invalid_geometry_is_rejected(self):
        invalid_boxes = (
            [0, 0, float("nan"), 10],
            [0, 0, float("inf"), 10],
            [0, 0, -1, 10],
            [0, 0, 10],
            [False, 0, 10, 10],
        )
        for box in invalid_boxes:
            with self.subTest(box=box):
                with self.assertRaises(ValueError):
                    box_iou(box, [0, 0, 10, 10])

    def test_funsd_runner_rejects_invalid_split_and_limit_before_io(self):
        with self.assertRaisesRegex(ValueError, "split"):
            find_funsd_split(__import__("pathlib").Path("."), "validation")
        for limit in (0, -1, True, 1.5):
            with self.subTest(limit=limit):
                with self.assertRaisesRegex(ValueError, "limit"):
                    run_funsd(__import__("pathlib").Path("."), "test", limit=limit)

    def test_funsd_loader_rejects_malformed_annotation_schema(self):
        invalid_payloads = (
            {"form": {}},
            {"form": [{"words": "not-a-list"}]},
            {"form": [{"words": [{"text": 123, "box": [0, 0, 1, 1]}]}]},
            {"form": [{"words": [{"text": "invoice", "box": [0, 0, float("nan"), 1]}]}]},
            {"form": [{"words": [{"text": "invoice", "box": [0, 0, -1, 1]}]}]},
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "annotation.json"
            for payload in invalid_payloads:
                with self.subTest(payload=payload):
                    path.write_text(json.dumps(payload), encoding="utf-8")
                    with self.assertRaises(ValueError):
                        load_funsd_document(path)

    def test_funsd_loader_preserves_valid_word_annotations(self):
        payload = {"form": [{"words": [{"text": " Invoice ", "box": [0, 0, 10, 10]}]}]}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "annotation.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            self.assertEqual(load_funsd_document(path), [{"text": "Invoice", "box": [0.0, 0.0, 10.0, 10.0]}])


    def test_bootstrap_interval_is_deterministic_and_contains_mean(self):
        values = [0.1, 0.2, 0.3, 0.4, 0.5]
        first = bootstrap_mean_ci(values, samples=500, seed=42)
        second = bootstrap_mean_ci(values, samples=500, seed=42)
        self.assertEqual(first, second)
        mean = sum(values) / len(values)
        self.assertLessEqual(first[0], mean)
        self.assertGreaterEqual(first[1], mean)

    def test_bootstrap_interval_rejects_invalid_inputs(self):
        invalid_values = ([], [0.1, float("nan")], [True, 0.5])
        for values in invalid_values:
            with self.subTest(values=values), self.assertRaises(ValueError):
                bootstrap_mean_ci(values)
        with self.assertRaisesRegex(ValueError, "samples"):
            bootstrap_mean_ci([0.1], samples=10)
        with self.assertRaisesRegex(ValueError, "confidence"):
            bootstrap_mean_ci([0.1], confidence=1.0)


if __name__ == "__main__":
    unittest.main()
