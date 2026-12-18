"""Small SVG helpers shared by all cards."""

import unicodedata


def escape(text: str) -> str:
    """Escape text for use in SVG element content or attribute values."""
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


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
