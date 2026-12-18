import xml.etree.ElementTree as ET

from garden.svg import card, escape, truncate, fit


def test_escape_handles_markup_and_ampersand():
    assert escape("Tea & <Miku>") == "Tea &amp; &lt;Miku&gt;"


def test_escape_handles_double_quote():
    assert escape('say "hi"') == "say &quot;hi&quot;"


def test_truncate_adds_ellipsis():
    out = truncate("a" * 40, 28)
    assert len(out) == 28
    assert out.endswith("…")


def test_truncate_short_text_unchanged():
    assert truncate("short", 28) == "short"


def test_card_is_standalone_svg_that_parses():
    out = card(400, 200, "<text>hi</text>", "Title & <x>")
    assert out.startswith("<svg")
    root = ET.fromstring(out)
    assert root.tag == "{http://www.w3.org/2000/svg}svg"
    assert root.get("viewBox") is not None


def test_fit_ascii_matches_truncate():
    assert fit("a" * 40, 28) == truncate("a" * 40, 28)
    assert fit("short", 28) == "short"


def test_fit_counts_wide_chars_as_two():
    assert fit("メルト", 6) == "メルト"
    assert fit("メルト", 5) == "メル…"


def test_fit_cuts_long_japanese_title():
    out = fit("あ" * 20, 28)
    assert out.endswith("…")
    assert out == "あ" * 13 + "…"
