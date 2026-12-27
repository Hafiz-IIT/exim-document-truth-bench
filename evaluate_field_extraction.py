"""Field-level evaluation for adjudicated extraction gold labels.

Input files are JSON arrays of {document_id, field_name, value}. Prediction
rows may additionally carry evidence_span and grounding_status from the
grounded extractor. A missing row is treated as an absent prediction only for
a field explicitly represented in the gold set.
"""
from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path
import re


NUMERIC_FIELDS = {"net_weight_kg", "gross_weight_kg", "quantity", "package_count"}
VALID_GROUNDING = {"MODEL_SPAN_MATCH", "DERIVED_VERBATIM_LINE_MATCH"}


def _present(value) -> bool:
    return value is not None and str(value).strip() != ""


def _normalize(field_name: str, value: str) -> str:
    text = str(value).strip()
    if field_name in NUMERIC_FIELDS:
        try:
            number = Decimal(text.replace(",", ""))
        except InvalidOperation:
            return re.sub(r"\s+", " ", text).casefold()
        if number.is_finite():
            return format(number.normalize(), "f")
    return re.sub(r"\s+", " ", text).casefold()


def _index(rows: list[dict], label: str) -> dict:
    if not isinstance(rows, list):
        raise TypeError(f"{label} must be a list")
    indexed = {}
    for i, row in enumerate(rows):
        if not isinstance(row, dict):
            raise ValueError(f"{label}[{i}] must be an object")
        if not isinstance(row.get("document_id"), str) or not row["document_id"].strip():
            raise ValueError(f"{label}[{i}] has invalid document_id")
        if not isinstance(row.get("field_name"), str) or not row["field_name"].strip():
            raise ValueError(f"{label}[{i}] has invalid field_name")
        if "value" not in row:
            raise ValueError(f"{label}[{i}] is missing value")
        value = row["value"]
        if value is not None and (
            isinstance(value, bool) or not isinstance(value, (str, int, float))
            or (isinstance(value, float) and not math.isfinite(value))
        ):
            raise ValueError(f"{label}[{i}] has an invalid scalar value")
        key = (row["document_id"].strip(), row["field_name"].strip())
        if key in indexed:
            raise ValueError(f"{label} contains duplicate document/field key: {key}")
        indexed[key] = dict(row)
    return indexed


def _safe_div(num: int, den: int) -> float | None:
    return num / den if den else None


def _metrics(correct: int, predicted: int, gold: int) -> dict:
    precision = _safe_div(correct, predicted)
    recall = _safe_div(correct, gold)
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision is not None and recall is not None and precision + recall
        else (0.0 if precision == 0 or recall == 0 else None)
    )
    return {"precision": precision, "recall": recall, "f1": f1}


def evaluate(gold_rows: list[dict], prediction_rows: list[dict]) -> dict:
    gold = _index(gold_rows, "gold")
    predictions = _index(prediction_rows, "predictions")
    extra = sorted(set(predictions) - set(gold))
    if extra:
        raise ValueError(f"predictions contain fields absent from gold scope: {extra[:3]}")

    fields = sorted({field for _, field in gold})
    per_field = {}
    totals = {
        "gold_present": 0, "predicted_present": 0,
        "exact_correct": 0, "normalized_correct": 0,
        "grounded_predictions": 0, "ungrounded_predictions": 0,
    }
    exact_macro, normalized_macro = [], []
    for field in fields:
        keys = [key for key in gold if key[1] == field]
        gold_n = predicted_n = exact_n = norm_n = grounded_n = ungrounded_n = 0
        for key in keys:
            expected = gold[key]["value"]
            predicted_row = predictions.get(key, {})
            actual = predicted_row.get("value")
            gold_has, pred_has = _present(expected), _present(actual)
            gold_n += int(gold_has)
            predicted_n += int(pred_has)
            if pred_has:
                if (
                    isinstance(predicted_row.get("evidence_span"), str)
                    and predicted_row["evidence_span"].strip()
                    and predicted_row.get("grounding_status") in VALID_GROUNDING
                ):
                    grounded_n += 1
                else:
                    ungrounded_n += 1
            if gold_has and pred_has:
                exact_n += int(str(expected).strip() == str(actual).strip())
                norm_n += int(_normalize(field, expected) == _normalize(field, actual))
        exact_metrics = _metrics(exact_n, predicted_n, gold_n)
        normalized_metrics = _metrics(norm_n, predicted_n, gold_n)
        per_field[field] = {
            "gold_present": gold_n,
            "predicted_present": predicted_n,
            "exact_correct": exact_n,
            "normalized_correct": norm_n,
            "exact": exact_metrics,
            "normalized": normalized_metrics,
            "grounded_predictions": grounded_n,
            "ungrounded_or_unverified_predictions": ungrounded_n,
        }
        totals["gold_present"] += gold_n
        totals["predicted_present"] += predicted_n
        totals["exact_correct"] += exact_n
        totals["normalized_correct"] += norm_n
        totals["grounded_predictions"] += grounded_n
        totals["ungrounded_predictions"] += ungrounded_n
        if exact_metrics["f1"] is not None:
            exact_macro.append(exact_metrics["f1"])
        if normalized_metrics["f1"] is not None:
            normalized_macro.append(normalized_metrics["f1"])

    exact_micro = _metrics(totals["exact_correct"], totals["predicted_present"], totals["gold_present"])
    normalized_micro = _metrics(totals["normalized_correct"], totals["predicted_present"], totals["gold_present"])
    return {
        "scope": {"gold_document_field_pairs": len(gold), "fields": fields},
        "micro": {"exact": exact_micro, "normalized": normalized_micro},
        "macro_f1": {
            "exact": sum(exact_macro) / len(exact_macro) if exact_macro else None,
            "normalized": sum(normalized_macro) / len(normalized_macro) if normalized_macro else None,
        },
        "counts": totals,
        "per_field": per_field,
        "limitations": [
            "Gold labels must be independently adjudicated before interpreting these metrics.",
            "A wrong non-empty prediction counts as both a precision error and a recall miss for its field.",
            "Numeric normalization is limited to declared measurement/count fields; identifiers preserve leading zeros and punctuation.",
            "Grounding coverage checks presence of an accepted evidence span/status, not semantic correctness or OCR truth.",
            "This evaluator does not estimate confidence calibration or cross-document authenticity.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gold", required=True, type=Path)
    parser.add_argument("--predictions", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    gold_rows = json.loads(args.gold.read_text(encoding="utf-8"))
    prediction_rows = json.loads(args.predictions.read_text(encoding="utf-8"))
    result = evaluate(gold_rows, prediction_rows)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"scope": result["scope"], "micro": result["micro"], "counts": result["counts"]}, indent=2))


if __name__ == "__main__":
    main()
