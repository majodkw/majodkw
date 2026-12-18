"""Daily garden card: tea of the day, a bloom that grows with commits, a quote."""

import json
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from garden.palette import MATCHA, PINK, RED_SOFT
from garden.svg import card, escape, truncate

ASUNCION = ZoneInfo("America/Asuncion")
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
STAGES = ["🌱", "🌿", "🌷", "🌺"]
TEXT = "#E6EDE3"
MUTED = "#9DB08F"


def today_in_asuncion(now: datetime | None = None) -> date:
    """Return the calendar date in Asunción for `now` (tz-aware, any zone) or the current time."""
    if now is None:
        return datetime.now(ASUNCION).date()
    return now.astimezone(ASUNCION).date()


def pick_daily(day: date, teas: list[str], quotes: list[str]) -> tuple[str, str]:
    """Deterministically choose a tea and a quote for the given day."""
    n = day.toordinal()
    return teas[n % len(teas)], quotes[n % len(quotes)]


def bloom_stage(commits_7d: int) -> int:
    """Map the past week's commit count to a bloom stage 0-3."""
    if commits_7d <= 0:
        return 0
    if commits_7d <= 4:
        return 1
    if commits_7d <= 14:
        return 2
    return 3


def _load(name: str) -> list[str]:
    with open(DATA_DIR / name, encoding="utf-8") as f:
        return json.load(f)


def render_daily(day: date, commits_7d: int) -> str:
    """Render the 760x140 'today in the garden' card."""
    teas, quotes = _load("teas.json"), _load("quotes.json")
    tea, quote = pick_daily(day, teas, quotes)
    stage = bloom_stage(commits_7d)
    quote = truncate(quote, 90)

    row = ""
    for i, emoji in enumerate(STAGES):
        x = 590 + i * 40
        if i == stage:
            row += (
                f'<circle cx="{x}" cy="70" r="16" fill="none" stroke="{PINK}" stroke-width="1.5"/>'
                f'<text x="{x}" y="76" font-size="18" text-anchor="middle">{emoji}</text>'
            )
        else:
            row += (
                f'<text x="{x}" y="76" font-size="16" text-anchor="middle" opacity="0.35">'
                f"{emoji}</text>"
            )

    body = (
        "<style>"
        "@keyframes sway{0%,100%{transform:scale(1)}50%{transform:scale(1.08)}}"
        ".bloom{animation:sway 4s ease-in-out infinite;transform-box:fill-box;"
        "transform-origin:center}"
        "@media (prefers-reduced-motion: reduce) { * { animation: none !important } }"
        "</style>"
        f'<text class="bloom" x="60" y="95" font-size="48" text-anchor="middle">{STAGES[stage]}</text>'
        f'<text x="110" y="72" font-size="18" fill="{MATCHA}">tea of the day: '
        f'<tspan fill="{TEXT}" font-weight="600">{escape(tea)}</tspan> 🍵</text>'
        f'<text x="110" y="100" font-size="14" font-style="italic" fill="{MUTED}">'
        f"“{escape(quote)}”</text>"
        f'<text x="650" y="108" text-anchor="middle" font-size="11" fill="{RED_SOFT}" opacity="0.8">'
        f"{commits_7d} commits this week</text>"
        f"{row}"
    )
    return card(760, 140, body, "today in the garden")
