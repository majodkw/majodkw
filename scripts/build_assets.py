"""Build the static pixel scenes in assets/ with the garden pixel kit.

Usage: python scripts/build_assets.py [--out DIR]   (default: assets/ in the repo)
The output is deterministic: same code, same bytes.
"""

import argparse
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from garden.palette import (  # noqa: E402
    MATCHA, MATCHA_DARK, MIKU, PAGE_BG, PINK, RED, RED_SOFT,
)
from garden.pixel import (  # noqa: E402
    FACE_PALETTE, PALETTE, SPRITES, canvas, panel, sprite, text, text_width, window,
)

W = 270                  # full-width scene, shown at 810px
SCALE = 3
LEFT, RIGHT = 8, W - 8
TEXT = PALETTE["W"]
LABEL = PALETTE["w"]
MUTED = PALETTE["S"]
DIM = PALETTE["L"]
GOLD = PALETTE["Y"]
REDUCED = "@media (prefers-reduced-motion: reduce) { * { animation: none !important } }"

CHECK = ["....G", "...G.", "G.G..", ".G..."]


def _rect(x: int, y: int, w: int, h: int, fill: str) -> str:
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}"/>'


def _centered(s: str, y: int, color: str, scale: int = 1, x0: int = 0, x1: int = W) -> str:
    return text(s, x0 + (x1 - x0 - text_width(s, scale)) // 2, y, color, scale)


def _grass(y: int, h: int, x0: int = 0, x1: int = W) -> str:
    """Checkered grass tiles on a soil band, with a few lighter blades on top."""
    parts = []
    for i in range(x0, x1, 4):
        tile = (i - x0) // 4
        parts.append(_rect(i, y, min(4, x1 - i), 2, PALETTE["h"] if tile % 2 else MATCHA_DARK))
        if tile % 3 == 0:
            parts.append(_rect(i + 1, y - 1, 1, 1, MATCHA))
    if h > 2:
        parts.append(_rect(x0, y + 2, x1 - x0, h - 2, PALETTE["D"]))
    return "".join(parts)


def _style(css: str) -> str:
    return f"<style>{css}{REDUCED}</style>"


# ---------- title screen (animated) ----------

TITLE_H = 92
GROUND = 80
_STARS = [(12, 8), (40, 20), (90, 6), (200, 6), (230, 10), (250, 30), (24, 44), (176, 40)]
# (x, rest y, colour); rest y is where the petal sits when motion is off
# (all rest spots keep clear of the text, so the frozen screen reads cleanly)
_PETALS = [(18, 12, RED), (52, 40, PINK), (74, 4, RED_SOFT), (96, 62, PINK),
           (182, 62, RED), (204, 50, PINK), (240, 24, RED_SOFT), (250, 62, PINK)]
_FALL_FROM, _FALL_TO = -4, GROUND - 2   # petals loop from just above the screen to the grass


def _petals() -> tuple[str, str]:
    css, parts = [], []
    span = _FALL_TO - _FALL_FROM
    for i, (x, y, color) in enumerate(_PETALS):
        secs = 9 + (i * 5) % 7                      # 9..15 s, staggered
        delay = (y - _FALL_FROM) / span * secs      # start where it rests
        css.append(
            f"@keyframes fall{i}{{from{{transform:translateY({_FALL_FROM - y}px)}}"
            f"to{{transform:translateY({_FALL_TO - y}px)}}}}"
            f".p{i}{{animation:fall{i} {secs}s steps({span}) -{delay:.2f}s infinite}}"
        )
        sway = 2.4 + (i % 3) * 0.6
        parts.append(
            f'<g class="petal p{i}"><g class="sway" style="animation-duration:{sway:.1f}s">'
            f"{_rect(x, y, 2, 1, color)}{_rect(x + 1, y + 1, 1, 1, color)}</g></g>"
        )
    css.append(".sway{animation:sway 3s steps(2) infinite alternate}"
               "@keyframes sway{from{transform:translateX(0)}to{transform:translateX(2px)}}")
    return "".join(css), "".join(parts)


def _steam(cup_x: int, cup_y: int) -> tuple[str, str]:
    css = (".steam{animation:steam 2.4s steps(6) infinite}"
           "@keyframes steam{from{transform:translateY(0);opacity:1}"
           "to{transform:translateY(-12px);opacity:0}}")
    parts = []
    for i, (dx, delay) in enumerate(((6, 0.0), (9, -0.8), (12, -1.6))):
        wobble = 1 if i % 2 else 0
        parts.append(
            f'<g class="steam" style="animation-delay:{delay}s">'
            f"{_rect(cup_x + dx, cup_y - 3, 1, 2, MATCHA)}"
            f"{_rect(cup_x + dx + wobble, cup_y - 6, 1, 2, MATCHA_DARK)}</g>"
        )
    return css, "".join(parts)


def build_title() -> str:
    big, sub, start = "HI, I'M MAJO", "~ welcome to my garden ~", "> press start"
    cup = SPRITES["cup"]
    cup_x, cup_y = (W - len(cup[0])) // 2, GROUND - len(cup)
    petal_css, petals = _petals()
    steam_css, steam = _steam(cup_x, cup_y)
    css = (
        ".blink{animation:blink 1.2s steps(1) infinite}"
        "@keyframes blink{50%{opacity:0}}"
        ".star{animation:twinkle 2.4s steps(1) infinite}"
        "@keyframes twinkle{50%{opacity:.15}}"
        + petal_css + steam_css
    )
    stars = "".join(
        f'<rect class="star" x="{x}" y="{y}" width="1" height="1" fill="{DIM}" '
        f'style="animation-delay:-{(i * 7 % 8) * 0.3:.1f}s"/>'
        for i, (x, y) in enumerate(_STARS)
    )
    body = [
        _style(css),
        stars,
        _grass(GROUND, TITLE_H - GROUND),
        sprite(SPRITES["peony"], PALETTE, 8, GROUND - 10),
        sprite(SPRITES["carn"], PALETTE, 28, GROUND - 8),
        sprite(SPRITES["leaf"], PALETTE, 50, GROUND - 4),
        sprite(SPRITES["leaf"], PALETTE, 212, GROUND - 4),
        sprite(SPRITES["carn"], PALETTE, 222, GROUND - 8),
        sprite(SPRITES["peony"], PALETTE, 234, GROUND - 10),
        sprite(cup, PALETTE, cup_x, cup_y),
        steam,
        _centered(big, 10, RED_SOFT, 3),
        _centered(sub, 37, MATCHA),
        f'<g class="blink">{_centered(start, 50, LABEL)}</g>',
        petals,
    ]
    return canvas(W, TITLE_H, "".join(body), SCALE, f"{big} {sub} {start}")


# ---------- dialogue intro ----------

INTRO_LINES = [
    ("software engineer & research assistant.", TEXT),
    ("i try a little of everything: it helps me", LABEL),
    ("see problems from more angles.", LABEL),
    ("i like tech that helps people.", LABEL),
    ("Asunción, PY", MATCHA),
]


def build_intro() -> str:
    h = 72
    face = SPRITES["face"]
    fw, fh = len(face[0]), len(face)
    k = 2  # portrait scale
    frame_w, frame_h = fw * k + 6, fh * k + 6
    fx, fy = 7, (h - frame_h) // 2
    col = fx + frame_w + 4
    parts = [
        window(fx, fy, frame_w, frame_h, MATCHA, PALETTE["D"]),
        sprite(face, FACE_PALETTE, fx + 3, fy + 3, k),
        text("MAJO", col, 7, RED_SOFT),
    ]
    for i, (line, color) in enumerate(INTRO_LINES):
        parts.append(text(line, col, 19 + i * 10, color))
    parts.append(
        f'<g class="blink">{text("▶", RIGHT - text_width("▶"), h - 15, RED_SOFT)}</g>'
    )
    css = ".blink{animation:blink 1s steps(1) infinite}@keyframes blink{50%{opacity:0}}"
    title = "MAJO: " + " ".join(line for line, _ in INTRO_LINES)
    return canvas(W, h, _style(css) + panel(W, h, RED, "".join(parts)), SCALE, title)


# ---------- quest log ----------

MAIN_QUEST = "MAIN: decentralized traffic lights"
MAIN_LINES = [
    ("SUMO + fuzzy logic + PSO + BlockDAG", LABEL),
    ("2000 sensors in 67.6s · ~1s confirms", GOLD),
    ("<$0.000012/report · >60% lower latency", GOLD),
]
DONE = ("thesis done", "✓", "· CONACYT project ongoing")
ACCEPTED = "★ ACCEPTED: 1st author · Springer Nature (Q2)"
PAPER = ("accepted for publication in SN Computer Science "
         "(Springer Nature, Q2): From Sensing to Signal Actuation: "
         "A Multi-Rate System for Adaptive Urban Traffic Control")
SIDE_QUESTS = [
    "SIDE: ERP dashboards, KPIs & reports",
    "SIDE: newspaper CMS analytics",
    "SIDE: face recognition (AdaFace)",
]
LOCKED = "???: next to bloom..."


def build_quests() -> str:
    h = 136
    col = LEFT + 10
    parts = [
        text("QUEST LOG", LEFT, 7, MATCHA),
        sprite(SPRITES["leaf"], PALETTE, LEFT + text_width("QUEST LOG") + 4, 8),
        sprite(SPRITES["note"], PALETTE, RIGHT - len(SPRITES["note"][0]), 7),
        sprite(SPRITES["star"], PALETTE, LEFT, 21),
        text(MAIN_QUEST, col, 20, RED_SOFT),
    ]
    y = 30
    for line, color in MAIN_LINES:
        parts.append(text(line, col, y, color))
        y += 10
    x = col
    parts.append(text(DONE[0], x, y, MATCHA))
    x += text_width(DONE[0]) + 4
    parts.append(sprite(CHECK, PALETTE, x, y + 2))
    x += len(CHECK[0]) + 4
    parts.append(text(DONE[2], x, y, MATCHA))
    y += 10
    parts.append(text(ACCEPTED, col, y, GOLD))
    y += 15
    for quest in SIDE_QUESTS:
        parts.append(sprite(SPRITES["heart"], PALETTE, LEFT, y + 1))
        parts.append(text(quest, col, y, TEXT))
        y += 12
    parts.append(_rect(LEFT, y + 1, 7, 6, DIM))
    parts.append(_rect(LEFT + 2, y + 3, 3, 2, PAGE_BG))
    parts.append(text(LOCKED, col, y, DIM))
    title = " ".join(
        ["QUEST LOG:", "★", MAIN_QUEST, *(line for line, _ in MAIN_LINES), " ".join(DONE),
         f"{ACCEPTED} ({PAPER})"]
        + [f"♥ {q}" for q in SIDE_QUESTS] + [LOCKED]
    )
    return canvas(W, h, panel(W, h, MATCHA, "".join(parts)), SCALE, title)


# ---------- inventory ----------

ITEMS = [
    ("PY", "Python", RED), ("TS", "TypeScript", TEXT),
    ("JS", "JavaScript", GOLD), ("REACT", "React & React Native", MIKU),
    ("TAILWND", "Tailwind CSS", MATCHA), ("SQL", "PostgreSQL", PINK),
    ("FASTAPI", "FastAPI", MATCHA), ("FLASK", "Flask", TEXT),
    ("DKR", "Docker", MIKU), ("JAVA", "Java", RED_SOFT),
]


SLOTS = 10


def build_inventory() -> str:
    h = 70
    slot_w, slot_h, gap = 46, 20, 6
    parts = [text("INVENTORY", LEFT, 7, RED_SOFT)]
    count = f"{len(ITEMS)}/{SLOTS}"
    parts.append(text(count, RIGHT - text_width(count), 7, MUTED))
    for i in range(SLOTS):  # spare slots stay empty, like a real inventory
        sx = LEFT + (i % 5) * (slot_w + gap)
        sy = 19 + (i // 5) * (slot_h + 4)
        parts.append(window(sx, sy, slot_w, slot_h, PALETTE["h"], PALETTE["D"]))
        if i < len(ITEMS):
            short, _, color = ITEMS[i]
            parts.append(_centered(short, sy + 7, color, 1, sx, sx + slot_w))
    title = "INVENTORY: " + ", ".join(name for _, name, _ in ITEMS)
    return canvas(W, h, panel(W, h, RED, "".join(parts)), SCALE, title)


# ---------- status screen (brewing info) ----------

STATUS_ROWS = [
    ("star", "CLASS", ["software engineer", "research assistant"], TEXT),
    ("leaf", "QUEST", ["smart, decentralized traffic control"], GOLD),
    ("sprout", "FUEL", ["matcha · tea · meditation"], MATCHA),
    ("carn", "BLOOMS", ["peonies · carnations"], PINK),
    ("heart", "COLOURS", ["red · black"], RED_SOFT),
    ("note", "COMFORT CHARACTERS", ["kuromi · hatsune miku"], MIKU),
]
HAIR_NOTE = "# hair: red since 2023"


def _comfort(x: int, y: int) -> list[str]:
    """kuromi with her bow, hatsune miku with a leek and bouncing teal notes."""
    out = [text("kuromi", x, y, PINK)]
    x += text_width("kuromi") + 3
    out.append(sprite(SPRITES["bow"], PALETTE, x, y))
    x += len(SPRITES["bow"][0]) + 4
    out.append(text("·", x, y, MUTED))
    x += text_width("·") + 4
    out.append(text("hatsune miku", x, y, MIKU))
    x += text_width("hatsune miku") + 3
    out.append(sprite(SPRITES["leek"], PALETTE, x, y - 1))
    x += len(SPRITES["leek"][0]) + 3
    for i in range(2):
        out.append(f'<g class="bop" style="animation-delay:-{i * 0.4:.1f}s">'
                   f'{sprite(SPRITES["note"], PALETTE, x + i * 9, y)}</g>')
    return out


def build_status() -> str:
    h = 134
    label_x = LEFT + 14
    value_x = label_x + max(text_width(lbl) for _, lbl, _, _ in STATUS_ROWS[:-1]) + 6
    parts = [
        text("STATUS", LEFT, 7, RED_SOFT),
        text("~ brewing info ~", RIGHT - text_width("~ brewing info ~"), 7, MUTED),
        _rect(LEFT, 18, RIGHT - LEFT, 1, PALETTE["h"]),
    ]
    y = 24
    for icon, label, values, color in STATUS_ROWS:
        art = SPRITES[icon]
        ix = LEFT + (11 - len(art[0])) // 2
        parts.append(sprite(art, PALETTE, ix, y + (7 - len(art)) // 2))
        parts.append(text(label, label_x, y, LABEL))
        if label == "COMFORT CHARACTERS":  # label on its own line, characters below it
            parts.extend(_comfort(value_x, y + 11))
            continue
        for i, value in enumerate(values):
            parts.append(text(value, value_x, y + i * 10, color))
        if label == "COLOURS":
            parts.append(text(HAIR_NOTE, value_x + text_width(values[0]) + 8, y, DIM))
        y += 10 * len(values) + 4
    cup = SPRITES["cup"]
    parts.append(sprite(cup, PALETTE, RIGHT - len(cup[0]), h - len(cup) - 7))
    title = "STATUS (brewing info): " + "; ".join(
        f"{label.lower()}: {', '.join(values)}" for _, label, values, _ in STATUS_ROWS
    ) + f" ({HAIR_NOTE[2:]})"
    css = ".bop{animation:bop .8s steps(1) infinite}@keyframes bop{50%{transform:translateY(-2px)}}"
    return canvas(W, h, _style(css) + panel(W, h, MATCHA, "".join(parts)), SCALE, title)


# ---------- cartridge shelf ----------

GAMES = [
    ("YAKUZA", "Yakuza / Like a Dragon", RED),
    ("HADES I+II", "Hades I & II", RED_SOFT),
    ("HOLLOW K.", "Hollow Knight", LABEL),
    ("STARDEW", "Stardew Valley", MATCHA),
    ("OUTER W.", "Outer Wilds", GOLD),
]
CART_W, CART_H = 66, 30


def _cartridge(x: int, y: int, label: str, color: str) -> str:
    body, rim = PALETTE["L"], PALETTE["S"]
    parts = [
        _rect(x + 1, y + 1, CART_W, CART_H, "#000000"),
        _rect(x, y, CART_W, CART_H, rim),
        _rect(x + 1, y + 1, CART_W - 2, CART_H - 2, body),
        _rect(x + 4, y, CART_W - 8, 2, body),           # grip notch on top
    ]
    for i in range(3):                                   # grip ridges
        parts.append(_rect(x + 8 + i * 4, y + 3, 2, 1, rim))
    parts.append(_rect(x + 3, y + 6, CART_W - 6, 16, color))
    parts.append(_rect(x + 3, y + 6, CART_W - 6, 1, PALETTE["W"]))  # sticker shine
    parts.append(_centered(label, y + 11, PAGE_BG, 1, x + 3, x + CART_W - 3))
    parts.append(_rect(x + 14, y + CART_H - 4, CART_W - 28, 2, PAGE_BG))
    return "".join(parts)


def _plank(y: int) -> str:
    return _rect(LEFT - 2, y, RIGHT - LEFT + 4, 2, MATCHA_DARK) + _rect(LEFT - 2, y + 2, RIGHT - LEFT + 4, 2, PALETTE["h"])


def build_shelf() -> str:
    h = 102
    gap = (RIGHT - LEFT - 3 * CART_W) // 2
    row1, row2 = 20, 60
    parts = [text("FAVOURITE GAMES", LEFT, 7, PINK)]
    for i, (label, _, color) in enumerate(GAMES[:3]):
        parts.append(_cartridge(LEFT + i * (CART_W + gap), row1, label, color))
    parts.append(_plank(row1 + CART_H + 2))
    for i, (label, _, color) in enumerate(GAMES[3:]):
        parts.append(_cartridge(LEFT + i * (CART_W + gap), row2, label, color))
    # the third spot on the lower shelf: a cup of tea and a peony
    spot = LEFT + 2 * (CART_W + gap)
    base = row2 + CART_H + 2
    parts.append(sprite(SPRITES["cup"], PALETTE, spot + 8, base - len(SPRITES["cup"])))
    parts.append(sprite(SPRITES["peony"], PALETTE, spot + 38, base - len(SPRITES["peony"])))
    parts.append(_plank(base))
    title = "FAVOURITE GAMES: " + ", ".join(name for _, name, _ in GAMES)
    return canvas(W, h, panel(W, h, PINK, "".join(parts)), SCALE, title)


# ---------- footer and divider ----------

def build_footer() -> str:
    h, ground = 34, 28
    line = "thanks for visiting ~ have a cup of tea"
    cat = SPRITES["cat"]
    css = (".crawl{animation:crawl 24s steps(96) infinite}"
           f"@keyframes crawl{{from{{transform:translateX(0)}}to{{transform:translateX({W - 64}px)}}}}")
    parts = [
        _style(css),
        _grass(ground, h - ground),
        sprite(SPRITES["peony"], PALETTE, 14, ground - 10),
        sprite(SPRITES["leaf"], PALETTE, 28, ground - 4),
        sprite(SPRITES["carn"], PALETTE, W - 26, ground - 8),
        sprite(SPRITES["leaf"], PALETTE, W - 34, ground - 4),
        _centered(line, 6, LABEL),
        sprite(SPRITES["heart"], PALETTE, (W - 7) // 2, 18),
        f'<g class="crawl">{sprite(cat, PALETTE, 32, ground - len(cat))}</g>',
    ]
    return canvas(W, h, "".join(parts), SCALE, f"{line} ♥")


def build_divider() -> str:
    h, ground = 12, 10
    flowers = ["tulip", "sprout", "bloom", "bud"]
    parts = [_grass(ground, h - ground)]
    for i, x in enumerate(range(9, W - 6, 22)):
        name = flowers[i % len(flowers)]
        parts.append(sprite(SPRITES[name], PALETTE, x, ground - 4, 1))
        if i % 3 == 1:
            parts.append(sprite(SPRITES["leaf"], PALETTE, x + 10, ground - 4))
    return canvas(W, h, "".join(parts), SCALE, "grass and flowers")


# ---------- link buttons ----------

BUTTONS = {
    "btn-linkedin.svg": ("LINKEDIN", MATCHA),
    "btn-email.svg": ("EMAIL", PINK),
    "btn-spotify.svg": ("SPOTIFY", MIKU),
    "btn-steam.svg": ("STEAM", RED_SOFT),
    "btn-paper.svg": ("▶ READ THE PAPER", GOLD),
}


def build_button(label: str, border: str) -> str:
    w, h = text_width(label) + 20, 17
    body = (window(0, 0, w - 1, h - 1, border)
            + text(label, (w - text_width(label)) // 2, 5, TEXT))
    return canvas(w, h, body, SCALE, f"{label} link button")


SCENES = {
    "title.svg": build_title,
    "intro.svg": build_intro,
    "quests.svg": build_quests,
    "status.svg": build_status,
    "inventory.svg": build_inventory,
    "shelf.svg": build_shelf,
    "footer.svg": build_footer,
    "divider.svg": build_divider,
    **{name: (lambda l=label, c=color: build_button(l, c)) for name, (label, color) in BUTTONS.items()},
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=REPO / "assets")
    args = parser.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    for name, build in SCENES.items():
        (args.out / name).write_text(build(), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
