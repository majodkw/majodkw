"""Steam recently-played card."""

import urllib.parse
from dataclasses import dataclass

from garden.http import request_json
from garden.palette import RED_SOFT
from garden.pixel import (
    PALETTE, SPRITES, canvas, fit_width, panel, png_image, sprite, text, try_pixelate,
)

RECENT_URL = "https://api.steampowered.com/IPlayerService/GetRecentlyPlayedGames/v1/"
W, H = 130, 48        # same size as the Spotify window next to it
ART_W, ART_H = 32, 15  # Steam headers are 460×215, roughly 32:15
LEFT, RIGHT = 8, W - 8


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


def _art(header: bytes | None) -> str:
    frame = f'<rect x="6" y="6" width="{ART_W + 2}" height="{ART_H + 2}" fill="{PALETTE["K"]}"/>'
    png = try_pixelate(header, (ART_W, ART_H))
    if png:
        return frame + png_image(png, 7, 7, ART_W, ART_H)
    return (
        frame
        + f'<rect x="7" y="7" width="{ART_W}" height="{ART_H}" fill="{PALETTE["T"]}"/>'
        + f'<rect x="11" y="10" width="{ART_W - 8}" height="{ART_H - 6}" fill="{RED_SOFT}"/>'
    )


def render_steam(games: list[Game], header: bytes | None) -> str:
    """The 'SAVE SLOT' window in a soft-red border: pixelated header art, game and hours."""
    title_x = 7 + ART_W + 6
    parts = [text("SAVE SLOT", title_x, 7, RED_SOFT)]
    bow = SPRITES["bow"]
    parts.append(sprite(bow, PALETTE, RIGHT - len(bow[0]), 43 - len(bow)))
    if not games:
        parts.append(sprite(SPRITES["cup"], PALETTE, 7 + (ART_W - 20) // 2, 7))
        parts.append(text("no games lately", LEFT, 26, PALETTE["W"]))
        parts.append(text("resting", LEFT, 35, PALETTE["S"]))
        body = panel(W, H, RED_SOFT, "".join(parts))
        return canvas(W, H, body, 3, "SAVE SLOT: no games lately ~ resting")

    top = games[0]
    hours = f"{format_hours(top.minutes_2weeks)} / 2 wks"
    parts.append(_art(header))
    parts.append(text(fit_width(top.name, RIGHT - LEFT), LEFT, 26, PALETTE["W"]))
    parts.append(text(fit_width(hours, RIGHT - len(bow[0]) - 4 - LEFT), LEFT, 35, PALETTE["S"]))
    label = f"SAVE SLOT: {top.name}, {format_hours(top.minutes_2weeks)} in the last 2 weeks"
    others = [f"{g.name} {format_hours(g.minutes_2weeks)}" for g in games[1:3]]
    if others:
        label += "; also " + ", ".join(others)
    return canvas(W, H, panel(W, H, RED_SOFT, "".join(parts)), 3, label)
