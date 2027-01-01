# Private corpus intake and authorized structural release

The operational PDF archive must remain outside Git, in owner-controlled local storage. This pipeline uses only local MBOX/PDF files and local Tesseract/PyMuPDF; no Google credentials, model API keys, cloud calls, or source content are committed. Files are content-addressed by SHA-256 **privately** and exact-byte duplicates are retained as occurrence references, not counted as separate unique PDFs. Byte identity is not shipment identity.

## Intake
For an authorized local MBOX export, or downloaded packet directories:
```bash
python scripts/private_pdf_corpus.py --private-root /private/exim-corpus ingest-mbox /private/export.mbox --start-year 2021 --end-year 2026 --max-messages 250
python scripts/private_pdf_corpus.py --private-root /private/exim-corpus ingest-dirs /private/packet1 /private/packet2
python scripts/private_pdf_corpus.py --private-root /private/exim-corpus status
python scripts/private_pdf_corpus.py --private-root /private/exim-corpus audit --max-documents 100 --workers 4
```
Repeat the MBOX command with the same file and parameters to resume; the archive is identified by its full-file SHA-256, and SQLite records the next message index. The MBOX Date header is interpreted in UTC; invalid or unknown-timezone dates are reported as rejected, and header date is not guaranteed to match Gmail internal receipt time. This is a local ingestion path, not a GitHub/Gmail connector or automatic export of emails. Input PDF size is capped at 50 MiB; byte signatures are checked, unreadable PDFs are recorded as failed/partial, and local audit work can be resumed. Root and blob directories must be owner-only and outside all Git worktrees. Source data and the SQLite manifest contain sensitive values and must never be committed.

## Public data-minimized structure
```bash
python scripts/private_pdf_corpus.py --private-root /private/exim-corpus export-profiles --minimum-group-size 5 --confirm-authorized-deidentified-release --output /private/review/profiles.json
```
The explicit flag confirms authorization to prepare a de-identified release; the file still needs a human residual-disclosure review before publication. The export has fixed-vocabulary coarse document categories and field-presence indicators, and grouped document-pair linkage candidates. Exact original values, evidence text, file names, paths, hashes, email metadata, dates, company names, addresses and identifiers are not exported. Groups with fewer than five byte-distinct documents/pairs **or** fewer than five distinct provisional packet supports are suppressed. This precaution cannot guarantee anonymity, independence, unique shipment counts or correctness.

The source-derived profiles are **candidate observations**, not a gold-standard benchmark or verified shipment links. Do not infer true discrepancies from OCR or a proforma match. A qualified reviewer must independently verify the original evidence and authorize any richer release. The public repository must not contain original source PDFs or unredacted manifests.

## Tests
```bash
python -m unittest discover -s tests -p 'test_private_pdf_corpus.py' -v
```
Seven artificial-data tests check resumable MBOX intake, stable deduplication, malformed PDF rejection, Git-worktree isolation, rare-group suppression, packet support, and leakage of identifiers/values.
