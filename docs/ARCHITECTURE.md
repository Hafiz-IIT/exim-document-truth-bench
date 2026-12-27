# Architecture

## Flow

Trade documents → OCR text → grounded field candidates → provenance-preserving reconciliation → missing/stale/correlated evidence analysis → human adjudication or policy decision.

## Implemented extraction boundary

`llm_field_extractor.py` accepts model suggestions only when the proposed value is grounded in a field-labelled OCR line or a verbatim OCR evidence span. A grounded extraction is still only a candidate: it is not proof that the document is authentic, current, authoritative, or consistent with other documents.

## Implemented reconciliation boundary

`reconcile_candidates.py` groups grounded candidates by field and emits one of four statuses:

- `MISSING`: no candidate was supplied for the requested field.
- `SINGLE_SOURCE`: candidates exist, but only one distinct document supports them.
- `AGREEMENT`: multiple distinct documents support canonically equivalent values.
- `CONFLICT`: distinct values occur, including conflicting values within one document.

The reconciler never selects a winner. It preserves every candidate's document ID, type, source hash, page, evidence ID, evidence span, and grounding status. Numeric normalization is limited to the declared measurement/count fields; identifiers are compared as case-insensitive strings after whitespace normalization. Human or separately validated authority rules must adjudicate conflicts.

Example:

```python
from reconcile_candidates import reconcile_candidates

results = reconcile_candidates(
    grounded_candidates,
    expected_fields=("invoice_number", "lc_number", "net_weight_kg"),
)
```

## Invariants

1. Cross-document conflicts must be surfaced, never silently resolved.
2. Missing required evidence cannot be treated as complete.
3. Shared-source correlation must reduce confidence in apparent agreement.
4. Extraction confidence is not calibrated truth probability.
5. Grounding to OCR text does not establish source authenticity or OCR correctness.
6. Reconciliation preserves provenance and does not authorize a business action.

## Boundary

Adapters for OCR, government systems, sensors, databases or LLMs must preserve provenance and explicit failure states. The current reconciler is deterministic software with unit tests; it is not yet a validated production pipeline and has not been measured on an independently gold-labelled real shipment corpus.


## Gold-label evaluation

`evaluate_field_extraction.py` compares field-level predictions with independently adjudicated labels. It reports exact and field-specific normalized metrics, with grounding coverage kept separate from correctness. It rejects duplicate document/field keys and predictions outside the gold scope. This evaluator is infrastructure only; it does not create gold labels or validate a shipment.
