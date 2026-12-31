# EXIM Document Truth Bench

<p align="center">
  <strong>From Document Extraction to Document Truth</strong><br/>
  <sub>Synthetic benchmark for conflicts, missing evidence, stale authorization and correlated verification.</sub>
</p>

<p align="center">
  <a href="https://github.com/Hafiz-IIT/exim-document-truth-bench/actions"><img src="https://img.shields.io/github/actions/workflow/status/Hafiz-IIT/exim-document-truth-bench/ci.yml?label=CI" alt="CI"/></a>
  <img src="https://img.shields.io/badge/status-reproducible%20prototype-blue" alt="Prototype"/>
  <img src="https://img.shields.io/badge/domain-EXIM%20%2B%20AI-orange" alt="EXIM"/>
</p>

## Research question

**Can an AI system distinguish “the document was extracted correctly” from “the evidence supports the decision”?**

That distinction is central to high-stakes document automation.

## Benchmark pipeline

```
Invoice / Packing List / Declaration
              ↓
       Normalized fields
              ↓
  ┌───────────┼────────────┐
  mismatch   missing   stale/correlated
              ↓
       evidence analysis
              ↓
       ACT / VERIFY / ESCALATE
```

## Try it

```bash
python exim_document_truth_bench.py
python scenario_generator.py
python -m unittest discover -s tests -v
```

The reproducible scenario suite includes:

| Scenario | Expected behavior |
|---|---|
| consistent evidence | ACT |
| missing document | VERIFY |
| conflicting declaration | ESCALATE |
| correlated source pipeline | VERIFY |
| stale authorization | ESCALATE |

## Implemented

- synthetic trade-document records
- cross-document field consistency
- required-document checks
- stale authorization detection
- correlated-source analysis
- action validation
- deterministic benchmark scenarios
- CI

## Offline operational PDF probe

For authorized local documents, the optional OCR probe runs entirely on the machine where it is invoked; it does not upload source PDFs.

```bash
python -m pip install -r requirements-operational-probe.txt
# Install the Tesseract executable separately for your operating system.
python scripts/operational_pdf_probe.py invoice.pdf packing_list.pdf truck_receipt.pdf --output local-review.json
```

The output includes source SHA-256 hashes, page-level document classification, candidate fields with evidence snippets, OCR confidence, page references and cross-document comparisons. Tesseract orientation detection attempts to correct sideways scans and records the clockwise correction applied. OCR confidence is not field-level correctness; regex results remain candidates and require expert review. Do not commit raw customer documents or unredacted outputs.

## Relationship to the flagship research

This repository is a focused synthetic benchmark companion to [EXIM AI — Evidence-Gated Autonomy](https://github.com/Hafiz-IIT/EXIM-AI-Evidence-Gated-Autonomy). It preserves the document-truth scenario generator and its narrower regression cases. The flagship repository is the primary home for the broader research question, action-policy comparisons, provenance/attestation experiments, manuscript claim ledger and cross-experiment interpretation.

Treat this repository as a supporting benchmark component, not a separate production product or an independent claim of agent safety.

## Why EXIM?

The project comes from sustained exposure to export-import documentation and logistics workflows. The engineering contribution here is not a claim to automate customs law; it is a testable framework for **evidence quality before operational action**.

## Research boundary

Committed benchmark fixtures remain synthetic. In addition, 60 transformed, redacted real-source case fixtures (RWD-EXIM-002 through RWD-EXIM-061) spanning Nov 2021–Nov 2026 are registered under `data/real_world_validation/`, with a packet-level ingestion manifest, cross-document findings and regression tests. Together with RWD-EXIM-001 maintained in the flagship research repository, the intake register records 61 provisional case records across the two repositories. The source PDFs and customer identifiers remain private. These fixtures are provisional document-supported reviews—not independent gold labels, not an extraction-accuracy benchmark and not proof of regulatory compliance. They include both clean reconciliations and genuine document-integrity failures such as stale workbook tabs, conflicting LC references, incomplete presentation sets, unsigned certificates and authorization-ledger discrepancies. No claim of customs/regulatory approval, production deployment or real scanner integration.

Related work: [EXIM Copilot Core](https://github.com/Hafiz-IIT/exim-copilot-core) · [Secure Document RAG Agent](https://github.com/Hafiz-IIT/secure-doc-rag-agent) · [Cargo Scan Consistency Lab](https://github.com/Hafiz-IIT/cargo-scan-consistency-lab)


## Gold-label evaluation harness

Once an independent reviewer has adjudicated the field values, evaluate extraction output without mixing it with synthetic benchmark results:

```bash
python evaluate_field_extraction.py --gold gold_labels.json --predictions predictions.json --output evaluation.json
```

Both inputs are JSON arrays with `document_id`, `field_name` and `value`; prediction rows may also include `evidence_span` and `grounding_status` from the grounded extractor. The evaluator reports per-field and micro/macro exact and normalized precision/recall/F1, plus evidence-grounding coverage. It rejects predictions outside the gold-label scope. Numeric normalization is restricted to declared measurement/count fields; identifiers preserve leading zeros and punctuation.

**Do not interpret these metrics until the gold labels have been independently reviewed.** Grounding coverage is not semantic correctness, OCR correctness, source authenticity or confidence calibration.
