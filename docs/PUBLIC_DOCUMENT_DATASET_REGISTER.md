# Public document dataset register for EXIM research

**Audit date:** 2026-12-24  
**Purpose:** identify real, annotated document corpora that can support document extraction baselines while keeping their domain and licensing boundaries explicit.

## Executive finding

The best available public-access route identified in this review is **DocILE**: a research-access business-document benchmark with 6,680 annotated documents, 100,000 synthetic documents and nearly one million unlabeled documents. It supports invoice/order key-information localization and line-item extraction. It is not an EXIM customs corpus, does not establish cross-document shipment truth, and requires a dataset access request/token. The dataset page says access is for research purposes; commercial reuse must not be assumed.

No verified, openly downloadable and clearly reusable corpus of linked Indian Bills of Entry, Shipping Bills, commercial invoices, packing lists and Bills of Lading with field-level ground truth was identified in this review. Aggregate trade APIs are not a substitute for those records.

## Candidate datasets

| Dataset | Real data and labels | Access and terms | Appropriate use | Not appropriate for |
|---|---|---|---|---|
| **DocILE 2023** | 6,680 annotated business documents, 100,000 synthetic documents and nearly 1M unlabeled documents; 55 field types; key-information localization/extraction and line-item recognition; PDFs and precomputed OCR available | Access request/token required. The official page says research-purpose access; review the current dataset terms and privacy information before use. Do not assume commercial rights. | Primary real-business-document KIE baseline; invoice/order field extraction; layout generalization and zero-/few-shot layout splits | Customs-law truth, BoE/Shipping Bill validation, paired multi-document shipment consistency, commercial product use without permission |
| **FUNSD** | 199 real scanned forms; 31,485 words, 9,707 semantic entities and 5,304 relations; word-level OCR/layout/form annotations | Explicit non-commercial research and educational use only. Original images are part of RVL-CDIP; the licensee is responsible for any additional rights/clearances. | OCR/layout/form understanding research; stress testing noisy scans | Commercial EXIM product training; trade-specific field accuracy |
| **ICDAR 2019 SROIE** | 987 receipt images in a widely used extension, with company/date/address/total fields and text-region boxes/transcripts | The extension lists CC BY 4.0; check the exact release and original competition terms before redistributing original images or using another mirror. | Receipt/invoice-like extraction baseline and OCR stress test | Customs declarations, shipment truth, freight document evaluation |
| **CORD v1/v2** | 1,000 Indonesian receipt images per original release, with OCR word boxes/text and semantic parsing labels | Creators' repository and Hugging Face dataset cards state CC BY 4.0; retain attribution and pin the exact dataset revision. | Multilingual/post-OCR parsing baseline; layout and receipt field extraction | EXIM domain validation or customs-document truth |
| **DocVQA 2020 Task 1** | 12,000 document images and 50,000 manually annotated questions/answers; OCR transcriptions and word/line boxes | Download via RRC portal after login; the official page requires reading and accepting the portal's download terms. No blanket open license is asserted here. | Document question answering and evidence-grounded retrieval tests, after terms review | Redistribution without permission; shipment-specific cross-document verification |
| **OpenFreight / OpenNER** (model/toolkit, not a dataset) | Trade-document entity models for B/L, invoice, packing list and customs forms; publisher states model training uses synthetic data plus public KIE corpora/code lists | Code and model weights are described as Apache-2.0; audit each exact model card, dataset card, revision and training source before use. Model weights are not ground truth. | Candidate extraction baseline to benchmark against OCR/regex and DocILE-trained models | Treating its model outputs or synthetic training as independent real-document validation |

## Source links and citations

- DocILE project and access request: https://docile.rossum.ai/
- DocILE dataset tooling and download instructions: https://github.com/rossumai/docile
- DocILE benchmark paper: https://arxiv.org/abs/2302.05658
- FUNSD dataset: https://guillaumejaume.github.io/FUNSD/
- FUNSD license and terms: https://guillaumejaume.github.io/FUNSD/work/
- SROIE dataset extension: https://huggingface.co/datasets/jsdnrs/ICDAR2019-SROIE
- CORD creators' repository: https://github.com/clovaai/cord
- CORD v1: https://huggingface.co/datasets/naver-clova-ix/cord-v1
- DocVQA dataset and download terms: https://site.docvqa.org/datasets
- OpenNER source: https://github.com/flowx-ai/openner
- OpenFreight overview: https://research.flowx.ai/open/models/openfreight

## What these sources can establish

1. DocILE can support real business-document field extraction and line-item recognition, provided access terms are approved and the exact release/split is pinned.
2. FUNSD, SROIE and CORD can test OCR/layout/structured extraction on forms and receipts, but they are domain-shift benchmarks, not EXIM documents.
3. DocVQA can test document-grounded question answering, subject to RRC access terms.
4. OpenFreight/OpenNER can be evaluated as a model baseline, but the training corpus and each model's model card must be checked; model predictions are not independent labels.

## What these sources cannot establish

- Accuracy on Indian Bills of Entry or Shipping Bills.
- Whether an invoice and packing list refer to the same physical shipment.
- Whether a container number, seal, weight, RITC/HS code or consignee is factually correct in a particular operational case.
- Whether a human reviewer would make the same error as a retrieval or model verifier.
- Real operational error prevalence, workflow cost, customs compliance or deployment safety.

Those claims require linked, legally usable operational documents, independent adjudicated field labels and/or real operational event traces.

## EXIM-specific dataset construction plan

### Stage 1 — general KIE baselines
Use DocILE (after access approval) for real business-document extraction. Add SROIE/CORD/FUNSD only as separate domain-shift datasets; never pool them and label the mixture "EXIM."

### Stage 2 — operator-authorized trade-document sample
Obtain written authorization and a data-use boundary from the document owner. Ingest only a controlled sample of invoices, packing lists, Bills of Lading, Bills of Entry/Shipping Bills, weight slips and inspection records. Keep originals in a private, access-controlled location. Do not commit raw PDFs, extracted text, OCR output, filenames, business identifiers or secrets to this public repository.

### Stage 3 — de-identification and annotation
- Assign a keyed pseudonymous shipment/document identifier so related documents can be linked without exposing original identifiers.
- Preserve source hashes, page numbers, extraction method, source family and transformation version.
- Have two independent annotators label critical fields and evidence relationships; adjudicate disagreements.
- Report agreement per field family, not one aggregate kappa alone.
- Keep a sealed test set grouped by shipment, source/issuer and template family to prevent document leakage.

### Stage 4 — research evaluation
Compare OCR-only, rule-based, general KIE, trade-specialized extraction and evidence-gated retrieval/verifier pipelines. Measure field exact match, normalized match, localization, calibration, cross-document contradiction detection, unsupported action rate, abstention, review burden, latency and cost. Use confidence intervals and report failures by document type and source group.

## Current access blockers

- DocILE requires the user to request dataset access and obtain a download token. This repository does not contain that dataset.
- FUNSD is non-commercial research/education only.
- DocVQA requires portal login and terms review.
- Real EXIM document pairs require permissioned operator data. The connected Gmail mailbox available in the current session is not the business mailbox, so no father's operational PDFs have been ingested.
