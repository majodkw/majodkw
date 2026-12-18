from garden.svg import escape, fit


def test_escape_handles_markup_and_ampersand():
    assert escape("Tea & <Miku>") == "Tea &amp; &lt;Miku&gt;"


def test_escape_handles_double_quote():
    assert escape('say "hi"') == "say &quot;hi&quot;"


def test_fit_ascii_matches_truncate():
    out = fit("a" * 40, 28)
    assert len(out) == 28 and out.endswith("…")
    assert fit("short", 28) == "short"


def test_fit_counts_wide_chars_as_two():
    assert fit("メルト", 6) == "メルト"
    assert fit("メルト", 5) == "メル…"


def test_fit_cuts_long_japanese_title():
    out = fit("あ" * 20, 28)
    assert out.endswith("…")
    assert out == "あ" * 13 + "…"
