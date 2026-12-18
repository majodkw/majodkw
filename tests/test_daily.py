import json
from datetime import date, datetime, timezone

import pytest
from svgcheck import NS, assert_no_external_refs, assert_text_inside, root, title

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
    root(svg)
    assert "a&amp;b &lt;tea&gt;" in svg
    assert svg.startswith("<svg") and 'width="810"' in svg and 'height="222"' in svg
    assert "prefers-reduced-motion: reduce" in svg
    assert title(svg).startswith("TODAY")
    assert_no_external_refs(svg)


def _underline_x(svg):
    marks = [r for r in root(svg).iter(f"{NS}rect") if r.get("fill") == "#FFD166"]
    assert len(marks) == 1
    return int(marks[0].get("x"))


def test_bloom_underline_follows_stage():
    xs = [_underline_x(render_daily(date(2026, 12, 18), n)) for n in (0, 3, 10, 20)]
    assert xs == sorted(xs) and len(set(xs)) == 4


def test_render_real_data_mentions_tea_bloom_and_commits():
    d = date(2026, 12, 18)
    teas = json.load(open("data/teas.json", encoding="utf-8"))
    tea, _ = pick_daily(d, teas, json.load(open("data/quotes.json", encoding="utf-8")))
    t = title(render_daily(d, 20))
    assert tea in t and "bloom" in t and "20 contributions this week" in t


def test_long_tea_and_quote_stay_inside(monkeypatch):
    import garden.daily as daily

    long_quote = "slow growth is still growth and every leaf counts more than you think ok"
    monkeypatch.setattr(
        daily, "_load",
        lambda name: ["genmaicha with a very long name indeed"] if name == "teas.json" else [long_quote + " x" * 9],
    )
    assert_text_inside(render_daily(date(2026, 12, 18), 1), right=267, bottom=71)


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


def test_aria_label_reads_naturally_and_says_contributions():
    labels = {n: title(render_daily(date(2026, 12, 18), n)) for n in (0, 3, 10, 20)}
    assert "bloom bloom" not in labels[20] and "bloom stage full bloom" in labels[20]
    for n, stage in ((0, "sprout"), (3, "bud"), (10, "tulip"), (20, "full bloom")):
        assert f"({n} contributions this week)" in labels[n]
        assert stage in labels[n]
    assert "commits" not in labels[20]


def test_big_contrib_count_stays_inside():
    assert_text_inside(render_daily(date(2026, 12, 18), 99999), right=267, bottom=71)
