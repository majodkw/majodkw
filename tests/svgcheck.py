"""Shared assertions for the pixel cards."""
import xml.etree.ElementTree as ET

NS = "{http://www.w3.org/2000/svg}"
GLYPH_W = 7  # width the kit reserves for one fallback (non-glyph) character, plus 1px spacing


def root(svg: str) -> ET.Element:
    return ET.fromstring(svg)


def title(svg: str) -> str:
    return root(svg).find(f"{NS}title").text


def fallback_texts(svg: str) -> list[str]:
    return [t.text for t in root(svg).iter(f"{NS}text")]


def assert_text_inside(svg: str, right: int, bottom: int) -> None:
    """Bitmap-text pixels and fallback <text> must stay inside the window's inner edge."""
    r = root(svg)
    for g in r.iter(f"{NS}g"):
        if g.get("fill") is None:
            continue
        for rect in g.findall(f"{NS}rect"):
            assert int(rect.get("x")) + int(rect.get("width")) <= right, ET.tostring(rect)
            assert int(rect.get("y")) + int(rect.get("height")) <= bottom, ET.tostring(rect)
    for t in r.iter(f"{NS}text"):
        assert float(t.get("x")) + (GLYPH_W + 1) * len(t.text) - 1 <= right, t.text


def assert_no_external_refs(svg: str) -> None:
    assert "http://" not in svg.replace("http://www.w3.org/2000/svg", "")
    assert "https://" not in svg


def jpeg(w: int = 60, h: int = 60, colour=(229, 36, 59)) -> bytes:
    import io

    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (w, h), colour).save(buf, "JPEG")
    return buf.getvalue()
