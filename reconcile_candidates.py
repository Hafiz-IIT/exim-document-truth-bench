"""Conservative cross-document reconciliation for grounded extraction candidates.

This module does not choose a winning value. It groups evidence by field,
normalizes only safe numeric representations, and emits explicit agreement,
single-source, missing, or conflict states. Candidate provenance is retained.
"""
from __future__ import annotations

from collections import defaultdict
from decimal import Decimal, InvalidOperation
import re


NUMERIC_FIELDS = {"net_weight_kg", "gross_weight_kg", "quantity", "package_count"}


def _canonical(field_name: str, value: str) -> str:
    text = str(value).strip()
    if field_name in NUMERIC_FIELDS:
        try:
            number = Decimal(text.replace(",", ""))
        except InvalidOperation:
            return text
        if number.is_finite():
            return format(number.normalize(), "f")
    # Identifiers remain exact apart from surrounding and repeated whitespace.
    return re.sub(r"\s+", " ", text).casefold()


def reconcile_candidates(candidates: list[dict], *, expected_fields: tuple[str, ...] | None = None) -> list[dict]:
    """Reconcile extracted field candidates without adjudicating conflicts.

    Each candidate must include field_name, value, document_id, document_type,
    evidence_id, source_sha256, page, evidence_span, and grounding_status.
    Duplicate candidates from one document are retained and count as one
    document for support. Distinct values within a document are still conflicts.
    """
    if not isinstance(candidates, list):
        raise TypeError("candidates must be a list")
    required = {
        "field_name", "value", "document_id", "document_type", "evidence_id",
        "source_sha256", "page", "evidence_span", "grounding_status",
    }
    grouped = defaultdict(list)
    for index, item in enumerate(candidates):
        if not isinstance(item, dict) or not required.issubset(item):
            raise ValueError(f"candidate {index} is missing required provenance fields")
        if not all(isinstance(item[k], str) and item[k].strip() for k in (
            "field_name", "value", "document_id", "document_type", "evidence_id",
            "source_sha256", "evidence_span", "grounding_status"
        )):
            raise ValueError(f"candidate {index} contains an empty or non-string required field")
        digest = item["source_sha256"]
        if len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
            raise ValueError(f"candidate {index} has an invalid lowercase SHA-256 source digest")
        if isinstance(item["page"], bool) or not isinstance(item["page"], int) or item["page"] < 1:
            raise ValueError(f"candidate {index} has an invalid page")
        grouped[item["field_name"]].append(dict(item))

    fields = list(expected_fields) if expected_fields is not None else sorted(grouped)
    output = []
    for field in fields:
        rows = grouped.get(field, [])
        if not rows:
            output.append({"field_name": field, "status": "MISSING", "values": [], "document_count": 0, "evidence": []})
            continue
        buckets = defaultdict(list)
        for row in rows:
            buckets[_canonical(field, row["value"])].append(row)
        if len(buckets) > 1:
            status = "CONFLICT"
        elif len({r["document_id"] for r in rows}) > 1:
            status = "AGREEMENT"
        else:
            status = "SINGLE_SOURCE"
        # Preserve every observed surface form and every evidence pointer.
        output.append({
            "field_name": field,
            "status": status,
            "values": sorted({r["value"] for r in rows}),
            "document_count": len({r["document_id"] for r in rows}),
            "evidence": sorted(rows, key=lambda r: (r["document_id"], r["page"], r["evidence_id"])),
            "adjudication_required": status == "CONFLICT",
        })
    return output
