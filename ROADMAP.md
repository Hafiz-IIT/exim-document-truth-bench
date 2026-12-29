# Roadmap

## Completed
- [x] Synthetic cross-document truth benchmark and scenario generation
- [x] Field-level provenance, reconciliation states and OCR-span grounding
- [x] Public document-dataset adapters and extraction evaluation
- [x] Adversarial extraction and operational-PDF probe tests
- [x] 22 public redacted/transformed real-document case fixtures (RWD-EXIM-002 through RWD-EXIM-023)
- [x] Case-specific regression tests for invoice/packing/LC/LEO/authorization discrepancies
- [x] CI tests and deterministic benchmark execution

## Remaining local validation
1. Continue exhaustive authorized-mailbox review and correlate documents across threads, not filenames alone.
2. Add further cases only after source-level inspection, cross-document reconciliation and privacy transformation.
3. Obtain independent field-level adjudication before calling any fixture gold-labelled.
4. Extend source-hash/page/field provenance to every case and verify the manifest against actual fixtures.
5. Run public dataset experiments (FUNSD/DOCILE) with frozen splits and report field-level precision, recall, F1 and grounding separately.
6. Compare extraction and reconciliation baselines without allowing the model to resolve conflicts by guessing.

No real-shipment accuracy, gold-label, source-authenticity or regulatory-correctness claim is made. Original operational documents remain private.
