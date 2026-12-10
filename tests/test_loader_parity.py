import logging
from datetime import datetime
from types import SimpleNamespace

import requests

import geocoding
from pdf import warn_future_dates


class Response:
    def __init__(self, status_code=200, data=None):
        self.status_code, self._data = status_code, data

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")

    def json(self):
        return self._data


def fake_get(responses, calls):
    def get(url, params, timeout):
        calls.append(url)
        item = responses.pop(0)
        if isinstance(item, Exception):
            raise item
        return item
    return get


def test_retries_transient_failures(monkeypatch):
    calls, slept = [], []
    ok = Response(data={"status": "OK", "results": [{"geometry": {"location": {"lat": 28.6, "lng": -81.2}}}]})
    monkeypatch.setattr(geocoding.requests, "get",
                        fake_get([requests.Timeout(), Response(503), ok], calls))
    assert geocoding.google_results("geocode/json", {}, sleep=slept.append)[0]["geometry"]["location"]["lat"] == 28.6
    assert len(calls) == 3 and slept == [2, 4]


def test_retries_unknown_error_then_gives_up(monkeypatch):
    calls, slept = [], []
    monkeypatch.setattr(geocoding.requests, "get",
                        fake_get([Response(data={"status": "UNKNOWN_ERROR"})] * 3, calls))
    assert geocoding.google_results("geocode/json", {}, sleep=slept.append) == []
    assert len(calls) == 3


def test_no_retry_on_request_denied(monkeypatch):
    calls = []
    monkeypatch.setattr(geocoding.requests, "get",
                        fake_get([Response(data={"status": "REQUEST_DENIED", "error_message": "bad key"})], calls))
    assert geocoding.google_results("geocode/json", {}, sleep=lambda s: None) == [] and len(calls) == 1


def test_future_date_warning(caplog):
    entry = SimpleNamespace(case_id="2026-1", reported=datetime(2926, 1, 1), occurred_start=datetime(2026, 1, 1),
                            occurred_end=datetime(2026, 1, 1))
    with caplog.at_level(logging.WARNING):
        warn_future_dates(entry, now=datetime(2026, 12, 10))
    assert "reported date in the future" in caplog.text and "start" not in caplog.text
