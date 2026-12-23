# Document benchmark experiments: FUNSD and DocILE

## Scope

This work separates generic document-understanding experiments from EXIM-specific claims. FUNSD is an English noisy-scanned-form benchmark; DocILE is a semi-structured business-document KILE/LIR benchmark. Neither is an Indian customs dataset. Results on either dataset must not be presented as EXIM shipment validation.

## Dataset access

### FUNSD

- Official dataset: https://guillaumejaume.github.io/FUNSD/
- Official license and terms: https://guillaumejaume.github.io/FUNSD/work/
- 199 annotated forms, 31,485 words, 9,707 semantic entities and 5,304 relations.
- The original terms restrict use to non-commercial research and educational purposes. The images originate from RVL-CDIP; the licensee is responsible for determining any additional rights and clearances.
- Read and accept the terms yourself before downloading. Run `FUNSD_TERMS_ACCEPTED=YES bash scripts/download_funsd.sh` only after acceptance.

### DocILE

- Official benchmark and research-access request: https://docile.rossum.ai/
- Official code and downloader: https://github.com/rossumai/docile
- 6,680 annotated real business documents, 100,000 synthetic documents and nearly one million unlabeled documents.
- A dataset access token is required. Request research access from the official page, then set `DOCILE_TOKEN` in the environment and run `bash scripts/download_docile.sh`.
- The official page describes research-purpose access. Check the current agreement before any commercial use, sharing or redistribution.

## Implemented reproducible baseline

`document_dataset_benchmark.py` evaluates Tesseract OCR on FUNSD using its official word-level text and bounding-box annotations.

Metrics:
- macro-average word precision and recall after case/punctuation normalization;
- character error rate and word error rate;
- mean IoU for exact normalized token matches;
- fraction of exact-token box matches with IoU at least 0.5.

The localization metric is conditional on exact token matches; it is not full detection mAP. This prevents a deceptively high localization score from being reported when text recognition fails.

Example:
```bash
python -m pip install -r requirements-document-benchmark.txt
FUNSD_TERMS_ACCEPTED=YES bash scripts/download_funsd.sh
python document_dataset_benchmark.py --dataset-root data/private/funsd --split test --output artifacts/funsd_tesseract_test.json
```

Run the test split as the held-out baseline only once. Use the training split for development. Do not tune repeatedly on the test set.

## DocILE experiment plan

After access is granted:
1. Pin the exact dataset release and record the access agreement/version.
2. Use the official `docile-benchmark` package and official evaluation implementation.
3. Reproduce the published baseline before proposing a new model.
4. Compare OCR-only, rules, and at least one layout-aware KILE/LIR baseline.
5. Keep the official validation/test split untouched; record model checkpoints and inference configuration.
6. Report KILE and LIR with the official metrics, per-field/document breakdowns and confidence intervals.
7. Do not train on the test set or redistribute the dataset.

## Engineering quality gates

- Dataset files, OCR output and result artifacts stay under ignored `data/private/` and `artifacts/` paths.
- Dataset download tokens are environment secrets and never logged.
- Every result records dataset/split, engine, language and metric definitions.
- A run without the dataset or Tesseract fails with an actionable error; it does not silently substitute synthetic examples.
- No benchmark score is claimed until a real dataset run produces a retained, inspectable report.

## Current evidence boundary

The repository contains the adapter, metric implementation, access scripts and test fixtures. It does not yet contain the FUNSD or DocILE datasets, and no real-dataset metric is claimed in this commit. FUNSD download requires explicit acceptance of its terms; DocILE download requires an approved token.

## DocILE OCR field-text coverage diagnostic

`docile_ocr_coverage.py` loads the official DocILE split through the official `docile-benchmark` package and checks whether each annotated KILE field's normalized text is present in the precomputed OCR text on the same page.

```bash
python -m pip install -r requirements-docile.txt
python docile_ocr_coverage.py --dataset-root data/private/docile --split val --limit 100
```

This is an OCR text-availability diagnostic only. It does **not** measure KILE extraction accuracy, field localization AP, line-item recognition or operational truth. Use the official DocILE evaluation implementation for model/leaderboard comparisons. Start with a bounded validation sample, then reproduce the complete official split once the environment and compute budget are understood.
