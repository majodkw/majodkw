import json
from datetime import date, datetime, timezone

import pytest

from garden.daily import bloom_stage, pick_daily, render_daily, today_in_asuncion

TEAS = ["matcha", "genmaicha", "sencha", "hojicha"]
QUOTES = ["a", "b", "c"]


def test_same_date_same_pick():
    d = date(2026, 12, 18)
    assert pick_daily(d, TEAS, QUOTES) == pick_daily(d, TEAS, QUOTES)


def test_consecutive_dates_differ_in_tea():
    d = date(2026, 12, 18)
    for i in range(20):
        a = pick_daily(date.fromordinal(d.toordinal() + i), TEAS, QUOTES)[0]
        b = pick_daily(date.fromordinal(d.toordinal() + i + 1), TEAS, QUOTES)[0]
        assert a != b


@pytest.mark.parametrize("n,stage", [(0, 0), (1, 1), (4, 1), (5, 2), (14, 2), (15, 3), (200, 3)])
def test_bloom_stage(n, stage):
    assert bloom_stage(n) == stage


def test_render_contains_escaped_tea(monkeypatch):
    import garden.daily as daily

    monkeypatch.setattr(daily, "_load", lambda name: ["a&b <tea>"])
    svg = render_daily(date(2026, 12, 18), 3)
    assert "a&amp;b &lt;tea&gt;" in svg
    assert svg.startswith("<svg") and 'width="760"' in svg and 'height="140"' in svg
    assert "prefers-reduced-motion" in svg


def test_render_real_data_and_stage_emoji():
    svg = render_daily(date(2026, 12, 18), 20)
    assert "🌺" in svg and "today in the garden" in svg


def test_data_files():
    teas = json.load(open("data/teas.json", encoding="utf-8"))
    quotes = json.load(open("data/quotes.json", encoding="utf-8"))
    assert {"matcha", "genmaicha"} <= set(teas)
    assert len(teas) >= 28 and len(set(teas)) == len(teas)
    assert len(quotes) >= 28 and all(len(q) <= 90 for q in quotes)
    assert len(set(quotes)) == len(quotes)


def test_asuncion_dec31_still_dec31():
    now = datetime(2027, 1, 1, 2, 30, tzinfo=timezone.utc)  # 23:30 in Asunción (UTC-3)
    assert today_in_asuncion(now) == date(2026, 12, 31)


def test_today_default_returns_date():
    assert isinstance(today_in_asuncion(), date)
