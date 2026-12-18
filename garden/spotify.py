"""Spotify recently-played card."""

import base64
import urllib.parse
from dataclasses import dataclass

from garden.http import request_json
from garden.palette import MATCHA, MATCHA_DARK, MIKU, PINK
from garden.svg import card, escape, fit

TOKEN_URL = "https://accounts.spotify.com/api/token"
RECENT_URL = "https://api.spotify.com/v1/me/player/recently-played?limit=1"
_TARGET_ART_PX = 300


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


def _equaliser(x: int, base_y: int) -> str:
    bars = []
    for i, dur in enumerate(("0.9s", "0.7s", "1.1s", "0.8s")):
        bx = x + i * 8
        bars.append(
            f'<rect class="eq" x="{bx}" y="{base_y - 16}" width="5" height="16" rx="2" '
            f'fill="{MIKU}" style="animation-duration:{dur};animation-delay:-{i * 0.2:.1f}s"/>'
        )
    return "".join(bars)


_STYLE = (
    "<style>"
    ".eq{transform-box:fill-box;transform-origin:bottom;animation:eq ease-in-out infinite alternate}"
    "@keyframes eq{from{transform:scaleY(0.25)}to{transform:scaleY(1)}}"
    "@media (prefers-reduced-motion: reduce) { * { animation: none !important } }"
    "</style>"
)


def render_spotify(track: Track | None, art: bytes | None) -> str:
    title = "recently played ♪"
    if track is None:
        body = (
            f'<text x="20" y="85" font-size="14" fill="{MATCHA}">'
            "nothing playing right now ~ resting 🍵</text>"
        )
        return card(380, 150, _STYLE + body, title)

    if art:
        uri = "data:image/jpeg;base64," + base64.b64encode(art).decode()
        cover = (
            '<clipPath id="cover"><rect x="20" y="42" width="100" height="100" rx="10"/></clipPath>'
            f'<image href="{uri}" x="20" y="42" width="100" height="100" '
            'preserveAspectRatio="xMidYMid slice" clip-path="url(#cover)"/>'
        )
    else:
        cover = (
            f'<rect x="20" y="42" width="100" height="100" rx="10" fill="{MATCHA_DARK}"/>'
            f'<text x="70" y="104" font-size="40" text-anchor="middle" fill="{MATCHA}">♪</text>'
        )
    body = (
        _STYLE
        + cover
        + '<clipPath id="col"><rect x="136" y="40" width="228" height="106"/></clipPath>'
        + '<g clip-path="url(#col)">'
        + f'<text x="136" y="76" font-size="15" font-weight="600" fill="#F0F6F0">'
        f"{escape(fit(track.title, 28))}</text>"
        + f'<text x="136" y="98" font-size="12" fill="{PINK}" fill-opacity="0.75">'
        f"{escape(fit(track.artist, 32))}</text>"
        + _equaliser(136, 134)
        + "</g>"
    )
    return card(380, 150, body, title)
