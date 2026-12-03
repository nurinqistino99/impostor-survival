"""The cost report runs against a stand-in model here, so it costs nothing."""
from __future__ import annotations

import csv

import pytest

from app import hints, report
from app.config import Settings


@pytest.fixture
def fake_model(monkeypatch):
    calls = []

    def fake_post(url, payload, headers, timeout):
        calls.append(url)
        return {
            "choices": [{"message": {"content": "It travels far beyond the sky."}}],
            "usage": {"prompt_tokens": 80, "completion_tokens": 12},
        }

    monkeypatch.setattr(hints, "_post_json", fake_post)
    return calls


def settings(**over):
    values = dict(llm_api_key="test-key", llm_model="gpt-4o-mini",
                  openai_price_input_per_m=0.15, openai_price_output_per_m=0.60)
    values.update(over)
    return Settings(**values)


def test_one_game_makes_one_paid_call(fake_model):
    import random

    result = report.play_one(1, settings(), random.Random(7))
    assert result.calls == 1 and len(fake_model) == 1
    assert result.status == "won"
    assert (result.input_tokens, result.output_tokens) == (80, 12)
    assert result.cost_usd == pytest.approx((80 * 0.15 + 12 * 0.60) / 1_000_000)


def test_report_files(fake_model, tmp_path, monkeypatch):
    import random
    from datetime import datetime

    monkeypatch.setattr(report, "REPORTS_DIR", tmp_path)
    st = settings()
    results = [report.play_one(i, st, random.Random(i)) for i in range(1, 6)]
    md, csv_path = report.write_reports(results, st, datetime(2026, 12, 4, 9, 0))
    text = md.read_text()
    assert "## Latency" in text and "## Cost: one game" in text and "1,000 games" in text
    rows = list(csv.DictReader(csv_path.open()))
    assert len(rows) == 5 and rows[0]["calls"] == "1"


def test_missing_prices_say_na(fake_model, tmp_path, monkeypatch):
    import random
    from datetime import datetime

    monkeypatch.setattr(report, "REPORTS_DIR", tmp_path)
    st = settings(openai_price_input_per_m=0.0, openai_price_output_per_m=0.0)
    results = [report.play_one(1, st, random.Random(1))]
    md, _ = report.write_reports(results, st, datetime(2026, 12, 4))
    assert "n/a" in md.read_text()


def test_bad_key_falls_back_without_crashing(monkeypatch):
    import random
    import urllib.error

    def rejected(*a, **k):
        raise urllib.error.HTTPError("u", 401, "no", {}, None)

    monkeypatch.setattr(hints, "_post_json", rejected)
    result = report.play_one(1, settings(), random.Random(3))
    assert result.hint_source == "fixed" and result.failed_calls == 1 and result.status == "won"


def test_new_parameters_first_then_classic_retry(monkeypatch):
    import io
    import random
    import urllib.error

    payloads = []

    def picky(url, payload, headers, timeout):
        payloads.append(payload)
        if "max_tokens" not in payload:
            body = io.BytesIO(b'{"error": {"message": "Unsupported parameter: max_completion_tokens"}}')
            raise urllib.error.HTTPError(url, 400, "bad", {}, body)
        return {"choices": [{"message": {"content": "It hops across the outback."}}],
                "usage": {"prompt_tokens": 70, "completion_tokens": 9}}

    monkeypatch.setattr(hints, "_post_json", picky)
    result = report.play_one(1, settings(), random.Random(5))
    assert "max_completion_tokens" in payloads[0] and "max_tokens" in payloads[1]
    assert result.retries == 1 and result.hint_source in ("ai", "fixed") and result.failed_calls == 0


def test_error_reason_is_reported(monkeypatch, tmp_path):
    import io
    import random
    import urllib.error
    from datetime import datetime

    def broken(url, payload, headers, timeout):
        raise urllib.error.HTTPError(url, 404, "nf", {}, io.BytesIO(b'{"error": {"message": "The model does not exist"}}'))

    monkeypatch.setattr(hints, "_post_json", broken)
    monkeypatch.setattr(report, "REPORTS_DIR", tmp_path)
    result = report.play_one(1, settings(), random.Random(2))
    assert result.error == "HTTP 404: The model does not exist"
    md, _ = report.write_reports([result], settings(), datetime(2026, 12, 4))
    assert "## Errors" in md.read_text() and "The model does not exist" in md.read_text()
