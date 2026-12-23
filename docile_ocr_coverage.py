from __future__ import annotations

import argparse
import json
import re
import statistics
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


def normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", text.casefold())


def run_docile_ocr_coverage(dataset_root: Path, split: str = "val", limit: int | None = None) -> dict[str, Any]:
    try:
        from docile.dataset import Dataset
    except ImportError as exc:
        raise RuntimeError("Install the official adapter: pip install -r requirements-docile.txt") from exc

    dataset = Dataset(split, dataset_root, load_annotations=False, load_ocr=False)
    documents = dataset.documents if limit is None else dataset.documents[:limit]
    per_document = []
    by_field_type: dict[str, list[bool]] = defaultdict(list)
    total_fields = 0
    covered_fields = 0

    for document in documents:
        with document:
            annotation = document.annotation
            fields = annotation.fields
            page_text: dict[int, str] = {}
            for page in range(document.page_count):
                words = document.ocr.get_all_words(page, snapped=False)
                page_text[page] = normalize(" ".join(word.text or "" for word in words))

            doc_total = 0
            doc_covered = 0
            for field in fields:
                expected = normalize(field.text or "")
                if not expected:
                    continue
                observed = expected in page_text.get(field.page, "")
                doc_total += 1
                doc_covered += int(observed)
                by_field_type[field.fieldtype or "UNKNOWN"].append(observed)

            total_fields += doc_total
            covered_fields += doc_covered
            per_document.append({
                "document_id": document.docid,
                "document_type": annotation.document_type,
                "language": annotation.language,
                "annotated_kile_fields": doc_total,
                "exact_text_present_in_precomputed_ocr": doc_covered,
                "field_text_coverage": doc_covered / max(1, doc_total),
            })

    return {
        "dataset": "DocILE",
        "split": split,
        "documents_evaluated": len(per_document),
        "annotated_kile_fields": total_fields,
        "exact_text_present_in_precomputed_ocr": covered_fields,
        "micro_field_text_coverage": covered_fields / max(1, total_fields),
        "per_field_type_coverage": {
            key: {
                "fields": len(values),
                "coverage": sum(values) / max(1, len(values)),
            }
            for key, values in sorted(by_field_type.items())
        },
        "documents": per_document,
        "interpretation": (
            "This is an OCR text-availability diagnostic against annotated KILE field strings. "
            "It is not KILE extraction accuracy, localization AP, line-item recognition, or an official DocILE leaderboard score."
        ),
        "limitations": [
            "It tests whether the normalized annotated field string appears in precomputed OCR text on the same page.",
            "It does not test field classification, bounding-box localization, line-item structure, semantic correctness or operational truth.",
            "Use the official DocILE evaluation package and splits for KILE/LIR model comparisons.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Measure annotated-field text availability in DocILE precomputed OCR.")
    parser.add_argument("--dataset-root", type=Path, required=True)
    parser.add_argument("--split", choices=("train", "val", "test", "trainval"), default="val")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--output", type=Path, default=Path("artifacts/docile_ocr_coverage.json"))
    args = parser.parse_args()
    result = run_docile_ocr_coverage(args.dataset_root, args.split, args.limit)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("dataset", "split", "documents_evaluated", "annotated_kile_fields", "micro_field_text_coverage", "output") if k in result} | {"output": str(args.output)}, indent=2))


if __name__ == "__main__":
    main()
