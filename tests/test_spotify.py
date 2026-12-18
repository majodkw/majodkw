import base64
import json
import xml.etree.ElementTree as ET
from pathlib import Path

from garden import spotify
from garden.spotify import Track, render_spotify, track_from_recent

FIXTURE = Path(__file__).parent / "fixtures" / "spotify_recent.json"


def _track(title="メルト & <live>", artist="supercell"):
    return Track(title=title, artist=artist, album_art_url="https://x/y", url="https://x/t")


def test_track_from_recent_fixture():
    t = track_from_recent(json.loads(FIXTURE.read_text()))
    assert t.title == "メルト"
    assert t.artist == "supercell, 初音ミク"
    assert t.album_art_url == "https://i.scdn.co/image/med300"
    assert t.url == "https://open.spotify.com/track/abc123"


def test_track_from_recent_empty():
    assert track_from_recent({"items": []}) is None


def test_track_from_recent_no_images_falls_back():
    payload = json.loads(FIXTURE.read_text())
    payload["items"][0]["track"]["album"]["images"] = []
    assert track_from_recent(payload).album_art_url is None


def test_render_escapes_and_parses():
    svg = render_spotify(_track(), None)
    ET.fromstring(svg)
    assert "メルト &amp; &lt;live&gt;" in svg
    assert "recently played ♪" in svg


def test_long_title_truncated():
    svg = render_spotify(_track(title="x" * 40), None)
    assert "x" * 27 + "…" in svg
    assert "x" * 29 not in svg


def test_cjk_title_shortened():
    svg = render_spotify(_track(title="あ" * 28), None)
    assert "あ" * 28 not in svg
    assert "あ" * 13 + "…" in svg
    assert 'clip-path="url(#col)"' in svg


def test_none_is_resting():
    svg = render_spotify(None, None)
    ET.fromstring(svg)
    assert "resting 🍵" in svg


def test_art_embedded_base64():
    art = b"\xff\xd8\xffFAKEJPEG"
    svg = render_spotify(_track(), art)
    ET.fromstring(svg)
    assert "data:image/jpeg;base64," + base64.b64encode(art).decode() in svg


def test_placeholder_when_no_art():
    svg = render_spotify(_track(), None)
    assert "<image" not in svg
    assert "♪" in svg


def test_reduced_motion_rule():
    assert "prefers-reduced-motion: reduce" in render_spotify(_track(), None)


def test_refresh_access_token(monkeypatch):
    seen = {}

    def fake(url, *, method="GET", headers=None, data=None, timeout=20):
        seen.update(url=url, method=method, headers=headers, data=data)
        return {"access_token": "tok"}

    monkeypatch.setattr(spotify, "request_json", fake)
    assert spotify.refresh_access_token("id", "secret", "rt") == "tok"
    assert seen["url"] == "https://accounts.spotify.com/api/token"
    assert seen["method"] == "POST"
    assert seen["headers"]["Authorization"] == "Basic " + base64.b64encode(b"id:secret").decode()
    assert seen["headers"]["Content-Type"] == "application/x-www-form-urlencoded"
    assert seen["data"] == b"grant_type=refresh_token&refresh_token=rt"


def test_fetch_recent_track(monkeypatch):
    seen = {}

    def fake(url, *, method="GET", headers=None, data=None, timeout=20):
        seen.update(url=url, headers=headers)
        return json.loads(FIXTURE.read_text())

    monkeypatch.setattr(spotify, "request_json", fake)
    assert spotify.fetch_recent_track("tok").title == "メルト"
    assert seen["url"] == "https://api.spotify.com/v1/me/player/recently-played?limit=1"
    assert seen["headers"] == {"Authorization": "Bearer tok"}
