import base64
import json
import xml.etree.ElementTree as ET
from pathlib import Path

from svgcheck import assert_no_external_refs, assert_text_inside, fallback_texts, jpeg, title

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
    ET.fromstring(svg)
    assert title(svg).startswith("SAVE SLOT")
    assert "3.2h in the last 2 weeks" in title(svg)
    assert 'width="390"' in svg and 'height="144"' in svg


def test_render_empty_resting():
    svg = render_steam([], None)
    ET.fromstring(svg)
    assert "resting" in title(svg)
    assert "<image" not in svg


def test_render_escapes_ampersand():
    svg = render_steam([Game("Tom & Jerry <3", 1, 60)], None)
    ET.fromstring(svg)
    assert "Tom &amp; Jerry &lt;3" in svg


def test_render_embeds_pixelated_header_no_external():
    svg = render_steam([Game("A", 1, 60)], jpeg(460, 215))
    ET.fromstring(svg)
    assert "data:image/png;base64," in svg
    assert "image/jpeg" not in svg
    assert 'width="32" height="15"' in svg
    assert_no_external_refs(svg)


def test_bad_header_bytes_fall_back_to_placeholder():
    svg = render_steam([Game("A", 1, 60)], b"\xff\xd8jpegbytes")
    ET.fromstring(svg)
    assert "<image" not in svg


def test_render_placeholder_without_header():
    svg = render_steam([Game("A", 1, 60)], None)
    assert "<image" not in svg
    ET.fromstring(svg)


def test_render_japanese_title_fit():
    name = "龍が如く極　ジャパニーズタイトルとても長い名前"
    svg = render_steam([Game(name, 1, 60)], None)
    assert name not in fallback_texts(svg)
    assert_text_inside(svg, right=127, bottom=45)
    ET.fromstring(svg)


def test_long_latin_name_and_hours_inside():
    svg = render_steam([Game("The Elder Scrolls V: Skyrim Special Edition", 1, 59999)], None)
    assert_text_inside(svg, right=127, bottom=45)


def test_secondary_games_listed_in_label():
    games = [Game("Top", 1, 100), Game("Second", 2, 50), Game("Third", 3, 10), Game("Fourth", 4, 5)]
    t = title(render_steam(games, None))
    assert "Second" in t and "Third" in t and "Fourth" not in t
