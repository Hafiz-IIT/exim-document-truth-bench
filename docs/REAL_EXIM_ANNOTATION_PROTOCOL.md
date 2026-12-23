# Real EXIM document annotation and evaluation protocol

**Purpose:** define a defensible protocol for building a real, permissioned document benchmark. This protocol is not evidence that a real corpus has already been collected or annotated.

## 1. Unit of analysis

Use two linked levels:

- **Document instance:** one invoice, packing list, bill of lading/air waybill, Bill of Entry, Shipping Bill, weighment slip, inspection report, delivery proof or related record.
- **Shipment case:** a pseudonymous case linking documents that are known to belong to the same operational shipment.

Do not infer that two documents belong to the same shipment merely because their fields agree. Shipment linkage must come from a trusted source record or an independently adjudicated relationship.

## 2. Minimum field schema

| Field family | Examples | Annotation notes |
|---|---|---|
| Case and document identity | pseudonymous case ID, document ID, document type, page count, issue date | Preserve original file SHA-256 privately; publish only pseudonymous IDs |
| Parties | exporter/shipper, importer/consignee, notify party, broker/CNF | Names and addresses are sensitive; do not publish raw text |
| Transport identifiers | container number, seal number, vehicle/truck number, vessel/voyage, BL/AWB number | Record exact text, normalized form, source page and bounding box |
| Goods | goods description, package count, marks/numbers, HS/RITC code | Preserve uncertainty; do not treat a model prediction as the legal classification |
| Quantity and weight | gross weight, net weight, unit, volume, quantity | Normalize units but retain original text and conversion provenance |
| Commercial values | unit price, line value, invoice total, currency, freight/insurance | Keep values private unless explicitly authorized for release |
| Route and timing | country of origin, port of loading/discharge, destination, shipment/arrival dates | Record source and date precision |
| Evidence relationships | supports, contradicts, duplicates, derived-from, missing-from | Every relationship needs annotator rationale and source references |

## 3. Ground-truth hierarchy

Ground truth must be field-specific and source-specific. Examples:

- A signed/issued source document can establish what that document states; it does not automatically prove the statement is physically true.
- An authoritative government record may establish a declaration/assessment status; it does not automatically validate every invoice or cargo observation.
- A physical weighment or inspection record can support observed weight/condition within its own calibration and chain-of-custody limits.
- Cross-document agreement is corroboration only when the sources are genuinely independent; copied values do not become independent evidence.
- A model output, OCR transcription, RAG answer or synthetic fixture is never ground truth.

Record both the **documented value** and the **adjudicated operational value**, with an explicit reason when they differ.

## 4. Annotation procedure

1. Freeze a dataset version, access terms, source inventory and sampling frame before annotation.
2. Assign a random pseudonymous case ID and document ID. Keep the re-identification map encrypted and access-controlled outside the public repository.
3. Two annotators independently label each sampled document without seeing model predictions or each other's labels.
4. Annotators record exact text, normalized value, page, bounding box, confidence, ambiguity reason and provenance.
5. A third adjudicator resolves disagreements using the source hierarchy and records the decision rationale.
6. Separate transcription disagreement, normalization disagreement, document-linkage disagreement and factual disagreement. Do not collapse them into one error label.
7. Report agreement by field family and document type. Use Cohen's kappa for two annotators where assumptions fit, Krippendorff's alpha for missing/multiple raters or non-binary labels, and raw agreement plus confidence intervals. A single aggregate kappa can conceal rare-field failures.
8. Preserve the initial independent labels and adjudication history; never overwrite disagreements with only the final answer.

## 5. Dataset splits and leakage controls

- Split by **shipment case**, never by individual page or document.
- Keep all documents from a shipment in exactly one split.
- Add held-out issuer/template families and a temporal holdout where sample size permits.
- Keep near-duplicate templates, repeated scans and revised versions in the same split.
- Deduplicate by file hash, normalized text fingerprint and visual/template similarity; log each exclusion.
- Do not expose sealed test labels, adjudication notes or re-identification maps to model developers.
- Pin document IDs, source hashes, code version, extraction version and split manifest.

## 6. Evaluation tracks

### Track A — extraction
- character/word error rate for OCR;
- exact and normalized field match;
- field-level precision, recall and F1;
- bounding-box localization where applicable;
- calibration and selective risk versus coverage;
- breakdown by document type, scan quality, language, field rarity and issuer/template.

### Track B — cross-document consistency
- contradiction detection precision/recall;
- false conflict rate;
- missed contradiction rate;
- duplicate-source/dependence detection;
- correct missing-evidence and stale-evidence decisions;
- provenance completeness and traceability.

### Track C — evidence-gated action
- unsafe action rate;
- unnecessary escalation and abstention;
- reviewer workload and queue delay;
- evidence-request rate;
- decision reversals after adjudication;
- latency and per-case compute/API cost.

A correct extraction score does not establish factual correctness or safe action.

## 7. Correlated-failure hypothesis

Primary research hypothesis:

> On linked real shipment cases, retrieval failure, automated verifier failure and human-review failure are not independent; the observed joint failure rate is materially different from the product of their marginal failure rates under a pre-registered independence baseline.

Define each failure event before collecting labels. Report:
- marginal failure rates for retrieval, verifier and reviewer;
- observed pairwise and three-way joint rates;
- independence-baseline rates and risk ratios;
- confidence intervals bootstrapped at shipment-case level;
- stratification by document type, source family and ambiguity;
- sensitivity to alternative failure definitions and excluded cases.

Use an independent reviewer blinded to the system's decision. A reviewer who sees the model's rationale or proposed action is not an independent human-error measurement.

Do not interpret a non-zero joint rate alone as evidence of correlation; compare it with the independence baseline and uncertainty. Pre-register the primary endpoint and analysis before opening the sealed test split.

## 8. Privacy, security and lawful use

- Obtain written authorization from the data owner and document permitted research, processing, retention and publication uses.
- Keep raw PDFs, original filenames, email headers, business identifiers, extracted text and re-identification maps in an encrypted private environment.
- Never commit raw documents or extracted operational content to this public repository.
- Apply keyed pseudonymization consistently across linked documents; keep the key outside code and version control.
- Pattern-based redaction is incomplete. Human privacy review is mandatory before external annotation, sharing or publication.
- Review third-party confidentiality, customer/employee personal data, customs/banking information, contractual restrictions and applicable law with the responsible organization/legal reviewer.
- Record access logs, retention/deletion dates, incident response and who can export data.

## 9. Current implementation boundary

The PDF ingestion module in secure-doc-rag-agent can extract embedded PDF text, invoke local Tesseract OCR, retain page-level provenance, hash the source file and pseudonymize selected structured identifiers. Its tests use generated fixtures. It does not automatically identify all PII, authenticate a source document, create authoritative labels or validate a real shipment.

The public-context APIs in this benchmark repository provide aggregate trade/logistics covariates only. They cannot replace document-level ground truth.

## 10. Release gate

A real-data evaluation is not ready to publish until all of the following exist:

- approved data-use terms and a documented source inventory;
- frozen and hashed dataset manifest;
- independent double annotation and adjudication records;
- leakage-safe shipment-level splits;
- reproducible baseline and ablation runs;
- uncertainty intervals and failure analysis;
- privacy review and a release decision for every artifact;
- explicit limitations separating public aggregate context, generic document benchmarks and real EXIM operational evidence.
