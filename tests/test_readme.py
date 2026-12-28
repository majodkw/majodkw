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


def test_no_open_todos_left():
    assert "TODO" not in README


def test_all_buttons_render_with_live_links():
    visible = _without_comments(README)
    for name, url in (("btn-linkedin", "https://www.linkedin.com/in/majodkw/"),
                      ("btn-email", "mailto:majodkw@gmail.com"),
                      ("btn-spotify", "https://open.spotify.com/user/monokuma!"),
                      ("btn-steam", "https://steamcommunity.com/profiles/76561199018422557/")):
        assert f'<a href="{url}"><img src="assets/{name}.svg"' in visible


def test_paper_link_sits_right_under_the_quest_log():
    visible = _without_comments(README)
    quests = visible.index('src="assets/quests.svg"')
    link = visible.index('<a href="https://ieeexplore.ieee.org/document/11476672">'
                         '<img src="assets/btn-paper.svg"')
    assert quests < link
    between = visible[quests:link]
    assert "<img" not in between and between.count('<p align="center">') == 1


def test_button_widths_match_svg_native_width():
    refs = re.findall(r'<img src="assets/(btn-[\w-]+\.svg)" width="(\d+)"', README)
    assert len(refs) == 5
    for name, width in refs:
        native = re.search(r'<svg[^>]*? width="(\d+)"', (REPO / "assets" / name).read_text()).group(1)
        assert width == native, f"{name}: {width} != {native}"


def test_research_numbers_in_quests_alt():
    (img,) = [i for i in _imgs() if i["src"].endswith("quests.svg")]
    for s in ("2,000 sensors in 67.6 s", "0.034 s per sensor", "3.5 s confirmation",
              "$2×10⁻⁵", "140 of 180 paired simulations",
              "accepted for publication in SN Computer Science (Springer Nature, Q2)",
              "From Sensing to Signal Actuation: A Multi-Rate System for Adaptive Urban Traffic Control",
              "first author"):
        assert s in img["alt"]
    assert "published" not in img["alt"].lower()


def test_brewing_info_is_a_pixel_status_screen():
    assert "```" not in README
    (img,) = [i for i in _imgs() if i["src"].endswith("status.svg")]
    for s in ("software engineer", "research assistant", "decentralized traffic control",
              "matcha", "meditation", "peonies", "carnations", "hair: red since 2023",
              "Kuromi", "Hatsune Miku"):
        assert s in img["alt"]
