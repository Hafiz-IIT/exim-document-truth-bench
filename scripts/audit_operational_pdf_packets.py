"""Local operational PDF candidate reconciliation.

Usage: python scripts/audit_operational_pdf_packets.py /private/packet1 /private/packet2
Each directory is a provisional group, not proof of a shared transaction.
The default output is aggregate-only; use --private-output only on authorized local storage.
No network/model APIs are used. Requires PyMuPDF, Pillow and Tesseract CLI (eng, osd).
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import io
import itertools
import json
import os
from pathlib import Path
import re
import subprocess

try:
    from .operational_pdf_probe import classify_document, extract_fields
except ImportError:
    from operational_pdf_probe import classify_document, extract_fields

LINK_FIELDS = {"invoice_number", "export_reference", "crf_exp_number"}
PROVISIONAL_LINK_FIELDS = {"proforma_invoice_number"}
COMPARE_FIELDS = (
    "invoice_number", "invoice_date", "export_reference", "crf_exp_number", "lc_number",
    "hs_code", "net_weight_kg", "gross_weight_kg", "quantity_kg", "quantity_pcs",
    "package_count", "commodity",
)
NON_VERIFIED_METHODS = {"frequency_fallback_requires_review", "derived_reference_component_requires_review"}

def canonical_reference(value: str) -> str:
    return re.sub(r"\s+", "", value.upper().strip(".,;:"))

def labelled_invoice_references(text: str) -> dict[str, list[str]]:
    """Collect labelled reference tokens, preserving proforma vs commercial scope."""
    pattern = re.compile(
        r"(?i)\b(?:(PRO[ \t]*FORMA)[ \t]+)?(?:(?:COMMERCIAL|SHIPPING)[ \t]+)?"
        r"(?:INVOICE|INV\.?)[ \t]*(?:NO\.?|NUMBER|#)[ \t]*(?:&[ \t]*DATE)?"
        r"[ \t]*[:#]?[ \t]*(?:\n[ \t]*)?([A-Z0-9][A-Z0-9./_-]{4,39})"
    )
    found = defaultdict(set)
    for match in pattern.finditer(text):
        token = canonical_reference(match.group(2))
        if len(re.sub(r"[^A-Z0-9]", "", token)) < 5 or not re.search(r"\d", token):
            continue
        if re.fullmatch(r"\d{1,4}[./-]\d{1,2}[./-]\d{2,4}", token):
            continue  # date, not reference
        key = "proforma_invoice_number" if match.group(1) else "invoice_number"
        found[key].add(token)
    return {key: sorted(values) for key, values in found.items()}

def candidate_fields(text: str, page: int) -> dict:
    fields = {
        key: value for key, value in extract_fields(text, page_number=page).items()
        if value.get("extraction_method") not in NON_VERIFIED_METHODS
    }
    # Scope invoice references by explicit label; never turn a proforma into a commercial ID.
    fields.pop("invoice_number", None)
    for key, candidates in labelled_invoice_references(text).items():
        if len(candidates) == 1:
            fields[key] = {"value": candidates[0], "page": page,
                           "extraction_method": "labelled_reference_candidate"}
    return fields

def references(doc: dict, keys=LINK_FIELDS) -> set[tuple[str, str]]:
    found = set()
    for page in doc["pages"]:
        for key, item in page.get("fields", {}).items():
            value = item["value"]
            canonical = canonical_reference(value)
            if (
                key in keys and len(re.sub(r"[^A-Z0-9]", "", canonical)) >= 5 and re.search(r"\d", value)
                and not re.search(r"\b(?:DATE|DATED|NUMBER|QUANTITY)\b", value, re.I)
            ):
                found.add((key, canonical))
    return found

def values(doc: dict, field: str) -> set[str]:
    return {p["fields"][field]["value"] for p in doc["pages"] if field in p.get("fields", {})}

def compare_packets(documents: list[dict]) -> dict:
    """Deduplicate identical PDFs; only compare distinct PDFs in a packet with a shared reference.

    Linkage and all comparisons remain candidates. LC alone does not link shipments.
    """
    unique = {}
    for document in documents:
        unique.setdefault((document["packet"], document["sha256"]), document)
    docs = list(unique.values())
    matched = unmatched = provisional_matches = 0
    comparisons = Counter()
    comparison_fields = Counter()
    for left, right in itertools.combinations(docs, 2):
        if left["packet"] != right["packet"]:
            continue
        if not references(left) & references(right):
            if references(left, PROVISIONAL_LINK_FIELDS) & references(right, PROVISIONAL_LINK_FIELDS):
                # A proforma may span multiple shipments; record linkage but no shipment comparisons.
                provisional_matches += 1
            else:
                unmatched += 1
            continue
        matched += 1
        for field in COMPARE_FIELDS:
            a, b = values(left, field), values(right, field)
            if not a or not b:
                continue
            status = "ambiguous" if len(a) > 1 or len(b) > 1 else (
                "agreement_candidate" if a == b else "difference_candidate"
            )
            comparisons[status] += 1
            comparison_fields[field] += 1
    pages = [p for doc in docs for p in doc["pages"]]
    return {
        "pdfs_read": len(documents),
        "unique_pdf_bytes": len({d["sha256"] for d in documents}),
        "unique_packet_documents": len(docs),
        "pages_processed_after_packet_deduplication": len(pages),
        "extraction_modes": dict(Counter(p["mode"] for p in pages)),
        "nonempty_pages": sum(p.get("word_count", 0) > 0 for p in pages),
        "page_type_candidates": dict(Counter(p.get("type", "failed") for p in pages)),
        "pages_with_labelled_candidates": sum(bool(p.get("fields")) for p in pages),
        "field_candidates": sum(len(p.get("fields", {})) for p in pages),
        "matched_document_pairs": matched,
        "proforma_reference_only_pairs": provisional_matches,
        "unmatched_document_pairs": unmatched,
        "comparisons": dict(comparisons),
        "comparison_fields": dict(comparison_fields),
        "interpretation": "Unverified OCR/regex candidates; not gold labels or extraction accuracy."
    }

def _tesseract(image, *args: str) -> str:
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    env = dict(os.environ)
    env.setdefault("OMP_THREAD_LIMIT", "1")
    result = subprocess.run(
        ["tesseract", "stdin", "stdout", *args], input=buffer.getvalue(),
        capture_output=True, timeout=65, env=env, check=False,
    )
    return result.stdout.decode(errors="replace") if result.returncode == 0 else ""

def ocr_page(page, dpi: int) -> tuple[str, list[float]]:
    from PIL import Image
    pixmap = page.get_pixmap(dpi=dpi, alpha=False)
    image = Image.frombytes("RGB", (pixmap.width, pixmap.height), pixmap.samples)
    osd = _tesseract(image, "--psm", "0", "-l", "osd")
    rotation = re.search(r"(?m)^Rotate:\s*(\d+)\s*$", osd)
    if rotation and int(rotation.group(1)):
        image = image.rotate(-int(rotation.group(1)), expand=True)
    tsv = _tesseract(image, "-l", "eng", "--psm", "6", "tsv")
    if not tsv.strip():
        raise RuntimeError("no OCR TSV returned")
    lines = defaultdict(list)
    scores = []
    for row in csv.DictReader(io.StringIO(tsv), delimiter="\t"):
        token = (row.get("text") or "").strip()
        if not token:
            continue
        lines[tuple(row.get(k) for k in ("block_num", "par_num", "line_num"))].append(token)
        try:
            score = float(row.get("conf", "-1"))
            if score >= 0:
                scores.append(score / 100)
        except ValueError:
            pass
    return "\n".join(" ".join(tokens) for tokens in lines.values()), scores

def process_pdf(path: Path, packet: str, ordinal: str, dpi: int, retain_text: bool = False) -> dict:
    import fitz
    output = {"id": ordinal, "packet": packet, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "pages": []}
    with fitz.open(path) as pdf:
        for i, page in enumerate(pdf, 1):
            try:
                text = page.get_text("text")
                scores = []
                mode = "native"
                if len(re.sub(r"\s", "", text)) < 100:
                    text, scores = ocr_page(page, dpi)
                    mode = "ocr"
                output["pages"].append({
                    "page": i, "mode": mode, "word_count": len(text.split()),
                    "mean_ocr_confidence": round(sum(scores)/len(scores), 4) if scores else None,
                    "type": classify_document(text), "fields": candidate_fields(text, i),
                    **({"private_page_text": text} if retain_text else {}),
                })
            except Exception as exc:
                output["pages"].append({"page": i, "mode": "failed", "error_type": type(exc).__name__})
    return output

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packet_dirs", nargs="+", type=Path)
    parser.add_argument("--dpi", type=int, default=180)
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--private-output", type=Path, help="Sensitive field values, evidence and hashes. Never upload.")
    args = parser.parse_args()
    if not 100 <= args.dpi <= 400 or not 1 <= args.workers <= 4:
        parser.error("DPI must be 100–400 and workers 1–4")
    jobs = []
    for i, directory in enumerate(args.packet_dirs, 1):
        if not directory.is_dir():
            parser.error("Each packet argument must be a directory")
        for j, path in enumerate(sorted(p for p in directory.iterdir() if p.is_file() and p.suffix.lower()==".pdf"), 1):
            jobs.append((path, f"P{i}", f"P{i}-D{j}", args.dpi))
    if not jobs:
        parser.error("No PDFs in supplied packet directories")
    def run(job):
        try:
            return process_pdf(*job)
        except Exception as exc:
            return {"id":job[2], "error_type":type(exc).__name__}
    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        results = list(executor.map(run, jobs))
    docs = [d for d in results if "pages" in d]
    summary = compare_packets(docs)
    summary.update({"pdfs_attempted":len(jobs),"failed_documents":len(results)-len(docs)})
    if args.private_output:
        # Exclusive creation, owner-readable only; never print raw source values.
        fd = os.open(args.private_output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump({"documents": results, "summary": summary}, handle, indent=2)
    print(json.dumps(summary, indent=2))
    if not docs or any(p["mode"] == "failed" for d in docs for p in d["pages"]) or len(docs) != len(jobs):
        raise SystemExit(2)

if __name__ == "__main__":
    main()
