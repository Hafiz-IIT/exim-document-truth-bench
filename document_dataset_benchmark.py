from __future__ import annotations

import argparse
import json
import math
import re
import random
import statistics
import subprocess
from collections import Counter, deque
from pathlib import Path
from typing import Any

NORMALIZE_RE = re.compile(r"[^a-z0-9]+")


def normalize(text: str) -> str:
    if not isinstance(text, str):
        raise ValueError("text must be a string")
    return NORMALIZE_RE.sub("", text.lower())


def edit_distance(left: str, right: str) -> int:
    if len(left) < len(right):
        left, right = right, left
    previous = list(range(len(right) + 1))
    for i, a in enumerate(left, 1):
        current = [i]
        for j, b in enumerate(right, 1):
            current.append(min(current[-1] + 1, previous[j] + 1, previous[j - 1] + (a != b)))
        previous = current
    return previous[-1]


def levenshtein_tokens(reference: list[str], hypothesis: list[str]) -> int:
    previous = list(range(len(hypothesis) + 1))
    for i, a in enumerate(reference, 1):
        current = [i]
        for j, b in enumerate(hypothesis, 1):
            current.append(min(current[-1] + 1, previous[j] + 1, previous[j - 1] + (a != b)))
        previous = current
    return previous[-1]


def _validate_box(box: list[float], field: str) -> None:
    if not isinstance(box, list) or len(box) != 4:
        raise ValueError(f"{field} must contain four coordinates")
    if any(isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) for value in box):
        raise ValueError(f"{field} coordinates must be finite numbers")
    x1, y1, x2, y2 = box
    if x2 < x1 or y2 < y1:
        raise ValueError(f"{field} coordinates must be ordered as x1 <= x2 and y1 <= y2")


def box_iou(a: list[float], b: list[float]) -> float:
    _validate_box(a, "box a")
    _validate_box(b, "box b")
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    iw = max(0.0, min(ax2, bx2) - max(ax1, bx1))
    ih = max(0.0, min(ay2, by2) - max(ay1, by1))
    intersection = iw * ih
    area_a = max(0.0, ax2 - ax1) * max(0.0, ay2 - ay1)
    area_b = max(0.0, bx2 - bx1) * max(0.0, by2 - by1)
    union = area_a + area_b - intersection
    return intersection / union if union else 0.0


def load_funsd_document(annotation_path: Path) -> list[dict[str, Any]]:
    payload = json.loads(annotation_path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or not isinstance(payload.get("form"), list):
        raise ValueError(f"Invalid FUNSD annotation structure: {annotation_path}")
    words = []
    for entity_index, entity in enumerate(payload["form"]):
        if not isinstance(entity, dict) or not isinstance(entity.get("words", []), list):
            raise ValueError(f"Invalid entity/words structure at index {entity_index}: {annotation_path}")
        for word_index, word in enumerate(entity.get("words", [])):
            if not isinstance(word, dict):
                raise ValueError(f"Invalid word record at entity {entity_index}, word {word_index}")
            text = word.get("text")
            if not isinstance(text, str):
                raise ValueError(f"Word text must be a string at entity {entity_index}, word {word_index}")
            text = text.strip()
            if not text:
                continue
            raw_box = word.get("box")
            if not isinstance(raw_box, list) or len(raw_box) != 4:
                raise ValueError(f"Word box must contain four coordinates at entity {entity_index}, word {word_index}")
            box = []
            for coordinate in raw_box:
                if isinstance(coordinate, bool) or not isinstance(coordinate, (int, float)) or not math.isfinite(coordinate):
                    raise ValueError(f"Word box coordinates must be finite numbers at entity {entity_index}, word {word_index}")
                box.append(float(coordinate))
            _validate_box(box, f"FUNSD word box {entity_index}:{word_index}")
            words.append({"text": text, "box": box})
    return words

def ocr_image(image_path: Path, language: str = "eng") -> list[dict[str, Any]]:
    try:
        from PIL import Image
        import pytesseract
        from pytesseract import Output
    except ImportError as exc:
        raise RuntimeError("Install Pillow and pytesseract: pip install -r requirements-document-benchmark.txt") from exc
    data = pytesseract.image_to_data(Image.open(image_path).convert("RGB"), lang=language, output_type=Output.DICT)
    output = []
    for i, raw in enumerate(data["text"]):
        text = str(raw).strip()
        try:
            confidence = float(data["conf"][i])
        except (TypeError, ValueError):
            confidence = -1.0
        if not text or confidence < 0:
            continue
        x, y = int(data["left"][i]), int(data["top"][i])
        w, h = int(data["width"][i]), int(data["height"][i])
        output.append({"text": text, "box": [x, y, x + w, y + h], "confidence": confidence})
    return output


def _validate_word_records(records: list[dict[str, Any]], field: str) -> None:
    if not isinstance(records, list):
        raise ValueError(f"{field} must be a list of word records")
    for index, record in enumerate(records):
        if not isinstance(record, dict):
            raise ValueError(f"{field}[{index}] must be a mapping")
        if not isinstance(record.get("text"), str):
            raise ValueError(f"{field}[{index}].text must be a string")
        _validate_box(record.get("box"), f"{field}[{index}].box")


def _maximum_threshold_matches(
    candidates: list[tuple[float, int, int]], threshold: float
) -> int:
    """Maximum-cardinality exact-token matching over IoU-eligible edges.

    Unlike greedy highest-IoU matching, augmenting paths preserve the largest
    feasible number of one-to-one matches at the stated threshold. This is a
    recognition-and-localization metric, not text-agnostic detection mAP.
    """
    adjacency: dict[int, list[int]] = {}
    for iou, ri, pi in candidates:
        if iou >= threshold:
            adjacency.setdefault(ri, []).append(pi)

    ref_to_pred: dict[int, int] = {}
    pred_to_ref: dict[int, int] = {}
    for root in sorted(adjacency):
        if root in ref_to_pred:
            continue
        queue = deque([root])
        visited_refs = {root}
        parent_pred: dict[int, int] = {}
        free_pred = None

        while queue and free_pred is None:
            ri = queue.popleft()
            for pi in adjacency[ri]:
                if pi in parent_pred:
                    continue
                parent_pred[pi] = ri
                owner = pred_to_ref.get(pi)
                if owner is None:
                    free_pred = pi
                    break
                if owner not in visited_refs:
                    visited_refs.add(owner)
                    queue.append(owner)

        # Flip the alternating path from the free predicted word to the root.
        while free_pred is not None:
            ri = parent_pred[free_pred]
            previous_pred = ref_to_pred.get(ri)
            ref_to_pred[ri] = free_pred
            pred_to_ref[free_pred] = ri
            free_pred = previous_pred

    return len(ref_to_pred)


def score_document(reference: list[dict[str, Any]], predicted: list[dict[str, Any]]) -> dict[str, Any]:
    _validate_word_records(reference, "reference")
    _validate_word_records(predicted, "predicted")
    ref_tokens = [normalize(x["text"]) for x in reference if normalize(x["text"])]
    pred_tokens = [normalize(x["text"]) for x in predicted if normalize(x["text"])]
    ref_text = " ".join(ref_tokens)
    pred_text = " ".join(pred_tokens)
    cer_denominator = max(1, len(ref_text))
    wer_denominator = max(1, len(ref_tokens))
    exact = sum((Counter(ref_tokens) & Counter(pred_tokens)).values())

    # Match equal normalized tokens one-to-one, selecting the highest-IoU candidate.
    candidates = []
    for ri, ref in enumerate(reference):
        token = normalize(ref["text"])
        if not token:
            continue
        for pi, pred in enumerate(predicted):
            if token == normalize(pred["text"]):
                candidates.append((box_iou(ref["box"], pred["box"]), ri, pi))
    used_ref, used_pred, matched_ious = set(), set(), []
    for iou, ri, pi in sorted(candidates, reverse=True):
        if ri not in used_ref and pi not in used_pred:
            used_ref.add(ri)
            used_pred.add(pi)
            matched_ious.append(iou)

    # Preserve the historical conditional greedy metric; separately measure
    # maximum feasible text-and-box matches at IoU >= 0.5 over all words.
    spatial_matches = _maximum_threshold_matches(candidates, 0.5)

    return {
        "reference_words": len(ref_tokens),
        "predicted_words": len(pred_tokens),
        "exact_word_matches": exact,
        "word_precision": exact / max(1, len(pred_tokens)),
        "word_recall": exact / max(1, len(ref_tokens)),
        "character_error_rate": edit_distance(ref_text, pred_text) / cer_denominator,
        "word_error_rate": levenshtein_tokens(ref_tokens, pred_tokens) / wer_denominator,
        "exact_token_matched_box_count": len(matched_ious),
        "mean_iou_for_exact_token_matches": statistics.mean(matched_ious) if matched_ious else 0.0,
        "exact_token_box_iou_at_0_5": sum(x >= 0.5 for x in matched_ious) / max(1, len(matched_ious)),
        "word_box_matches_at_0_5": spatial_matches,
        "word_box_precision_at_0_5": spatial_matches / max(1, len(pred_tokens)),
        "word_box_recall_at_0_5": spatial_matches / max(1, len(ref_tokens)),
        "box_iou_threshold": 0.5,
    }


def find_funsd_split(root: Path, split: str) -> tuple[Path, Path]:
    if split not in {"train", "test"}:
        raise ValueError("split must be train or test")
    candidates = [
        (root / f"{split}_data" / "images", root / f"{split}_data" / "annotations"),
        (root / "dataset" / f"{split}_data" / "images", root / "dataset" / f"{split}_data" / "annotations"),
    ]
    for images, annotations in candidates:
        if images.is_dir() and annotations.is_dir():
            return images, annotations
    raise FileNotFoundError(
        f"FUNSD {split} split not found under {root}. Expected {split}_data/images and {split}_data/annotations."
    )



def bootstrap_mean_ci(
    values: list[float],
    *,
    samples: int = 2000,
    seed: int = 0,
    confidence: float = 0.95,
) -> list[float]:
    """Deterministic percentile-bootstrap CI over document-level metric values."""
    if not isinstance(values, list) or not values:
        raise ValueError("values must be a non-empty list")
    if any(isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) for value in values):
        raise ValueError("values must contain finite numbers")
    if isinstance(samples, bool) or not isinstance(samples, int) or samples < 100:
        raise ValueError("samples must be an integer of at least 100")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be an integer")
    if isinstance(confidence, bool) or not isinstance(confidence, (int, float)) or not math.isfinite(confidence) or not 0.0 < confidence < 1.0:
        raise ValueError("confidence must be between zero and one")
    rng = random.Random(seed)
    n = len(values)
    means = sorted(
        statistics.mean(rng.choices(values, k=n))
        for _ in range(samples)
    )
    alpha = 1.0 - float(confidence)
    lower = max(0, math.floor((alpha / 2.0) * samples))
    upper = min(samples - 1, math.ceil((1.0 - alpha / 2.0) * samples) - 1)
    return [float(means[lower]), float(means[upper])]


def run_funsd(root: Path, split: str, limit: int | None = None, language: str = "eng") -> dict[str, Any]:
    if limit is not None and (isinstance(limit, bool) or not isinstance(limit, int) or limit <= 0):
        raise ValueError("limit must be a positive integer or None")
    if not isinstance(language, str) or not language.strip():
        raise ValueError("language must be a non-empty Tesseract language code")
    images_dir, annotations_dir = find_funsd_split(root, split)
    annotations = sorted(annotations_dir.glob("*.json"))
    if limit is not None:
        annotations = annotations[:limit]
    if not annotations:
        raise FileNotFoundError(f"No FUNSD annotation JSON files found in {annotations_dir}")

    rows = []
    for annotation_path in annotations:
        image_path = images_dir / f"{annotation_path.stem}.png"
        if not image_path.exists():
            raise FileNotFoundError(f"Missing paired image: {image_path}")
        reference = load_funsd_document(annotation_path)
        predicted = ocr_image(image_path, language=language)
        rows.append({"document_id": annotation_path.stem, **score_document(reference, predicted)})

    metric_names = [
        "word_precision", "word_recall", "character_error_rate", "word_error_rate",
        "mean_iou_for_exact_token_matches", "exact_token_box_iou_at_0_5",
        "word_box_precision_at_0_5", "word_box_recall_at_0_5",
    ]
    return {
        "dataset": "FUNSD",
        "dataset_split": split,
        "documents_evaluated": len(rows),
        "ocr_engine": "Tesseract",
        "language": language,
        "aggregation": "macro-average across documents",
        "metrics": {name: statistics.mean(row[name] for row in rows) for name in metric_names},
        "confidence_intervals_95": {
            name: bootstrap_mean_ci([float(row[name]) for row in rows], samples=2000, seed=0)
            for name in metric_names
        },
        "uncertainty_method": "deterministic percentile bootstrap over documents (2000 resamples, seed 0); interpret cautiously for small benchmark samples",
        "documents": rows,
        "limitations": [
            "This evaluates Tesseract OCR against FUNSD word annotations; it is not a learned KIE model.",
            "Text normalization removes punctuation and case; report this when comparing results.",
            "The historical exact-token box metric is conditional on greedy exact-token matches.",
            "Word-box precision and recall use maximum-cardinality one-to-one matches requiring exact nonempty normalized text and IoU >= 0.5, penalizing missed and extra normalized words. They are not text-agnostic detection mAP.",
            "FUNSD is a small English noisy-form benchmark and does not establish general business-document or EXIM performance.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Reproducible OCR baseline on the official FUNSD dataset.")
    parser.add_argument("--dataset-root", type=Path, required=True)
    parser.add_argument("--split", choices=("train", "test"), default="test")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--language", default="eng")
    parser.add_argument("--output", type=Path, default=Path("artifacts/funsd_tesseract.json"))
    args = parser.parse_args()
    result = run_funsd(args.dataset_root, args.split, args.limit, args.language)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"dataset": result["dataset"], "split": result["dataset_split"], "documents": result["documents_evaluated"], "metrics": result["metrics"], "output": str(args.output)}, indent=2))


if __name__ == "__main__":
    main()
