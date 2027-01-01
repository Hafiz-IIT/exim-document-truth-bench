# Local operational PDF packet auditor

This tool supports authorized local document inspection without hosted model or OCR APIs. It is not an adjudicated benchmark, customs decision system or extraction-accuracy claim. No operational data or operational audit results are distributed with this tool.

```bash
python scripts/audit_operational_pdf_packets.py /private/packet1 /private/packet2
python -m unittest discover -s tests -p 'test_audit_operational_pdf_packets.py'
```

Requirements: PyMuPDF, Pillow, local Tesseract CLI with English and orientation data. The default output is an aggregate summary; output is for private use unless disclosure is authorized. An optional private-output file contains sensitive field values, evidence and hashes. Never commit it or upload it to third-party services.

The tool uses native PDF text where available and local OCR otherwise, deduplicates identical PDF bytes within each provisional packet, excludes unlabelled numeric HS-code fallback candidates, preserves distinctions between commercial invoice references and proforma references, and compares shipment-level candidate fields only when a labelled shipment-reference candidate matches. A proforma invoice or letter of credit may cover several shipments and alone is insufficient for shipment linkage. Conflicts in OCR candidate values are not verified document discrepancies.

The unit tests use artificial values to check scope separation, duplicate control, multiple-value abstention, link prerequisites and non-disclosure in aggregate output. Independent document review and a separately governed evaluation set are required for extraction accuracy or benchmark quality claims.
