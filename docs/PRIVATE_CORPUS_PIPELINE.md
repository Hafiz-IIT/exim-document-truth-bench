# Private corpus intake and authorized structural release

The operational PDF archive must remain outside Git, in owner-controlled local storage. This pipeline uses only local MBOX/PDF files and local Tesseract/PyMuPDF; no Google credentials, model API keys, cloud calls, or source content are committed. Files are content-addressed by SHA-256 **privately** and exact-byte duplicates are retained as occurrence references, not counted as separate unique PDFs. Byte identity is not shipment identity.

## Full Gmail Takeout archive (recommended for large corpora)

The account owner exports an authorized, research-relevant Mail label through Google Takeout. Supply the resulting MBOX or ZIP file(s) on an access-controlled local disk. An MBOX contains the actual attachment bytes; filenames are not used as evidence. Do not commit the archive.

Install PyMuPDF and Pillow, and install Tesseract with English and orientation language data. The following one command streams MBOX members from ZIP(s), decodes every eligible PDF attachment, byte-deduplicates them, and runs native extraction or OCR and field classification in resumable batches:

```bash
python -m pip install PyMuPDF Pillow
python scripts/process_takeout.py --private-root /private/exim-corpus --start-year 2021 --end-year 2026 --workers 4 --retain-pdf-text /private/takeout-001.zip /private/takeout-002.zip
```

Use `--retain-pdf-text` only when authorized to retain full extracted page text in the private SQLite database; omit it for field candidates only. No message body text is saved. Output is aggregate progress only. All archives, originals, complete page text, values, private hashes, and manifest stay private. The script accepts a direct MBOX instead of ZIP; it does not extract unrelated ZIP members or trust member paths. It consumes all matching messages in the supplied archive, not an arbitrary sample. If interrupted, re-run with exactly the same original archive and year range; byte duplicates are not stored twice. To resume only pending PDF audits without re-reading the archives, omit the archive arguments. A nonzero exit after OCR indicates partial/failed documents still require review. Files above the input size cap are separately recorded as rejected. Set `--end-year 2027` if a new archive intentionally covers 2027; use a fresh corpus or the same original policy for resume. A privately exported label is preferable to exporting unrelated mailbox contents. Multiple labels/archives can contain the same messages; only byte-distinct PDF counts are globally deduplicated.

Use a private disk with sufficient free space for archive, staged MBOX, original PDF blobs and private extraction database; do not place them in Git. For ZIP files too large for upload, run the command on the machine holding the export. Do not guess the number of unique shipments, treat OCR candidates as ground truth, or publish additional aggregates without explicit release authorization.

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

Additional bulk-ingestion tests: `python -m unittest discover -s tests -p 'test_process_takeout.py' -v`. Tests create artificial PDF attachments and confirm actual page content extraction, byte deduplication, private text retention, ZIP path isolation, and resume behavior.

## Cross-email candidate reconciliation and human review

After bulk auditing, build a private review queue:

```bash
python scripts/private_reference_review.py --private-root /private/exim-corpus build
python scripts/private_reference_review.py --private-root /private/exim-corpus export-pending --limit 100
```

An inverted index of explicitly labelled strict references links byte-distinct candidate PDFs even if they came from different emails. Common references above the configured frequency limit are suppressed to avoid unbounded pair generation and obvious ambiguity. A shared reference does not establish shipment identity. The private queue stores candidate field agreement/disagreement and the original PDF paths for review. Candidate IDs, exact references, and values are private; the exported JSONL is owner-only, must remain outside Git, and must not be uploaded.

A qualified human can open both source PDFs and record a same-transaction, different-transaction, or uncertain determination with a reviewer identifier and evidence note using `record-human-review`. This is a local record, not proof of independent review or gold field labels. Changed candidate details invalidate prior review status. Do not add reviewers or decisions automatically. Use a separate field-level annotation protocol before reporting extraction or reconciliation accuracy.
