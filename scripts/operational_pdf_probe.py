"""Offline OCR and cross-document reconciliation for authorized EXIM PDFs.

No document is uploaded. Raw OCR text is kept in memory and omitted from output.
Requires PyMuPDF, Pillow, pytesseract, and a local Tesseract executable.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any


def classify_document(text: str) -> str:
    upper = text.upper()
    heading = next((line.strip() for line in upper.splitlines() if line.strip()), "")
    if "SAFTA" in upper and "CERTIFICATE OF ORIGIN" in upper:
        return "safta_certificate"
    markers = (
        ("COMMERCIAL INVOICE", "commercial_invoice"),
        ("SHIPPING INVOICE", "commercial_invoice"),
        ("PACKING LIST", "packing_list"),
        ("TRUCK RECEIPT", "truck_receipt"),
        ("TRUCK CHALLAN", "truck_receipt"),
        ("CONSIGNMENT NOTE", "truck_receipt"),
        ("PROFORMA INVOICE", "proforma_invoice"),
        ("CERTIFICATE OF ORIGIN", "certificate_of_origin"),
        ("SAFTA", "safta_certificate"),
        ("BILL OF LADING", "bill_of_lading"),
        ("BILL OF ENTRY", "export_declaration"),
        ("BILL OF EXPORT", "export_declaration"),
        ("EXPORT DECLARATION", "export_declaration"),
        ("OIL CONTENT TEST", "oil_test_report"),
        ("OIL TEST REPORT", "oil_test_report"),
    )
    if "SHIPPING INVOICE" in upper and "PACKING LIST" in upper:
        return "mixed_invoice_packing_list"
    for marker, kind in markers:
        if heading.startswith(marker):
            return kind
    scores = {
        "commercial_invoice": sum(x in upper for x in ("COMMERCIAL INVOICE", "SHIPPING INVOICE", "AMOUNT CHARGEABLE", "INVOICE NO")),
        "packing_list": sum(x in upper for x in ("PACKING LIST", "NET WEIGHT", "GROSS WEIGHT")),
        "truck_receipt": sum(x in upper for x in ("TRUCK RECEIPT", "TRUCK CHALLAN", "GOODS RECEIVED", "VEHICLE NO", "CONSIGNMENT NOTE")),
        "letter_of_credit": sum(x in upper for x in ("DOCUMENTARY CREDIT", "IRREVOCABLE", "BENEFICIARY")),
        "proforma_invoice": sum(x in upper for x in ("PROFORMA INVOICE", "PROFORMA INV", "PI NO")),
        "certificate_of_origin": sum(x in upper for x in ("CERTIFICATE OF ORIGIN", "ORIGIN CRITERIA")),
        "safta_certificate": sum(x in upper for x in ("SAFTA", "CERTIFICATE OF ORIGIN")),
        "bill_of_lading": sum(x in upper for x in ("BILL OF LADING", "SHIPPED ON BOARD", "PORT OF LOADING")),
        "export_declaration": sum(x in upper for x in ("BILL OF ENTRY", "BILL OF EXPORT", "EXPORT DECLARATION", "EXPORT REF", "CRF/EXP")),
        "oil_test_report": sum(x in upper for x in ("OIL CONTENT TEST", "OIL TEST REPORT", "OIL CONTENT")),
    }
    winner = max(scores, key=scores.get)
    return winner if scores[winner] else "unknown"


def _number(raw: str) -> str:
    return str(round(float(raw.replace(",", "")), 3))


def extract_fields(text: str, *, page_number: int = 1) -> dict[str, dict[str, Any]]:
    patterns = {
        "invoice_number": r"(?im)^\s*(?:INVOICE\s*NO\.?|INV\b\s*NO\.?)\s*(?:&\s*DATE)?[ \t]*[:#]?[ \t]*([A-Z0-9][A-Z0-9 ./-]{3,40}?)(?=[ \t]+(?:DATED?|DATE|DT)\b|[ \t]*$)",
        "invoice_date": r"\b(?:INVOICE|INV)\s*(?:NO\.?)?[^\n]{0,100}?(?:DATED?|DATE|DT\.?)\s*[:#]?\s*(\d{2}[./-]\d{2}[./-]\d{4})",
        "export_reference": r"(?im)^\s*(?:EXP\s+NO\.?|EXPORT\s+REF(?:ERENCE)?\b)[ \t]*[:#]?[ \t]*([A-Z0-9][A-Z0-9/-]{3,30})",
        "crf_exp_number": r"CRF\s*/?\s*EXP\s*NO\.?\s*[:#]?\s*([A-Z0-9/-]{3,30})",
        "truck_receipt_number": r"(?:TRUCK\s*(?:RECEIPT|CHALLAN)\s*NO\.?|CONSIGNMENT\s*NOTE\s*NO\.?)\s*[:=]?\s*([A-Z0-9][A-Z0-9/-]{3,30})",
        "import_permit_number": r"IMPORT\s*PERMIT\s*NO\.?\s*[:=]?\s*([A-Z0-9/-]{6,30})",
        "iec_code": r"IE\s*CODE\s*NO\.?\s*[:=]?\s*([A-Z0-9]{8,15})",
        "package_count": r"(?:N(?:UMBER|BER)\s*OF\s*PKGS?|NUMBER\s*OF\s*PACKAGES)\s*[:=]?\s*([\d,]+)(?:\.\d+)?|(?<!\d)(\d{1,6})\s*(BAGS?|BALES|CARTONS?)\b|(?<!\d)(\d{1,6})\s*PACKAGES?\b(?!\s*(?:\||MARKS|AND\s+DESCRIPTION))",
        "lc_number": r"(?:L/?C\s*(?:NO\.?|NUMBER)|DOCUMENTARY CREDIT NO\.?)\s*[:#.-]*\s*([A-Z0-9][A-Z0-9/-]{5,30})",
        "hs_code": r"(?:H\.?S\.?\s*(?:CODE\s*)?NO\.?|HS\s*CODE)\s*[:#.-]*\s*(\d{4,8}(?:\.\d{2}(?:\.\d{2})?)?)",
        "net_weight_kg": r"(?:TOTAL\s*)?(?:NETT?\s*(?:WEIGHT|WT\.?)|NETTWT_?)\s*[:=]?\s*([\d,]+(?:\.\d+)?)\s*KGS?\b",
        "gross_weight_kg": r"(?:TOTAL\s*)?GROSS\s*(?:WEIGHT|WT\.?)\s*[:=]?\s*([\d,]+(?:\.\d+)?)\s*KGS?\b",
        "quantity_kg": r"QUANTITY\s*[:=]?\s*([\d,]+(?:\.\d+)?)\s*KGS?\b",
        "quantity_pcs": r"\b([\d,]+)\s*(?:PCS|PIECES)\b(?!\s+PER\s+BALE)",
    }
    fields: dict[str, dict[str, Any]] = {}
    for name, pattern in patterns.items():
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            raw = next(group for group in match.groups() if group is not None).strip()
            if name.endswith("_kg"):
                value = _number(raw)
            elif name in {"package_count", "quantity_pcs"}:
                value = raw.replace(",", "").upper()
            else:
                value = " ".join(raw.upper().split())
            evidence = next(
                (line.strip() for line in text.splitlines() if raw.casefold() in line.casefold()),
                raw,
            )
            fields[name] = {
                "value": value,
                "evidence": evidence[:240],
                "page": page_number,
                "extraction_method": "regex_candidate",
            }
    export_reference = fields.get("export_reference", {}).get("value")
    crf_exp_number = fields.get("crf_exp_number", {}).get("value")
    if export_reference:
        parts = export_reference.split("/")
        serial = parts[-2] if len(parts) >= 3 else parts[-1]
        fields["export_reference_serial"] = {
            "value": serial,
            "evidence": fields["export_reference"]["evidence"],
            "page": page_number,
            "extraction_method": "derived_reference_component_requires_review",
        }
    elif crf_exp_number:
        fields["export_reference_serial"] = {
            "value": crf_exp_number,
            "evidence": fields["crf_exp_number"]["evidence"],
            "page": page_number,
            "extraction_method": "derived_reference_component_requires_review",
        }
    lines = text.splitlines()
    for index, line in enumerate(lines):
        if re.search(r"WEIGHT\s+(?:OF\s+GOODS\s+)?MAY\s+V(?:AR|ER)Y|WEIGHT\s+TOLERANCE", line, re.IGNORECASE):
            clause = line.strip()
            if not re.search(r"MOISTURE", clause, re.IGNORECASE) and index + 1 < len(lines):
                next_line = lines[index + 1].strip()
                if re.search(r"(?:MOISTURE|%|[+-]\s*\d)", next_line, re.IGNORECASE):
                    clause = f"{clause} {next_line}"
            fields["weight_tolerance_note"] = {
                "value": " ".join(clause.upper().split()),
                "evidence": clause[:240],
                "page": page_number,
                "extraction_method": "multi_line_regex_candidate",
            }
            break
    if "hs_code" not in fields:
        codes = re.findall(r"\b(\d{4,8}(?:\.\d{2}(?:\.\d{2})?)?)\b", text)
        if codes:
            fields["hs_code"] = {
                "value": max(sorted(set(codes)), key=codes.count),
                "evidence": "OCR-detected HS-code pattern; verify against source",
                "page": page_number,
                "extraction_method": "frequency_fallback_requires_review",
            }
    commodity = re.search(r"\b(CHICK\s+PEA\s+BRAN|WHEAT\s+BRAN|RICE\s+BRAN|JUTE\s+SACKS?)\b", text, re.I)
    if commodity:
        fields["commodity"] = {
            "value": " ".join(commodity.group(1).upper().split()),
            "evidence": commodity.group(0),
            "page": page_number,
            "extraction_method": "regex_candidate",
        }
    return fields


def rotation_from_osd(osd_text: str) -> int:
    """Return Tesseract's clockwise correction in degrees, or zero if absent."""
    match = re.search(r"(?m)^Rotate:\s*(\d+)\s*$", osd_text)
    return int(match.group(1)) % 360 if match else 0


def ocr_pdf(path: Path, dpi: int = 220) -> dict[str, Any]:
    if isinstance(dpi, bool) or not isinstance(dpi, int) or not 100 <= dpi <= 400:
        raise ValueError("dpi must be an integer between 100 and 400")
    if not path.is_file() or path.suffix.lower() != ".pdf":
        raise ValueError(f"not a PDF file: {path}")
    try:
        import fitz
        import pytesseract
        from PIL import Image
    except ImportError as exc:
        raise RuntimeError("Install requirements-operational-probe.txt and the Tesseract executable") from exc

    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    page_results: list[dict[str, Any]] = []
    confidences: list[float] = []
    with fitz.open(path) as pdf:
        page_count = len(pdf)
        for page_number, page in enumerate(pdf, start=1):
            pix = page.get_pixmap(dpi=dpi, alpha=False)
            image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
            rotation = 0
            try:
                rotation = rotation_from_osd(pytesseract.image_to_osd(image))
            except Exception:
                # OSD can fail on sparse scans; preserve the original orientation.
                rotation = 0
            if rotation:
                image = image.rotate(-rotation, expand=True)
            data = pytesseract.image_to_data(
                image, output_type=pytesseract.Output.DICT, config="--psm 6"
            )
            lines: dict[tuple[int, int, int], list[str]] = {}
            page_confidences: list[float] = []
            for i, token in enumerate(data.get("text", [])):
                token = token.strip()
                if not token:
                    continue
                key = (int(data["block_num"][i]), int(data["par_num"][i]), int(data["line_num"][i]))
                lines.setdefault(key, []).append(token)
                try:
                    score = float(data["conf"][i])
                    if score >= 0:
                        page_confidences.append(score / 100.0)
                        confidences.append(score / 100.0)
                except (TypeError, ValueError):
                    pass
            page_text = "\n".join(" ".join(words) for words in lines.values())
            page_results.append({
                "page": page_number,
                "rotation_applied_degrees_clockwise": rotation,
                "document_type": classify_document(page_text),
                "ocr_word_count": len(page_text.split()),
                "mean_word_confidence": round(sum(page_confidences) / len(page_confidences), 4)
                    if page_confidences else None,
                "fields": extract_fields(page_text, page_number=page_number),
            })
    # Reconstruct a text-only view from page evidence for document-level
    # classification without retaining raw OCR in the returned object.
    page_types = {item["document_type"] for item in page_results if item["document_type"] != "unknown"}
    if len(page_types) > 1:
        document_type = "mixed_document_pdf"
    elif page_types:
        document_type = next(iter(page_types))
    else:
        document_type = "unknown"
    merged_fields = {}
    for page_result in page_results:
        for name, value in page_result["fields"].items():
            merged_fields.setdefault(name, value)
    return {
        "source_sha256": digest,
        "page_count": page_count,
        "document_type": document_type,
        "ocr_word_count": sum(item["ocr_word_count"] for item in page_results),
        "mean_word_confidence": round(sum(confidences) / len(confidences), 4) if confidences else None,
        "fields": merged_fields,
        "page_fields": page_results,
    }


def reconcile(documents: list[dict[str, Any]]) -> dict[str, Any]:
    if not isinstance(documents, list) or any(not isinstance(doc, dict) for doc in documents):
        raise ValueError("documents must be a list of document result objects")
    observations_by_field: dict[str, list[dict[str, Any]]] = {}
    for doc in documents:
        source_hash = doc.get("source_sha256")
        page_records = doc.get("page_fields")
        if isinstance(page_records, list):
            sources = [
                (page.get("document_type", doc.get("document_type", "unknown")),
                 page.get("page"), page.get("fields", {}))
                for page in page_records
            ]
        else:
            sources = [(doc.get("document_type", "unknown"), None, doc.get("fields", {}))]
        for document_type, page_number, fields in sources:
            if not isinstance(fields, dict):
                raise ValueError("each page fields value must be an object")
            for name, item in fields.items():
                if not isinstance(item, dict) or not isinstance(item.get("value"), str):
                    raise ValueError(f"field {name!r} must contain a string value")
                observations_by_field.setdefault(name, []).append({
                    "document_type": document_type,
                    "source_sha256": source_hash,
                    "page": item.get("page", page_number),
                    "value": item["value"],
                    "evidence": item.get("evidence"),
                    "extraction_method": item.get("extraction_method", "unknown"),
                })
    comparisons = {}
    for name, observations in sorted(observations_by_field.items()):
        distinct = sorted({item["value"] for item in observations})
        status = "AGREES" if len(distinct) == 1 and len(observations) > 1 else (
            "CONFLICT" if len(distinct) > 1 else "INSUFFICIENT_COVERAGE"
        )
        comparisons[name] = {
            "status": status, "document_count": len(observations),
            "distinct_values": distinct, "observations": observations,
        }
    conflicts = sum(item["status"] == "CONFLICT" for item in comparisons.values())
    return {
        "document_count": len(documents),
        "field_comparisons": comparisons,
        "fields_with_conflicts": conflicts,
        "fields_agreeing": sum(item["status"] == "AGREES" for item in comparisons.values()),
        "fields_with_insufficient_coverage": sum(
            item["status"] == "INSUFFICIENT_COVERAGE" for item in comparisons.values()
        ),
        "overall_status": "CONFLICT" if conflicts else "REVIEW_REQUIRED",
        "interpretation": "Candidate OCR reconciliation only; human review required.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", nargs="+", type=Path)
    parser.add_argument("--dpi", type=int, default=220)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if not 100 <= args.dpi <= 400:
        parser.error("--dpi must be between 100 and 400")
    documents = [ocr_pdf(path, args.dpi) for path in args.pdf]
    result = {
        "schema": "exim-operational-pdf-probe-v1",
        "documents": documents,
        "reconciliation": reconcile(documents),
        "limitations": [
            "OCR confidence is not field-level correctness",
            "regex extraction is a candidate generator, not verified extraction",
            "one operational case is not a benchmark or generalization claim",
            "human review is required before any consequential use",
            "raw OCR text is not stored",
        ],
    }
    output = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    if args.output:
        args.output.write_text(output, encoding="utf-8")
    else:
        print(output)


if __name__ == "__main__":
    main()
