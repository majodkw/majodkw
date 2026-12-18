import io
import xml.etree.ElementTree as ET

from PIL import Image

from garden.font import GLYPHS, HEIGHT
from garden.palette import CARD_BG, PAGE_BG, RED
from garden.pixel import (
    SPRITE_PALETTES,
    PALETTE,
    SPRITES,
    canvas,
    fit_width,
    panel,
    png_image,
    try_pixelate,
    pixelate,
    sprite,
    text,
    text_width,
    window,
)

MIKU_BORDER = "#39C5BB"
NS = "{http://www.w3.org/2000/svg}"


def parse(fragment: str) -> ET.Element:
    return ET.fromstring(f'<svg xmlns="http://www.w3.org/2000/svg">{fragment}</svg>')


def lit(ch: str) -> int:
    return sum(row.count("#") for row in GLYPHS[ch])


def test_every_printable_ascii_char_has_a_glyph_of_consistent_height():
    for code in range(32, 127):
        rows = GLYPHS[chr(code)]
        assert len(rows) == HEIGHT, repr(chr(code))
        assert len({len(r) for r in rows}) == 1, repr(chr(code))
        assert set("".join(rows)) <= {"#", "."}, repr(chr(code))


def test_extra_symbols_have_glyphs():
    for ch in "·~…♪♥★▶":
        assert len(GLYPHS[ch]) == HEIGHT


def test_text_is_only_rects():
    root = parse(text("A", 0, 0, RED))
    tags = {el.tag for el in root.iter()} - {f"{NS}svg", f"{NS}g"}
    assert tags == {f"{NS}rect"}


def test_text_uses_the_given_colour():
    assert f'fill="{RED}"' in text("A", 0, 0, RED)


def test_unknown_chars_fall_back_to_one_text_element():
    root = parse(text("メルト", 0, 0, RED, scale=2))
    texts = root.findall(f".//{NS}text")
    assert len(texts) == 1
    assert texts[0].text == "メルト"
    assert texts[0].get("font-size") == "14"


def test_horizontal_runs_are_merged():
    for ch in "_—":
        rects = parse(text(ch, 0, 0, RED)).findall(f".//{NS}rect")
        assert len(rects) < lit(ch)


def test_text_width():
    assert text_width("HI", 1) == 11
    assert text_width("HI", 3) == 33
    assert text_width("") == 0


def test_text_scale_multiplies_rect_size():
    rects = parse(text("_", 10, 20, RED, scale=3)).findall(f".//{NS}rect")
    assert len(rects) == 1
    r = rects[0]
    assert (r.get("x"), r.get("width"), r.get("height")) == ("10", "15", "3")


def test_sprite_skips_transparent_and_merges_runs():
    out = sprite(["RR.G", "...."], {"R": "#f00", "G": "#0f0"}, 1, 2, scale=2)
    rects = parse(out).findall(f".//{NS}rect")
    got = sorted((r.get("x"), r.get("y"), r.get("width"), r.get("fill")) for r in rects)
    assert got == [("1", "2", "4", "#f00"), ("7", "2", "2", "#0f0")]


def test_all_sprites_use_known_palette_letters_and_are_rectangular():
    names = {"cup", "peony", "carn", "leaf", "bow", "note", "cat", "heart",
             "star", "sprout", "bud", "tulip", "bloom", "face"}
    assert names <= set(SPRITES)
    for name, rows in SPRITES.items():
        pal = SPRITE_PALETTES.get(name, PALETTE)
        assert len({len(r) for r in rows}) == 1, name
        assert set("".join(rows)) <= set(pal) | {"."}, name
        parse(sprite(rows, pal, 0, 0, 2))


def test_window_has_shadow_border_inner_line_fill_and_corner_notches():
    rects = parse(window(4, 4, 30, 20, RED)).findall(f".//{NS}rect")
    fills = [r.get("fill") for r in rects]
    assert fills[:4] == ["#000000", RED, PAGE_BG, CARD_BG]
    assert fills[4:].count(RED) == 4


def test_canvas_parses_and_has_size_title_and_crisp_edges():
    out = canvas(100, 40, text("HI", 2, 2, RED), 3, "Majo & <tea>")
    root = ET.fromstring(out)
    assert root.get("width") == "300" and root.get("height") == "120"
    assert root.get("viewBox") == "0 0 100 40"
    assert root.get("shape-rendering") == "crispEdges"
    assert root.find(f"{NS}title").text == "Majo & <tea>"
    assert f'fill="{PAGE_BG}"' in out


def test_pixelate_returns_square_png():
    buf = io.BytesIO()
    Image.new("RGB", (120, 60), (229, 36, 59)).save(buf, "JPEG")
    out = pixelate(buf.getvalue(), size=24, colors=8)
    assert out[:8] == b"\x89PNG\r\n\x1a\n"
    img = Image.open(io.BytesIO(out))
    assert img.size == (24, 24)


def test_pixelate_accepts_width_height_tuple_with_cover_crop():
    buf = io.BytesIO()
    img = Image.new("RGB", (460, 215), (229, 36, 59))
    img.paste((0, 0, 255), (0, 0, 40, 215))  # blue strip on the far left
    img.save(buf, "JPEG")
    out = pixelate(buf.getvalue(), size=(32, 15), colors=8)
    assert out[:8] == b"\x89PNG\r\n\x1a\n"
    small = Image.open(io.BytesIO(out)).convert("RGB")
    assert small.size == (32, 15)
    # 460x215 is already ~32:15, so the left strip survives the crop
    r, g, b = small.getpixel((0, 7))
    assert b > r


def test_pixelate_int_size_still_square():
    buf = io.BytesIO()
    Image.new("RGB", (460, 215), (1, 2, 3)).save(buf, "JPEG")
    assert Image.open(io.BytesIO(pixelate(buf.getvalue(), 16))).size == (16, 16)


def test_fit_width_shortens_to_pixel_budget():
    assert fit_width("python", 100) == "python"
    out = fit_width("x" * 40, 60)
    assert out.endswith("…") and text_width(out) <= 60
    assert text_width(fit_width("x" * 40, 60)[:-1] + "x…") > 60  # longest that fits
    cjk = fit_width("あ" * 30, 60)
    assert cjk.endswith("…") and text_width(cjk) <= 60


def test_png_image_embeds_pixelated_data_uri():
    el = parse(png_image(b"\x89PNGfake", 2, 3, 24, 24)).find(f"{NS}image")
    assert el.get("href").startswith("data:image/png;base64,")
    assert el.get("image-rendering") == "pixelated"
    assert "image-rendering:pixelated" in el.get("style")
    assert (el.get("x"), el.get("y"), el.get("width"), el.get("height")) == ("2", "3", "24", "24")


def test_try_pixelate_returns_none_for_bad_bytes():
    assert try_pixelate(b"not an image", 24) is None
    assert try_pixelate(None, 24) is None
    buf = io.BytesIO()
    Image.new("RGB", (30, 30), (1, 2, 3)).save(buf, "JPEG")
    assert try_pixelate(buf.getvalue(), 24)[:4] == b"\x89PNG"


def test_panel_is_a_full_canvas_window_with_clipped_content():
    out = panel(130, 48, MIKU_BORDER, text("HI", 8, 7, RED))
    root = parse(out)
    clip = root.find(f".//{NS}clipPath/{NS}rect")
    assert (clip.get("x"), clip.get("y"), clip.get("width"), clip.get("height")) == ("2", "2", "125", "43")
    g = [el for el in root.iter(f"{NS}g") if el.get("clip-path")]
    assert len(g) == 1 and g[0].find(f"{NS}g") is not None
    assert out.startswith(window(0, 0, 129, 47, MIKU_BORDER))


def test_fallback_text_spacing_matches_measured_width():
    t = parse(text("あい", 0, 0, RED, scale=2)).find(f".//{NS}text")
    assert t.get("letter-spacing") == "2"
    assert text_width("あい", 2) == 2 * (7 + 1) * 2 - 2
