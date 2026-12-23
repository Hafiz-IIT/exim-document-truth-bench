import json
import unittest
from email.message import Message
from urllib.error import HTTPError

from public_trade_context import (
    SourceSnapshot,
    _request_json,
    fetch_comtrade_preview,
    fetch_world_bank_indicator,
)


class FakeResponse:
    def __init__(self, payload):
        self.payload = json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self.payload


class PublicTradeContextTests(unittest.TestCase):
    def test_comtrade_snapshot_preserves_rows_and_hash(self):
        payload = {"count": 1, "elapsedTime": "0.1 secs", "data": [{"reporterCode": 356, "period": 2023, "primaryValue": 1000}]}
        def opener(request, timeout):
            self.assertIn("reporterCode=356", request.full_url)
            self.assertIn("flowCode=X", request.full_url)
            return FakeResponse(payload)
        result = fetch_comtrade_preview(reporter_code=356, period=2023, flow_code="X", opener=opener)
        self.assertEqual(result.records, payload["data"])
        self.assertEqual(len(result.sha256), 64)
        self.assertEqual(result.metadata["limit"], 500)

    def test_world_bank_snapshot_parses_indicator_records(self):
        payload = [{"page": 1, "pages": 1, "total": 1}, [{"country": {"id": "IND"}, "date": "2023", "value": 3.1}]]
        result = fetch_world_bank_indicator(indicator="LP.LPI.CUST.XQ", country="IN", opener=lambda *a, **k: FakeResponse(payload))
        self.assertEqual(result.records[0]["value"], 3.1)
        self.assertEqual(result.metadata["indicator"], "LP.LPI.CUST.XQ")

    def test_invalid_inputs_fail_before_network(self):
        with self.assertRaises(ValueError):
            fetch_comtrade_preview(reporter_code=0, period=2023, flow_code="X")
        with self.assertRaises(ValueError):
            fetch_comtrade_preview(reporter_code=356, period=2023, flow_code="Q")
        with self.assertRaises(ValueError):
            fetch_world_bank_indicator(indicator="", opener=lambda *a, **k: self.fail("network called"))

    def test_retry_on_rate_limit_and_respect_retry_after(self):
        calls = {"count": 0}
        delays = []
        headers = Message()
        headers["Retry-After"] = "2"
        def opener(*args, **kwargs):
            calls["count"] += 1
            if calls["count"] == 1:
                raise HTTPError("https://example.test", 429, "rate limit", headers, None)
            return FakeResponse({"ok": True})
        result = _request_json("https://example.test", opener=opener, sleeper=delays.append)
        self.assertEqual(result, {"ok": True})
        self.assertEqual(calls["count"], 2)
        self.assertEqual(len(delays), 1)
        self.assertGreaterEqual(delays[0], 2)

    def test_non_retryable_http_error_is_not_retried(self):
        calls = {"count": 0}
        def opener(*args, **kwargs):
            calls["count"] += 1
            raise HTTPError("https://example.test", 404, "not found", Message(), None)
        with self.assertRaises(HTTPError):
            _request_json("https://example.test", opener=opener, sleeper=lambda _: None)
        self.assertEqual(calls["count"], 1)


if __name__ == "__main__":
    unittest.main()
