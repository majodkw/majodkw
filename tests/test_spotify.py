import base64
import json
import xml.etree.ElementTree as ET
from pathlib import Path

from svgcheck import assert_no_external_refs, assert_text_inside, fallback_texts, jpeg, title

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
    assert title(svg) == "NOW PLAYING: メルト & <live> — supercell"
    assert "メルト" in fallback_texts(svg)
    assert 'width="390"' in svg and 'height="144"' in svg
    assert_no_external_refs(svg)


def test_long_title_fitted_inside():
    svg = render_spotify(_track(title="x" * 40, artist="y" * 40), None)
    assert_text_inside(svg, right=127, bottom=45)


def test_cjk_title_shortened():
    svg = render_spotify(_track(title="あ" * 28, artist="初音ミク" * 6), None)
    shown = fallback_texts(svg)
    assert "あ" * 28 not in shown
    assert any(t.startswith("あ") for t in shown)
    assert_text_inside(svg, right=127, bottom=45)


def test_none_is_resting():
    svg = render_spotify(None, None)
    ET.fromstring(svg)
    assert "resting" in title(svg)
    assert "<image" not in svg


def test_art_pixelated_and_embedded_as_png():
    svg = render_spotify(_track(), jpeg(300, 300))
    ET.fromstring(svg)
    assert "data:image/png;base64," in svg
    assert "image/jpeg" not in svg
    assert 'image-rendering="pixelated"' in svg
    assert_no_external_refs(svg)


def test_bad_art_bytes_fall_back_to_placeholder():
    svg = render_spotify(_track(), b"\xff\xd8\xffFAKEJPEG")
    ET.fromstring(svg)
    assert "<image" not in svg
    assert "メルト &amp;" in svg


def test_placeholder_when_no_art():
    svg = render_spotify(_track(), None)
    assert "<image" not in svg
    assert 'fill="#39C5BB"' in svg  # Miku note in the art slot


def test_equaliser_animated_with_reduced_motion_rule():
    svg = render_spotify(_track(), None)
    assert 'class="eq"' in svg and "@keyframes" in svg
    assert "prefers-reduced-motion: reduce" in svg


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
