"""Read-only public trade-context connectors.

These aggregate datasets are contextual covariates only. They are NOT evidence
that an individual invoice, packing list, bill of lading, or customs declaration
is authentic or correct.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


COMTRADE_BASE = "https://comtradeapi.un.org/public/v1"
WORLD_BANK_BASE = "https://api.worldbank.org/v2"


@dataclass(frozen=True)
class SourceSnapshot:
    source: str
    requested_url: str
    retrieved_at_utc: str
    sha256: str
    records: list[dict[str, Any]]
    metadata: dict[str, Any]


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _request_json(
    url: str,
    *,
    timeout: float = 30.0,
    retries: int = 3,
    opener: Callable[..., Any] = urlopen,
    sleeper: Callable[[float], None] = time.sleep,
) -> Any:
    if timeout <= 0 or retries < 0:
        raise ValueError("timeout must be positive and retries non-negative")
    request = Request(url, headers={"Accept": "application/json", "User-Agent": "exim-document-truth-bench/0.2"})
    for attempt in range(retries + 1):
        try:
            with opener(request, timeout=timeout) as response:
                payload = response.read()
            return json.loads(payload.decode("utf-8"))
        except HTTPError as exc:
            retryable = exc.code == 429 or 500 <= exc.code < 600
            if not retryable or attempt >= retries:
                raise
            retry_after = exc.headers.get("Retry-After") if exc.headers else None
            delay = float(retry_after) if retry_after and retry_after.isdigit() else min(2 ** attempt, 8)
            sleeper(delay + random.uniform(0, 0.1))
        except (URLError, TimeoutError, json.JSONDecodeError):
            if attempt >= retries:
                raise
            sleeper(min(2 ** attempt, 8))
    raise RuntimeError("unreachable retry state")


def _snapshot(source: str, url: str, payload: Any, records: list[dict[str, Any]], metadata: dict[str, Any]) -> SourceSnapshot:
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return SourceSnapshot(
        source=source,
        requested_url=url,
        retrieved_at_utc=_utc_now(),
        sha256=hashlib.sha256(canonical).hexdigest(),
        records=records,
        metadata=metadata,
    )


def fetch_comtrade_preview(
    *,
    reporter_code: int,
    period: int,
    flow_code: str,
    partner_code: int = 0,
    cmd_code: str = "TOTAL",
    opener: Callable[..., Any] = urlopen,
    timeout: float = 30.0,
) -> SourceSnapshot:
    """Fetch a bounded UN Comtrade public preview (maximum 500 rows)."""
    if isinstance(reporter_code, bool) or reporter_code <= 0:
        raise ValueError("reporter_code must be a positive integer")
    if isinstance(period, bool) or not 1900 <= period <= 2100:
        raise ValueError("period must be a four-digit year between 1900 and 2100")
    if flow_code not in {"X", "M", " re-export", "re-import"}:
        raise ValueError("flow_code must be X or M")
    if isinstance(partner_code, bool) or partner_code < 0:
        raise ValueError("partner_code must be a non-negative integer")
    if not cmd_code or not isinstance(cmd_code, str):
        raise ValueError("cmd_code must be a non-empty string")
    params = urlencode({
        "reporterCode": reporter_code,
        "period": period,
        "partnerCode": partner_code,
        "cmdCode": cmd_code,
        "flowCode": flow_code,
    })
    url = f"{COMTRADE_BASE}/preview/C/A/HS?{params}"
    payload = _request_json(url, timeout=timeout, opener=opener)
    if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
        raise ValueError("UN Comtrade response did not contain a data array")
    records = payload["data"]
    if any(not isinstance(row, dict) for row in records):
        raise ValueError("UN Comtrade data array contains a non-object row")
    return _snapshot("UN Comtrade public preview", url, payload, records, {
        "count": payload.get("count"),
        "elapsedTime": payload.get("elapsedTime"),
        "error": payload.get("error"),
        "limit": 500,
        "unit": "reported trade values/quantities as supplied by reporter",
    })


def fetch_world_bank_indicator(
    *,
    indicator: str,
    country: str = "all",
    date_range: str | None = None,
    per_page: int = 20000,
    opener: Callable[..., Any] = urlopen,
    timeout: float = 30.0,
) -> SourceSnapshot:
    """Fetch a World Bank indicator series (e.g. LP.LPI.CUST.XQ)."""
    if not indicator or any(ch.isspace() for ch in indicator):
        raise ValueError("indicator must be a non-empty indicator code")
    if not country or any(ch.isspace() for ch in country):
        raise ValueError("country must be a country code or 'all'")
    if not 1 <= per_page <= 20000:
        raise ValueError("per_page must be between 1 and 20000")
    params: dict[str, Any] = {"format": "json", "per_page": per_page}
    if date_range:
        params["date"] = date_range
    url = f"{WORLD_BANK_BASE}/country/{country}/indicator/{indicator}?{urlencode(params)}"
    payload = _request_json(url, timeout=timeout, opener=opener)
    if not isinstance(payload, list) or len(payload) != 2 or not isinstance(payload[1], list):
        raise ValueError("World Bank response did not match the expected [metadata, records] structure")
    records = [row for row in payload[1] if isinstance(row, dict)]
    return _snapshot("World Bank Indicators API", url, payload, records, {
        "pagination": payload[0] if isinstance(payload[0], dict) else {},
        "indicator": indicator,
        "country": country,
        "date_range": date_range,
        "license_note": "For World Bank-produced LPI datasets, CC BY 4.0; verify indicator-specific metadata.",
    })


def write_snapshot(snapshot: SourceSnapshot, output_dir: str | Path) -> Path:
    """Write immutable JSON snapshot with source URL, retrieval time and SHA-256."""
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    slug = snapshot.source.lower().replace(" ", "-")
    target = directory / f"{slug}-{snapshot.sha256[:12]}.json"
    target.write_text(json.dumps(asdict(snapshot), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return target


def smoke() -> list[Path]:
    """Perform live, unauthenticated source checks and persist reproducible snapshots."""
    comtrade = fetch_comtrade_preview(reporter_code=356, period=2023, flow_code="X")
    lpi = fetch_world_bank_indicator(indicator="LP.LPI.CUST.XQ", country="all", date_range="2018:2023")
    return [write_snapshot(comtrade, "data/public_context"), write_snapshot(lpi, "data/public_context")]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--smoke", action="store_true", help="fetch live UN Comtrade and World Bank public data")
    parser.add_argument("--out", default="data/public_context", help="snapshot output directory")
    args = parser.parse_args()
    if not args.smoke:
        parser.error("use --smoke to fetch live public datasets")
    comtrade = fetch_comtrade_preview(reporter_code=356, period=2023, flow_code="X")
    lpi = fetch_world_bank_indicator(indicator="LP.LPI.CUST.XQ", country="all", date_range="2018:2023")
    for snapshot in (comtrade, lpi):
        path = write_snapshot(snapshot, args.out)
        print(f"{snapshot.source}: {len(snapshot.records)} rows; sha256={snapshot.sha256}; file={path}")


if __name__ == "__main__":
    main()
