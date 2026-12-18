"""Small SVG helpers shared by all cards."""

import unicodedata

from garden.palette import CARD_BG, RED_SOFT

FONT_STACK = "-apple-system, Segoe UI, Noto Sans, Noto Sans JP, sans-serif"


def escape(text: str) -> str:
    """Escape text for use in SVG element content or attribute values."""
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def truncate(text: str, n: int) -> str:
    """Shorten text to at most n characters, marking the cut with an ellipsis."""
    if len(text) <= n:
        return text
    return text[: n - 1] + "…"


def _units(ch: str) -> int:
    return 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1


def fit(text: str, max_units: int) -> str:
    """Shorten text to max_units display width (wide CJK chars count 2), adding an ellipsis."""
    if sum(_units(c) for c in text) <= max_units:
        return text
    out, used = "", 0
    for ch in text:
        if used + _units(ch) > max_units - 1:
            break
        out += ch
        used += _units(ch)
    return out + "…"


def card(width: int, height: int, body: str, title: str) -> str:
    """Return a standalone SVG card with a rounded background, title and body markup."""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="{escape(title)}">'
        f"<style>text{{font-family:{FONT_STACK};}}</style>"
        f'<rect x="0" y="0" width="{width}" height="{height}" rx="12" ry="12" fill="{CARD_BG}"/>'
        f'<text x="20" y="32" font-size="16" font-weight="600" fill="{RED_SOFT}">'
        f"{escape(title)}</text>"
        f"{body}"
        "</svg>"
    )
