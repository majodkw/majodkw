"""Streak maths and the streak / languages cards."""

from datetime import date, timedelta

from garden.palette import MATCHA, MATCHA_DARK, PINK, RED, RED_SOFT
from garden.pixel import PALETTE, SPRITES, canvas, fit_width, panel, sprite, text, text_width

_BAR_COLOURS = [RED, MATCHA_DARK, PINK, MATCHA, RED_SOFT]
W, H = 130, 74        # streak and languages share a row, so they share a size
LEFT, RIGHT = 8, W - 8
TEXT = PALETTE["w"]
MUTED = PALETTE["S"]
TRACK = PALETTE["D"]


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


HIDDEN_LANGUAGES = {"TeX"}  # thesis typesetting, not a language Majo codes in


def top_languages(bytes_by_lang: dict[str, int], n: int = 5) -> list[tuple[str, float]]:
    """Top n languages (minus HIDDEN_LANGUAGES) as percentages of the shown total (sums to 100)."""
    shown = {k: v for k, v in bytes_by_lang.items() if k not in HIDDEN_LANGUAGES}
    top = sorted(shown.items(), key=lambda kv: (-kv[1], kv[0]))[:n]
    total = sum(size for _, size in top)
    if total <= 0:
        return []
    return [(name, size * 100 / total) for name, size in top]


def render_streak(current: int, longest: int, total: int) -> str:
    """The 'DAY {n}' window: big streak counter, caterpillar walking towards the best run."""
    big = f"DAY {current}"
    scale = 2 if text_width(big, 2) <= RIGHT - LEFT else 1
    parts = [text(big, LEFT, 7, RED, scale)]
    label_x = LEFT + text_width(big, scale) + 4
    if label_x + text_width("streak") <= RIGHT:
        parts.append(text("streak", label_x, 7 * scale, MUTED))
    else:
        parts.append(text("streak", LEFT, 7 + 7 * scale + 3, MUTED))

    # grass track; the caterpillar walks from the left towards the star (your best)
    cat, star = SPRITES["cat"], SPRITES["star"]
    ground = 47
    parts.append(f'<rect x="{LEFT}" y="{ground}" width="{RIGHT - LEFT}" height="1" fill="{MATCHA_DARK}"/>')
    parts.append(f'<rect x="{LEFT}" y="{ground + 1}" width="{RIGHT - LEFT}" height="1" fill="{PALETTE["h"]}"/>')
    star_x = RIGHT - len(star[0])
    parts.append(sprite(star, PALETTE, star_x, ground - len(star)))
    progress = min(current / longest, 1.0) if longest > 0 else 0.0
    span = star_x - 2 - len(cat[0]) - LEFT
    parts.append(sprite(cat, PALETTE, LEFT + round(span * progress), ground - len(cat)))

    stats = f"best: {longest}  year: {total}"
    if text_width(stats) > RIGHT - LEFT:
        stats = f"best {longest} year {total}"
    parts.append(text(fit_width(stats, RIGHT - LEFT), LEFT, 58, MUTED))
    label = f"DAY {current} streak; best: {longest}; past year: {total} contributions"
    return canvas(W, H, panel(W, H, RED, "".join(parts)), 3, label)


def render_languages(langs: list[tuple[str, float]]) -> str:
    """The 'LANG XP' window: one row per language with an XP bar and a percentage."""
    parts = [text("LANG XP", LEFT, 7, MATCHA)]
    if not langs:
        parts.append(text("planting seeds", LEFT, 30, TEXT))
        parts.append(sprite(SPRITES["sprout"], PALETTE, LEFT + text_width("planting seeds") + 4, 32))
        return canvas(W, H, panel(W, H, MATCHA, "".join(parts)), 3, "LANG XP: planting seeds")

    bar_x, bar_w = 67, 28   # name column fits "TypeScript" / "JavaScript" in full
    for i, (name, pct) in enumerate(langs[:5]):
        y = 20 + i * 10
        colour = _BAR_COLOURS[i % len(_BAR_COLOURS)]
        label = f"{round(pct)}%"
        parts.append(text(fit_width(name, bar_x - 3 - LEFT), LEFT, y, TEXT))
        parts.append(f'<rect x="{bar_x}" y="{y + 1}" width="{bar_w}" height="5" fill="{TRACK}"/>')
        fill = max(1, round(bar_w * pct / 100)) if pct > 0 else 0
        if fill:
            parts.append(f'<rect x="{bar_x}" y="{y + 1}" width="{fill}" height="5" fill="{colour}"/>')
        parts.append(text(label, RIGHT - text_width(label), y, MUTED))
    summary = ", ".join(f"{name} {round(pct)}%" for name, pct in langs)
    return canvas(W, H, panel(W, H, MATCHA, "".join(parts)), 3, f"LANG XP: {summary}")
