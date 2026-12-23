# Public trade-context data connectors

**Scope:** this integration retrieves two live, official, aggregate datasets and stores immutable, hash-addressed snapshots with source URLs and retrieval timestamps. These data are contextual covariates for sampling and logistics context. They do **not** establish the authenticity, correctness, or legal validity of any individual invoice, packing list, bill of lading, bill of entry, shipping bill, or customs declaration.

## Sources implemented

### 1. UN Comtrade public preview API

- Endpoint: `https://comtradeapi.un.org/public/v1/preview/C/A/HS`
- Example request parameters: India reporter (`356`), annual period (`2023`), world partner (`0`), total commodity (`TOTAL`), exports (`X`).
- Access: no API key for the public preview; response limited to 500 rows. Higher-volume endpoints require a subscription key and may be tier-limited.
- Returned dimensions/fields include reporter, partner, period, flow, commodity classification/code, trade value and quantity fields as supplied by the API.
- Cadence: country-reported trade data are released/revised on the UN Comtrade release schedule; use release/metadata endpoints rather than assuming all countries update together.
- Terms: follow UN Comtrade's published terms and attribution requirements for the selected data product. Do not redistribute raw data without checking the current terms.
- Documentation: https://comtrade.un.org/en/api-docs
- Database: https://comtrade.un.org/en/

### 2. World Bank Indicators API — Logistics Performance Index

- Endpoint: `https://api.worldbank.org/v2/country/{country}/indicator/{indicator}?format=json`
- Implemented indicator: `LP.LPI.CUST.XQ` (customs component); callers can query other LPI indicators such as `LP.LPI.OVRL.XQ`, `LP.LPI.INFR.XQ`, `LP.LPI.ITRN.XQ`, `LP.LPI.LOGS.XQ`, `LP.LPI.TRAC.XQ`, and `LP.LPI.TIME.XQ` where available.
- Granularity: country-level indicator observations, not shipment-level operational records.
- Access: public API, no key required; pagination is explicit in the response.
- License: World Bank-produced LPI dataset is listed as CC BY 4.0; retain attribution and verify indicator-specific metadata.
- Cadence: LPI datasets are periodic/biennial or methodology-dependent, not real-time tracking feeds.
- Documentation: https://api.worldbank.org/
- Dataset metadata: https://datacatalog.worldbank.org/infrastructure-data/search/dataset/0038649/logistics-performance-index
- Data360: https://data360.worldbank.org/en/dataset/WB_LPI

## Engineering behaviour

- Standard-library HTTP client; no API key or paid service needed for the implemented public endpoints.
- Explicit request timeout, bounded retries for 429/5xx and transient URL/timeout failures, exponential backoff, and support for `Retry-After`.
- Schema checks reject unexpected response envelopes instead of silently returning empty data.
- Each snapshot records exact request URL, UTC retrieval timestamp, SHA-256 of canonicalized source payload, normalized record array, and source metadata.
- Snapshots are content-addressed by source and hash; repeated identical source payloads do not overwrite prior snapshots.
- Tests use deterministic fake responses and exercise parsing, validation, hashing, and retry behaviour.
- Live smoke workflow runs separately from deterministic CI because public APIs can be temporarily unavailable or rate-limited.

## Run

```bash
python -m unittest discover -s tests -v
python public_trade_context.py --smoke
```

The smoke command fetches India's 2023 annual exports preview and World Bank customs-LPI observations, then writes snapshots under `data/public_context/`.

## Explicit research boundary

These sources are useful for:
- trade-flow context and country/product sampling frames;
- aggregate logistics/customs covariates;
- data-ingestion, provenance, reproducibility and API-resilience engineering.

They are not suitable for:
- field-level OCR accuracy or document-layout evaluation;
- cross-document matching of real shipment files;
- validating a customs declaration against its invoice or packing list;
- estimating operational document error rates or human-review error correlation.

For those outcomes, the project needs a legally usable document corpus with linked ground-truth fields, or a permissioned, de-identified sample from a real operator under a documented data-use agreement. No private business documents are included in this integration.
