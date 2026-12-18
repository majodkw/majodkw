"""Daily garden card: tea of the day, a bloom that grows with commits, a quote."""

import json
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from garden.palette import MATCHA, PINK, RED_SOFT
from garden.pixel import PALETTE, SPRITES, canvas, fit_width, panel, sprite, text, text_width

ASUNCION = ZoneInfo("America/Asuncion")
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
STAGES = ["sprout", "bud", "tulip", "bloom"]
STAGE_NAMES = ["sprout", "bud", "tulip", "full bloom"]
W, H = 270, 74
RIGHT = W - 8          # right edge of the text area
TEXT = PALETTE["W"]
LABEL = PALETTE["w"]
MUTED = PALETTE["S"]
MARK = PALETTE["Y"]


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


def _wrap(words: str, max_px: int, lines: int) -> list[str]:
    """Greedy word wrap into at most `lines` lines, the last one fitted with an ellipsis."""
    out: list[str] = []
    for word in words.split():
        if out and text_width(f"{out[-1]} {word}") <= max_px:
            out[-1] += f" {word}"
        else:
            out.append(word)
    if len(out) > lines:
        out = out[: lines - 1] + [" ".join(out[lines - 1:])]
    return [fit_width(line, max_px) for line in out]


_STEAM = (
    "<style>"
    ".steam{animation:steam 2.4s steps(1) infinite}"
    ".steam.b{animation-delay:-1.2s}"
    "@keyframes steam{0%{opacity:0}50%{opacity:.85}}"
    "@media (prefers-reduced-motion: reduce) { * { animation: none !important } }"
    "</style>"
)


def render_daily(day: date, commits_7d: int) -> str:
    """Render the full-width 'TODAY' window: tea, bloom meter and the quote of the day."""
    teas, quotes = _load("teas.json"), _load("quotes.json")
    tea, quote = pick_daily(day, teas, quotes)
    stage = bloom_stage(commits_7d)

    date_label = f"{day:%b} {day.day}".lower()
    parts = [
        text("TODAY", 8, 7, RED_SOFT),
        text(date_label, RIGHT - text_width(date_label), 7, MUTED),
    ]

    # tea of the day, kept clear of the cup on the right
    parts.append(text("tea:", 8, 21, MATCHA))
    tea_x = 8 + text_width("tea:") + 5
    parts.append(text(fit_width(tea, 236 - tea_x), tea_x, 21, TEXT))

    # bloom meter: four stages, the current one underlined
    parts.append(text("bloom:", 8, 34, LABEL))
    bx = 8 + text_width("bloom:") + 6
    for i, name in enumerate(STAGES):
        rows = SPRITES[name]
        x = bx + i * 10
        parts.append(sprite(rows, PALETTE, x, 41 - len(rows)))
        if i == stage:
            parts.append(f'<rect x="{x - 1}" y="42" width="7" height="1" fill="{MARK}"/>')
    parts.append(text(f"{commits_7d} contribs this week", bx + 4 * 10 + 6, 34, MUTED))

    # teacup with blinking steam
    parts.append(sprite(SPRITES["cup"], PALETTE, RIGHT - 20, 29))
    for cls, x, y in (("steam", RIGHT - 14, 26), ("steam b", RIGHT - 10, 24)):
        parts.append(f'<rect class="{cls}" x="{x}" y="{y}" width="1" height="2" fill="{TEXT}"/>')

    # the quote, small and muted, up to two lines
    for i, line in enumerate(_wrap(f'"{quote}"', RIGHT - 8, 2)):
        parts.append(text(line, 8, 50 + i * 10, MUTED))

    label = (
        f"TODAY in the garden: tea {tea}; bloom stage {STAGE_NAMES[stage]} "
        f"({commits_7d} contributions this week); \"{quote}\""
    )
    return canvas(W, H, _STEAM + panel(W, H, PINK, "".join(parts)), 3, label)
