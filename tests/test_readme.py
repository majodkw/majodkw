"""Checks for README.md: alt text, widths, link targets and TODO markers."""
import re
from html.parser import HTMLParser
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
RAW = "https://raw.githubusercontent.com/majodkw/majodkw/output/"
CARDS = {"daily", "streak", "languages", "spotify", "steam", "caterpillar"}
README = (REPO / "README.md").read_text(encoding="utf-8")


def _without_comments(s: str) -> str:
    return re.sub(r"<!--.*?-->", "", s, flags=re.S)


class _Imgs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.imgs: list[dict] = []

    def handle_starttag(self, tag, attrs):
        if tag == "img":
            self.imgs.append(dict(attrs))


def _imgs() -> list[dict]:
    p = _Imgs()
    p.feed(_without_comments(README))
    return p.imgs


def test_every_img_has_alt_and_width():
    imgs = _imgs()
    assert len(imgs) >= 15
    for img in imgs:
        assert (img.get("alt") or "").strip(), img
        assert img.get("width"), img


def test_relative_srcs_exist():
    for img in _imgs():
        src = img["src"]
        if not src.startswith("http"):
            assert (REPO / src).is_file(), src


def test_raw_urls_point_at_output_branch_with_expected_names():
    seen = set()
    for url in re.findall(r"https://raw\.githubusercontent\.com/[^\s\"'<>)]+", README):
        assert url.startswith(RAW), url
        name = url[len(RAW):]
        assert name.endswith(".svg") and name[:-4] in CARDS, url
        seen.add(name[:-4])
    assert seen == CARDS


def test_side_by_side_cards_are_49_percent():
    for name in ("streak", "languages", "spotify", "steam"):
        (img,) = [i for i in _imgs() if i["src"].endswith(f"/{name}.svg")]
        assert img["width"] == "49%"


def test_no_employer_strings():
    low = README.lower()
    for s in ("5dias", "5 dias", "cinco dias"):
        assert s not in low


def test_todos_live_inside_html_comments():
    assert "TODO(majo)" in README
    assert "TODO(majo)" not in _without_comments(README)
    for c in re.findall(r"<!--(.*?)-->", README, flags=re.S):
        if "TODO(majo)" in c:
            assert c.lstrip().startswith("TODO(majo)")


def test_unfilled_buttons_do_not_render():
    visible = _without_comments(README)
    for name in ("btn-email", "btn-spotify", "btn-steam"):
        assert name not in visible
    assert "btn-linkedin" in visible
    assert "https://www.linkedin.com/in/majodkw/" in visible


def test_research_numbers_in_quests_alt():
    (img,) = [i for i in _imgs() if i["src"].endswith("quests.svg")]
    for s in ("2,000 sensors in 67.6 s", "0.014 s per sensor", "1 s confirmation",
              "1.2×10⁻⁵", "60% lower latency"):
        assert s in img["alt"]


def test_brewing_info_is_a_real_code_block():
    assert re.search(r"```python\nmajo = \{.*?\n\}\n```", README, flags=re.S)
