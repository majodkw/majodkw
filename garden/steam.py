"""Steam recently-played card."""

import base64
import urllib.parse
from dataclasses import dataclass

from garden.http import request_json
from garden.palette import MATCHA, MATCHA_DARK, PINK
from garden.svg import card, escape, fit

RECENT_URL = "https://api.steampowered.com/IPlayerService/GetRecentlyPlayedGames/v1/"


@dataclass(frozen=True)
class Game:
    name: str
    appid: int
    minutes_2weeks: int


def header_url(appid: int) -> str:
    return f"https://cdn.cloudflare.steamstatic.com/steam/apps/{appid}/header.jpg"


def format_hours(minutes: int) -> str:
    return f"{minutes / 60:.1f}h"


def games_from_recent(payload: dict) -> list[Game]:
    """Convert a GetRecentlyPlayedGames response; `games` is absent when nothing was played."""
    raw = (payload.get("response") or {}).get("games") or []
    games = [
        Game(name=g["name"], appid=g["appid"], minutes_2weeks=g.get("playtime_2weeks", 0))
        for g in raw
    ]
    return sorted(games, key=lambda g: g.minutes_2weeks, reverse=True)


def fetch_recent_games(api_key: str, steam_id: str) -> list[Game]:
    query = urllib.parse.urlencode({"key": api_key, "steamid": steam_id, "count": 3})
    return games_from_recent(request_json(f"{RECENT_URL}?{query}"))


def render_steam(games: list[Game], header: bytes | None) -> str:
    title = "recently on steam 🕹"
    if not games:
        body = (
            f'<text x="20" y="85" font-size="14" fill="{MATCHA}">'
            "no games lately ~ resting 🍵</text>"
        )
        return card(380, 150, body, title)

    top = games[0]
    if header:
        uri = "data:image/jpeg;base64," + base64.b64encode(header).decode()
        art = (
            '<clipPath id="hdr"><rect x="20" y="48" width="128" height="60" rx="8"/></clipPath>'
            f'<image href="{uri}" x="20" y="48" width="128" height="60" '
            'preserveAspectRatio="xMidYMid slice" clip-path="url(#hdr)"/>'
        )
    else:
        art = (
            f'<rect x="20" y="48" width="128" height="60" rx="8" fill="{MATCHA_DARK}"/>'
            f'<text x="84" y="89" font-size="28" text-anchor="middle" fill="{MATCHA}">🕹</text>'
        )
    others = ""
    for i, g in enumerate(games[1:3]):
        others += (
            f'<text x="20" y="{128 + i * 14}" font-size="11" fill="{PINK}" fill-opacity="0.6">'
            f"{escape(fit(g.name, 30))} · {format_hours(g.minutes_2weeks)}</text>"
        )
    body = (
        art
        + '<clipPath id="col"><rect x="160" y="40" width="204" height="106"/></clipPath>'
        + '<g clip-path="url(#col)">'
        + '<text x="160" y="72" font-size="15" font-weight="600" fill="#F0F6F0">'
        f"{escape(fit(top.name, 24))}</text>"
        + f'<text x="160" y="94" font-size="12" fill="{PINK}" fill-opacity="0.75">'
        f"{format_hours(top.minutes_2weeks)} in the last 2 weeks</text>"
        + "</g>"
        + others
    )
    return card(380, 150, body, title)
