"""Spotify recently-played card."""

import base64
import urllib.parse
from dataclasses import dataclass

from garden.http import request_json
from garden.palette import MIKU
from garden.pixel import (
    PALETTE, SPRITES, canvas, fit_width, panel, png_image, sprite, text, try_pixelate,
)

TOKEN_URL = "https://accounts.spotify.com/api/token"
RECENT_URL = "https://api.spotify.com/v1/me/player/recently-played?limit=1"
_TARGET_ART_PX = 300
W, H = 130, 48        # same size as the Steam save slot next to it
ART = 24              # album art is pixelated to ART×ART and drawn 1:1
COL, RIGHT = 36, W - 8


@dataclass(frozen=True)
class Track:
    title: str
    artist: str
    album_art_url: str | None
    url: str


def refresh_access_token(client_id: str, client_secret: str, refresh_token: str) -> str:
    basic = base64.b64encode(f"{client_id}:{client_secret}".encode()).decode()
    body = urllib.parse.urlencode({"grant_type": "refresh_token", "refresh_token": refresh_token})
    payload = request_json(
        TOKEN_URL,
        method="POST",
        headers={
            "Authorization": f"Basic {basic}",
            "Content-Type": "application/x-www-form-urlencoded",
        },
        data=body.encode(),
    )
    return payload["access_token"]


def track_from_recent(payload: dict) -> Track | None:
    """Convert a recently-played response into a Track (None if nothing played)."""
    items = payload.get("items") or []
    if not items:
        return None
    track = items[0]["track"]
    images = track.get("album", {}).get("images") or []
    art = None
    if images:
        best = min(images, key=lambda i: abs((i.get("width") or 0) - _TARGET_ART_PX))
        art = best["url"]
    return Track(
        title=track["name"],
        artist=", ".join(a["name"] for a in track["artists"]),
        album_art_url=art,
        url=track.get("external_urls", {}).get("spotify", ""),
    )


def fetch_recent_track(token: str) -> Track | None:
    return track_from_recent(request_json(RECENT_URL, headers={"Authorization": f"Bearer {token}"}))


_STYLE = (
    "<style>"
    ".eq{transform-box:fill-box;transform-origin:bottom;"
    "animation:eq 0.9s steps(3,jump-none) infinite alternate}"
    "@keyframes eq{from{transform:scaleY(0.34)}to{transform:scaleY(1)}}"
    "@media (prefers-reduced-motion: reduce) { * { animation: none !important } }"
    "</style>"
)


def _equaliser(x: int, base_y: int) -> str:
    bars = []
    for i, (dur, delay) in enumerate((("0.9s", 0), ("0.7s", 0.3), ("1.1s", 0.6), ("0.8s", 0.2))):
        bars.append(
            f'<rect class="eq" x="{x + i * 3}" y="{base_y - 6}" width="2" height="6" '
            f'fill="{MIKU}" style="animation-duration:{dur};animation-delay:-{delay}s"/>'
        )
    return "".join(bars)


def _art(art: bytes | None) -> str:
    frame = f'<rect x="6" y="6" width="{ART + 2}" height="{ART + 2}" fill="{PALETTE["K"]}"/>'
    png = try_pixelate(art, ART)
    if png:
        return frame + png_image(png, 7, 7, ART, ART)
    note = SPRITES["note"]
    return (
        frame
        + f'<rect x="7" y="7" width="{ART}" height="{ART}" fill="{PALETTE["D"]}"/>'
        + sprite(note, PALETTE, 7 + (ART - 2 * len(note[0])) // 2, 7 + (ART - 2 * len(note)) // 2, 2)
    )


def render_spotify(track: Track | None, art: bytes | None) -> str:
    """The 'NOW PLAYING' window in a Miku border, with pixelated album art."""
    parts = [text("NOW PLAYING", COL, 7, MIKU)]
    if track is None:
        parts.append(sprite(SPRITES["cup"], PALETTE, 8, 12))
        parts.append(text("resting", COL, 18, PALETTE["W"]))
        parts.append(text("nothing playing", COL, 28, PALETTE["S"]))
        body = _STYLE + panel(W, H, MIKU, "".join(parts))
        return canvas(W, H, body, 3, "NOW PLAYING: nothing right now ~ resting")

    width = RIGHT - COL
    parts.append(_art(art))
    parts.append(text(fit_width(track.title, width), COL, 18, PALETTE["W"]))
    parts.append(text(fit_width(track.artist, width), COL, 28, PALETTE["S"]))
    parts.append(_equaliser(COL, 44))
    note = SPRITES["note"]
    parts.append(sprite(note, PALETTE, RIGHT - len(note[0]), 44 - len(note)))
    body = _STYLE + panel(W, H, MIKU, "".join(parts))
    return canvas(W, H, body, 3, f"NOW PLAYING: {track.title} — {track.artist}")
