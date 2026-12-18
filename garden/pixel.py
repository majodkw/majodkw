"""Pixel-art kit: bitmap text, sprites, RPG windows and pixelated images.

Everything is drawn as crisp SVG <rect>s. Coordinates are in output
units; `scale` is the size of one art pixel in those units.
Pillow is used only by `pixelate` (album and game art).
"""

import base64
import io

from garden.font import GLYPHS, HEIGHT
from garden.palette import (
    CARD_BG, MATCHA, MATCHA_DARK, MIKU, PAGE_BG, PINK, RED, RED_SOFT,
)
from garden.svg import escape, fit

# Sprite palette letters ("." is transparent). Core colours come from
# garden.palette; the rest are the supporting tones of the approved mockup.
PALETTE: dict[str, str] = {
    "K": PAGE_BG,
    "k": CARD_BG,
    "D": "#1C2A17",   # deep moss
    "R": RED,
    "r": RED_SOFT,
    "P": PINK,
    "p": "#FFD1DC",   # skin / pale pink
    "G": MATCHA,
    "g": MATCHA_DARK,
    "h": "#3D5229",   # soil green
    "W": "#F5EFE6",   # porcelain
    "w": "#C9C1B4",   # porcelain shade
    "S": "#8B949E",
    "M": MIKU,
    "B": "#000000",
    "Y": "#FFD166",
    "L": "#6E7681",
    "T": "#7A1D2C",   # wine
    # portrait: warm tan skin, cherry-cola hair
    "t": "#C68B59",   # tan
    "n": "#A86F45",   # tan shade
    "e": "#D9776A",   # blush on tan
    "c": "#4A0E1C",   # cherry cola, dark
    "C": "#7A1A2E",   # cherry cola
    "H": "#B3263F",   # cherry gloss
}

_FALLBACK_W = 7  # advance-less width of one character without a glyph


def _rect(x: int, y: int, w: int, h: int, fill: str | None = None) -> str:
    f = f' fill="{fill}"' if fill else ""
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}"{f}/>'


def _runs(row: str):
    """Yield (start, length, char) for each run of identical non-'.' chars."""
    i = 0
    while i < len(row):
        ch = row[i]
        j = i
        while j < len(row) and row[j] == ch:
            j += 1
        if ch != ".":
            yield i, j - i, ch
        i = j


def _char_width(ch: str) -> int:
    glyph = GLYPHS.get(ch)
    return len(glyph[0]) if glyph else _FALLBACK_W


def text_width(s: str, scale: int = 1) -> int:
    if not s:
        return 0
    return (sum(_char_width(c) for c in s) + len(s) - 1) * scale


def text(s: str, x: int, y: int, color: str, scale: int = 1) -> str:
    """Bitmap text with its top-left at (x, y); cap height is 7*scale."""
    rects: list[str] = []
    fallback: list[str] = []
    pending = ""  # consecutive glyph-less characters
    pending_x = cx = x

    def flush() -> None:
        nonlocal pending
        if pending:
            fallback.append(
                f'<text x="{pending_x}" y="{y + 7 * scale}" fill="{color}" '
                f'font-family="system-ui,-apple-system,Segoe UI,sans-serif" '
                f'font-weight="bold" font-size="{7 * scale}" '
                f'letter-spacing="{scale}">{escape(pending)}</text>'
            )
            pending = ""

    for ch in s:
        glyph = GLYPHS.get(ch)
        if glyph is None:
            if not pending:
                pending_x = cx
            pending += ch
        else:
            flush()
            for j, row in enumerate(glyph):
                for i, n, _ in _runs(row):
                    rects.append(_rect(cx + i * scale, y + j * scale, n * scale, scale))
        cx += (_char_width(ch) + 1) * scale
    flush()
    body = f'<g fill="{color}">{"".join(rects)}</g>' if rects else ""
    return body + "".join(fallback)


def sprite(rows: list[str], palette: dict[str, str], x: int, y: int,
           scale: int = 1) -> str:
    out = []
    for j, row in enumerate(rows):
        for i, n, ch in _runs(row):
            out.append(_rect(x + i * scale, y + j * scale, n * scale, scale, palette[ch]))
    return "".join(out)


def window(x: int, y: int, w: int, h: int, border: str, fill: str = CARD_BG,
           scale: int = 1) -> str:
    """Chunky RPG window: drop shadow, border, dark inner line, notched corners."""
    s = scale
    parts = [
        _rect(x + s, y + s, w, h, "#000000"),
        _rect(x, y, w, h, border),
        _rect(x + s, y + s, w - 2 * s, h - 2 * s, PAGE_BG),
        _rect(x + 2 * s, y + 2 * s, w - 4 * s, h - 4 * s, fill),
    ]
    for cx, cy in ((x + s, y + s), (x + w - 2 * s, y + s),
                   (x + s, y + h - 2 * s), (x + w - 2 * s, y + h - 2 * s)):
        parts.append(_rect(cx, cy, s, s, border))
    return "".join(parts)


def panel(w: int, h: int, border: str, body: str) -> str:
    """A window filling a w×h canvas (room for its shadow), with `body` clipped to the inside."""
    return (
        window(0, 0, w - 1, h - 1, border)
        + f'<clipPath id="inside">{_rect(2, 2, w - 5, h - 5)}</clipPath>'
        + f'<g clip-path="url(#inside)">{body}</g>'
    )


def canvas(w: int, h: int, body: str, scale: int, title: str) -> str:
    """Standalone SVG: a w×h pixel scene shown at w*scale × h*scale."""
    t = escape(title)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w * scale}" '
        f'height="{h * scale}" viewBox="0 0 {w} {h}" shape-rendering="crispEdges" '
        f'role="img" aria-label="{t}"><title>{t}</title>'
        f'{_rect(0, 0, w, h, PAGE_BG)}{body}</svg>'
    )


def pixelate(jpeg: bytes, size: int | tuple[int, int] = 24, colors: int = 16) -> bytes:
    """Cover-crop to `size` (an int means square), shrink with BOX, cut to `colors`; PNG bytes."""
    from PIL import Image, ImageOps

    dims = (size, size) if isinstance(size, int) else (int(size[0]), int(size[1]))
    img = Image.open(io.BytesIO(jpeg)).convert("RGB")
    img = ImageOps.fit(img, dims, method=Image.Resampling.BOX)
    img = img.quantize(colors=colors)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


def try_pixelate(data: bytes | None, size: int | tuple[int, int]) -> bytes | None:
    """`pixelate`, but None for missing or undecodable images (a bad image never fails a card)."""
    if not data:
        return None
    try:
        return pixelate(data, size)
    except Exception:
        return None


def png_image(png: bytes, x: int, y: int, w: int, h: int) -> str:
    """Embed PNG bytes as a crisp, nearest-neighbour scaled data-URI <image>."""
    uri = "data:image/png;base64," + base64.b64encode(png).decode()
    return (
        f'<image href="{uri}" x="{x}" y="{y}" width="{w}" height="{h}" '
        'preserveAspectRatio="none" image-rendering="pixelated" '
        'style="image-rendering:pixelated"/>'
    )


def fit_width(s: str, max_px: int, scale: int = 1) -> str:
    """Shorten s with svg.fit until its bitmap width is at most max_px."""
    if text_width(s, scale) <= max_px:
        return s
    n = 2 * len(s)
    out = fit(s, n)
    while n > 1 and text_width(out, scale) > max_px:
        n -= 1
        out = fit(s, n)
    return out


SPRITES: dict[str, list[str]] = {
    "cup": [
        "....................",
        "...WWWWWWWWWWWWW....",
        "..WGGGGGGGGGGGGGW...",
        "..WGGGGGGGGGGGGGWWW.",
        "..WwWWWWWWWWWWWwW..W",
        "..WWWWWRWWWRWWWWW..W",
        "..WWWWRRRWRRRWWWW..W",
        "..WWWWRRRRRRRWWWWWW.",
        "...WWWWRRRRRWWWWW...",
        "...WWWWWRRRWWWWWW...",
        "....WWWWWRWWWWWW....",
        ".....wWWWWWWWWWw....",
        "...wwwwwwwwwwwwwww..",
        "....wwwwwwwwwwwww...",
    ],
    "peony": [
        "...PP.PP...",
        "..PrrPrrP..",
        ".PrRRrRRrP.",
        ".PrRRRRRrP.",
        "..PrRRRrP..",
        "...PPrPP...",
        ".gg..g..gg.",
        "..ggggggg..",
        ".....g.....",
        ".....g.....",
    ],
    "carn": [
        "..R.R.R..",
        ".RrRrRrR.",
        "..RrRrR..",
        "...RRR...",
        "....g....",
        "..g.g....",
        "...gg....",
        "....g....",
    ],
    "leaf": ["..gG", ".gGG", "gGG.", "gG.."],
    # original nod to Kuromi: black bow, tiny white skull, pink shine
    "bow": [
        ".LL.........LL.",
        "LBBL..WWW..LBBL",
        "LPBBLWBWBWLBBPL",
        "LBBBBWWWWWBBBBL",
        "LBBBL.W.W.LBBBL",
        "LBBL.......LBBL",
        ".LL.........LL.",
    ],
    # Miku-teal eighth note
    "note": ["...MMM", "...M.M", "...M.M", "...M..", ".MMM..", "MMMM..", ".MM..."],
    # the caterpillar
    "cat": [
        "......g.g..",
        "......RR...",
        ".GG.GGRRR..",
        "GGGGGGRWRR.",
        "GgGgGgRRRR.",
        ".G.G.G.G.G.",
    ],
    "heart": [".RR.RR.", "RrRRRRR", "RRRRRRR", ".RRRRR.", "..RRR..", "...R..."],
    "star": ["..Y..", ".YYY.", "YYYYY", ".YYY.", "..Y.."],
    "sprout": [".G.G.", "..G..", "..g..", ".hhh."],
    "bud": [".GgG.", "GgggG", ".GgG.", "..g..", ".hhh."],
    "tulip": ["R.R.R", "RrRrR", ".RRR.", "..g..", ".hhh."],
    "bloom": [".PRP.", "PRrRP", ".PRP.", "..g..", ".hhh."],
    # original portrait (1 art pixel = 1 unit): tan skin, wavy cherry-cola hair
    # past the shoulders, matcha top
    "face": [
        ".........cccccccccc.........",
        "......ccCCCCCCCCCCCCcc......",
        ".....cCCCHHCCCCCCHCCCCc.....",
        "....cCCHHCCCCCCCCCHHCCCc....",
        "...cCCHCCCCCCCCCCCCCHCCCc...",
        "..cCCHCcCCCCCCCCCCCCCcCCCc..",
        "..cCCccCCCCCCcCCCCCCCCcCCc..",
        ".cCHHCCCCCCCCCCCCCCCCCCHHCc.",
        ".cHHCCccCHCCCccCCCHCccCCHHc.",
        "..cCCcccCCCCcttcCCCCcccCCc..",
        ".cCccccCCCCcttttcCCCCccccCc.",
        "ccccccCCcCcttttttcCcCCcccccc",
        ".cccCCCHcnttttttttncHCCCccc.",
        "...cCHHCntBWttttBWtnCHHCc...",
        "....cCCCntBBttttBBtnCCCc....",
        "...cCCccttBBttttBBttccCCc...",
        "..cCCcccteetttttteetcccCCc..",
        ".cCccccCtttttrrtttttCccccCc.",
        "ccccccCCnttttttttttnCCcccccc",
        ".cccCCCHcnttttttttncHCCCccc.",
        "...cCHHCccnnttttnnccCHHCc...",
        "....cCCCcccCnttnCcccCCCc....",
        "...cCCccccCCnnnnCCccccCCc...",
        "..cCCccccCCCnnnnCCCccccCCc..",
        ".cCccccCCCHGGnnGGHCCCccccCc.",
        "ccccccCCHGGGGnnGGGGHCCcccccc",
        ".cccCCCGGGGGGGGGGGGGGCCCccc.",
        "...cCHHGGGGGGGGGGGGGGHHCc...",
        "....cCCGGGGGGGGGGGGGGCCc....",
        "...cCCcGGGGGGGGGGGGGGcCCc...",
        "..cCCccGGGGGGGGGGGGGGccCCc..",
        ".ccccccGGGGGGGGGGGGGGcccccc.",
        "..gGcGGGGGGGGGGGGGGGGGGcGg..",
        "..gGGGGGGGGGGGGGGGGGGGGGGg..",
        "..gGGGGGGGGGGGGGGGGGGGGGGg..",
        "..gGGGGGGGGGGGGGGGGGGGGGGg..",
    ],
}
