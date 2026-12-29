# Status

## Implemented
- deterministic synthetic cross-document truth benchmark
- OCR-based operational PDF probe with source hashes, page references and candidate evidence snippets
- local LLM-assisted extraction with field-labelled OCR-span grounding
- adversarial extraction regression tests
- provenance-preserving cross-document reconciliation with MISSING / SINGLE_SOURCE / AGREEMENT / CONFLICT states
- source SHA-256 and page validation
- field-level gold-label evaluator for exact and normalized precision/recall/F1, plus grounding coverage
- public trade-context adapters with retry/error tests
- 26 redacted/transformed operational case fixtures (RWD-EXIM-002–027), with packet-level manifest and per-case regression tests
- tests + CI

## Current evidence
- Synthetic unit and scenario tests are executable in CI.
- One local Qwen smoke on a synthetic invoice fixture returned nine candidates; all nine passed field-labelled OCR grounding. This is not an extraction-accuracy estimate.
- A separate private 2025 shipment packet has been inspected locally, but it is not a gold-labelled benchmark and no real-shipment accuracy metric is claimed.

## Not claimed
- independently adjudicated real-shipment field precision/recall
- calibrated model confidence
- source authenticity or authenticated document lineage
- customs/regulatory correctness
- production OCR or customs integration

## Boundary
Grounding to OCR text is not proof that OCR is correct. Reconciliation never chooses a winner for conflicting values. The field-level evaluator must only be run against independently reviewed gold labels. Keep original operational documents and unredacted outputs private.
