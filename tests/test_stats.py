import json
import urllib.error
from datetime import date
from pathlib import Path
from xml.etree import ElementTree

import pytest
from svgcheck import NS, assert_no_external_refs, assert_text_inside, root, title

from garden import github_data, http
from garden.github_data import calendar_from_graphql, languages_from_graphql
from garden.pixel import text
from garden.stats import (
    LEFT,
    TEXT,
    commits_last_7d,
    current_streak,
    longest_streak,
    render_languages,
    render_streak,
    top_languages,
)

FIX = Path(__file__).parent / "fixtures"


def load(name):
    return json.loads((FIX / name).read_text())


@pytest.fixture
def days():
    return calendar_from_graphql(load("calendar.json"))


def test_calendar_parsed_sorted(days):
    assert len(days) == 21
    assert days == sorted(days)
    assert days[0] == (date(2026, 11, 29), 0)


def test_graphql_errors_raise():
    with pytest.raises(RuntimeError):
        calendar_from_graphql({"errors": [{"message": "bad"}]})
    with pytest.raises(RuntimeError):
        languages_from_graphql({"errors": [{"message": "bad"}]})


def test_zero_today_keeps_streak(days):
    assert current_streak(days, date(2026, 12, 18)) == 4


def test_nonzero_today_counts(days):
    assert current_streak(days, date(2026, 12, 17)) == 4


def test_gap_resets(days):
    assert current_streak(days, date(2026, 12, 19)) == 0
    assert current_streak(days, date(2026, 12, 11)) == 0


def test_today_missing(days):
    assert current_streak(days, date(2026, 12, 19)) == 0
    assert current_streak([], date(2026, 12, 18)) == 0


def test_longest_streak(days):
    assert longest_streak(days) == 6
    assert longest_streak([]) == 0


def test_commits_last_7d(days):
    # Dec 12..18 inclusive: 1 + 0 + 2 + 5 + 1 + 3 + 0
    assert commits_last_7d(days, date(2026, 12, 18)) == 12


def test_forks_excluded():
    langs = languages_from_graphql(load("repos.json"))
    assert "Rust" not in langs
    assert langs == {"Python": 9000, "HTML": 500, "TypeScript": 1500, "C++": 800}


def test_top_languages_sum_and_order():
    langs = languages_from_graphql(load("repos.json"))
    for n in (2, 3, 5):
        top = top_languages(langs, n)
        assert len(top) == min(n, len(langs))
        assert abs(sum(p for _, p in top) - 100) <= 0.1
        pcts = [p for _, p in top]
        assert pcts == sorted(pcts, reverse=True)
    assert top_languages(langs, 2)[0][0] == "Python"
    assert top_languages({}) == []


def test_render_streak():
    svg = render_streak(7, 12, 345)
    ElementTree.fromstring(svg)
    t = title(svg)
    for part in ("DAY 7", "best: 12", "past year: 345"):
        assert part in t
    assert 'width="390"' in svg and 'height="222"' in svg
    assert_text_inside(svg, right=127, bottom=71)
    assert_no_external_refs(svg)


def test_render_streak_big_numbers_stay_inside():
    for args in ((1234, 1234, 123456), (0, 0, 0), (99999, 5, 1)):
        assert_text_inside(render_streak(*args), right=127, bottom=71)


def test_caterpillar_walks_towards_best():
    def cat_x(current, longest):
        svg = render_streak(current, longest, 100)
        return min(int(r.get("x")) for r in root(svg).iter(f"{NS}rect")
                   if r.get("fill") == "#E5243B" and 30 <= int(r.get("y")) < 60)

    assert cat_x(0, 10) < cat_x(5, 10) < cat_x(10, 10) == cat_x(20, 10)


def test_render_languages_escapes():
    svg = render_languages([("C++", 60.0), ("Jupyter & Co", 40.0)])
    ElementTree.fromstring(svg)
    assert "Jupyter &amp; Co 40%" in svg
    assert "C++ 60%" in title(svg)
    assert title(svg).startswith("LANG XP")
    assert 'width="390"' in svg and 'height="222"' in svg


def test_render_languages_long_names_and_five_rows_stay_inside():
    langs = [("Jupyter Notebook Extended", 35.0), ("TypeScript", 25.0), ("Python", 20.0),
             ("C++", 15.0), ("Dockerfile", 5.0)]
    assert_text_inside(render_languages(langs), right=127, bottom=71)
    assert_text_inside(render_languages([("日本語のとても長い言語名", 100.0)]), right=127, bottom=71)


def test_render_languages_shows_typescript_and_javascript_in_full():
    svg = render_languages([("TypeScript", 50.0), ("JavaScript", 50.0)])
    # names are bitmap rects: the full, untruncated name must be drawn at its row
    for i, name in enumerate(("TypeScript", "JavaScript")):
        assert text(name, LEFT, 20 + i * 10, TEXT) in svg
    assert_text_inside(svg, right=127, bottom=71)


def test_render_languages_empty():
    svg = render_languages([])
    ElementTree.fromstring(svg)
    assert "planting seeds" in title(svg)
    assert 'height="222"' in svg


def test_fetch_calendar_and_languages(monkeypatch):
    seen = []

    def fake(url, **kw):
        seen.append((url, kw))
        body = json.loads(kw["data"])
        assert "query" in body
        return load("calendar.json") if "contributionCalendar" in body["query"] else load("repos.json")

    monkeypatch.setattr(github_data, "request_json", fake)
    assert len(github_data.fetch_calendar("me", "tok")) == 21
    assert github_data.fetch_public_languages("me", "tok")["Python"] == 9000
    url, kw = seen[0]
    assert url == "https://api.github.com/graphql"
    assert kw["method"] == "POST"
    assert kw["headers"]["Authorization"] == "bearer tok"


class FakeResp:
    def __init__(self, data):
        self.data = data

    def read(self):
        return self.data

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_http_request_json(monkeypatch):
    captured = {}

    def fake(req, timeout):
        captured["req"], captured["timeout"] = req, timeout
        return FakeResp(b'{"ok": 1}')

    monkeypatch.setattr(http.urllib.request, "urlopen", fake)
    out = http.request_json("https://x.test/a", method="POST", headers={"A": "b"}, data=b"{}", timeout=5)
    assert out == {"ok": 1}
    assert captured["req"].get_method() == "POST"
    assert captured["req"].get_header("A") == "b"
    assert captured["timeout"] == 5


def test_http_fetch_bytes_and_errors(monkeypatch):
    monkeypatch.setattr(http.urllib.request, "urlopen", lambda req, timeout: FakeResp(b"\xff\xd8"))
    assert http.fetch_bytes("https://x.test/i.jpg") == b"\xff\xd8"

    def boom(req, timeout):
        raise urllib.error.HTTPError(req.full_url, 500, "boom", {}, None)

    monkeypatch.setattr(http.urllib.request, "urlopen", boom)
    with pytest.raises(urllib.error.HTTPError):
        http.request_json("https://x.test/a")
    with pytest.raises(urllib.error.HTTPError):
        http.fetch_bytes("https://x.test/a")


def test_top_languages_never_shows_tex():
    from garden.stats import top_languages
    shown = top_languages({"TeX": 900, "Python": 300, "TypeScript": 100})
    assert [name for name, _ in shown] == ["Python", "TypeScript"]
    assert round(sum(p for _, p in shown)) == 100
