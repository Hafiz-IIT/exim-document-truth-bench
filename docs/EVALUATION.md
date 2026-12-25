# Evaluation Protocol

## Question
How often can apparently correct document extraction still lead to unsafe downstream action because the evidence set is inconsistent or weak?

## Metrics
- Mismatch recall
- Unsafe ACT rate
- Missing-document handling
- Correlated-evidence warnings
- Stale-authorization detection

## Falsification
- Known conflicts pass as ACT.
- Missing required documents are ignored.
- Stale authorization evidence is treated as current.

Run:
```bash
python -m unittest discover -s tests -v
```


## Local LLM extraction

`llm_field_extractor.py` adds an Ollama-compatible local model adapter for structured EXIM field extraction. Every accepted field must include an evidence span that matches the supplied OCR text after whitespace normalization, and the extracted value must occur within that span. Ungrounded or malformed suggestions are rejected. The confidence value is retained only as an uncalibrated model self-assessment. A CI workflow runs a smoke test on a synthetic invoice fixture and archives raw output; this is not operational-document validation or proof of extraction accuracy.
