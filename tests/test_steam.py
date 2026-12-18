import base64
import json
import xml.etree.ElementTree as ET
from pathlib import Path

from garden import steam
from garden.steam import Game, format_hours, games_from_recent, header_url, render_steam

FIXTURE = Path(__file__).parent / "fixtures" / "steam_recent.json"


def test_format_hours():
    assert format_hours(192) == "3.2h"
    assert format_hours(30) == "0.5h"


def test_games_from_recent_sorted_desc():
    games = games_from_recent(json.loads(FIXTURE.read_text()))
    assert [g.name for g in games] == ["Hollow Knight", "Hades", "Yakuza: Like a Dragon"]
    assert games[0] == Game(name="Hollow Knight", appid=367520, minutes_2weeks=192)


def test_games_from_recent_no_games_key():
    assert games_from_recent({"response": {"total_count": 0}}) == []
    assert games_from_recent({"response": {}}) == []


def test_header_url():
    assert header_url(367520) == (
        "https://cdn.cloudflare.steamstatic.com/steam/apps/367520/header.jpg"
    )


def test_fetch_url_has_key_and_steamid(monkeypatch):
    seen = {}

    def fake(url, **kw):
        seen["url"] = url
        return json.loads(FIXTURE.read_text())

    monkeypatch.setattr(steam, "request_json", fake)
    games = steam.fetch_recent_games("KEY123", "7656119")
    assert "key=KEY123" in seen["url"] and "steamid=7656119" in seen["url"]
    assert len(games) == 3


def test_render_hours_label():
    svg = render_steam([Game("Hollow Knight", 1, 192)], None)
    assert "3.2h in the last 2 weeks" in svg
    ET.fromstring(svg)


def test_render_empty_resting():
    svg = render_steam([], None)
    assert "resting 🍵" in svg
    ET.fromstring(svg)


def test_render_escapes_ampersand():
    svg = render_steam([Game("Tom & Jerry <3", 1, 60)], None)
    ET.fromstring(svg)
    assert "Tom &amp; Jerry &lt;3" in svg


def test_render_embeds_header_base64_no_external():
    svg = render_steam([Game("A", 1, 60)], b"\xff\xd8jpegbytes")
    assert "data:image/jpeg;base64," + base64.b64encode(b"\xff\xd8jpegbytes").decode() in svg
    assert "http://" not in svg.replace("http://www.w3.org/2000/svg", "")
    assert "https://" not in svg


def test_render_placeholder_without_header():
    svg = render_steam([Game("A", 1, 60)], None)
    assert "<image" not in svg
    ET.fromstring(svg)


def test_render_japanese_title_fit():
    name = "龍が如く極　ジャパニーズタイトルとても長い名前"
    svg = render_steam([Game(name, 1, 60)], None)
    assert name not in svg and "…" in svg
    ET.fromstring(svg)


def test_secondary_games_shown_muted():
    games = [Game("Top", 1, 100), Game("Second", 2, 50), Game("Third", 3, 10), Game("Fourth", 4, 5)]
    svg = render_steam(games, None)
    assert "Second" in svg and "Third" in svg and "Fourth" not in svg
