"""Streak maths and the streak / languages cards."""

from datetime import date, timedelta

from garden.palette import MATCHA, MATCHA_DARK, PINK, RED, RED_SOFT
from garden.svg import card, escape, truncate

_BAR_COLOURS = [RED, MATCHA_DARK, PINK, MATCHA, RED_SOFT]


def current_streak(days: list[tuple[date, int]], today: date) -> int:
    """Consecutive active days ending today; a zero today doesn't break it."""
    counts = dict(days)
    day = today if counts.get(today, 0) > 0 else today - timedelta(days=1)
    n = 0
    while counts.get(day, 0) > 0:
        n += 1
        day -= timedelta(days=1)
    return n


def longest_streak(days: list[tuple[date, int]]) -> int:
    best = run = 0
    prev = None
    for d, c in sorted(days):
        if c > 0:
            run = run + 1 if prev is not None and d - prev == timedelta(days=1) else 1
            prev = d
            best = max(best, run)
        else:
            run, prev = 0, None
    return best


def commits_last_7d(days: list[tuple[date, int]], today: date) -> int:
    start = today - timedelta(days=6)
    return sum(c for d, c in days if start <= d <= today)


def top_languages(bytes_by_lang: dict[str, int], n: int = 5) -> list[tuple[str, float]]:
    """Top n languages as percentages of the shown total (sums to 100)."""
    top = sorted(bytes_by_lang.items(), key=lambda kv: (-kv[1], kv[0]))[:n]
    total = sum(size for _, size in top)
    if total <= 0:
        return []
    return [(name, size * 100 / total) for name, size in top]


def render_streak(current: int, longest: int, total: int) -> str:
    def stat(x: int, label: str, value: int) -> str:
        return (
            f'<text x="{x}" y="108" font-size="22" font-weight="600" fill="{PINK}">{value}</text>'
            f'<text x="{x}" y="130" font-size="11" fill="{MATCHA}">{label}</text>'
        )

    body = (
        f'<text x="20" y="108" font-size="56" font-weight="700" fill="{RED}">{current}</text>'
        f'<text x="20" y="130" font-size="11" fill="{MATCHA}">current</text>'
        + stat(200, "longest", longest)
        + stat(285, "past year", total)
    )
    return card(380, 150, body, "growing season 🔥")


def render_languages(langs: list[tuple[str, float]]) -> str:
    title = "top languages 🍃"
    if not langs:
        body = f'<text x="20" y="90" font-size="14" fill="{MATCHA}">planting seeds 🌱</text>'
        return card(380, 150, body, title)
    bar_x, bar_w = 20, 340
    parts, x = [], float(bar_x)
    for i, (_, pct) in enumerate(langs):
        w = bar_w * pct / 100
        parts.append(
            f'<rect x="{x:.2f}" y="52" width="{w:.2f}" height="12" fill="{_BAR_COLOURS[i % 5]}"/>'
        )
        x += w
    bar = (
        '<clipPath id="bar"><rect x="20" y="52" width="340" height="12" rx="6"/></clipPath>'
        f'<g clip-path="url(#bar)">{"".join(parts)}</g>'
    )
    legend = []
    for i, (name, pct) in enumerate(langs):
        lx = 20 + (i % 2) * 175
        ly = 90 + (i // 2) * 20
        legend.append(
            f'<circle cx="{lx + 5}" cy="{ly - 4}" r="5" fill="{_BAR_COLOURS[i % 5]}"/>'
            f'<text x="{lx + 16}" y="{ly}" font-size="12" fill="{MATCHA}">'
            f"{escape(truncate(name, 14))} {pct:.1f}%</text>"
        )
    return card(380, 150, bar + "".join(legend), title)
