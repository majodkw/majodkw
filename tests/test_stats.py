import json
import urllib.error
from datetime import date
from pathlib import Path
from xml.etree import ElementTree

import pytest

from garden import github_data, http
from garden.github_data import calendar_from_graphql, languages_from_graphql
from garden.stats import (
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
    assert "growing season" in svg
    for s in ("current", "longest", "this year", ">7<", ">12<", ">345<"):
        assert s in svg
    assert 'width="380"' in svg and 'height="150"' in svg


def test_render_languages_escapes():
    svg = render_languages([("C++", 60.0), ("Jupyter & Co", 40.0)])
    ElementTree.fromstring(svg)
    assert "Jupyter &amp; Co" in svg
    assert "C++ 60.0%" in svg
    assert "top languages" in svg


def test_render_languages_empty():
    svg = render_languages([])
    ElementTree.fromstring(svg)
    assert "planting seeds" in svg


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
