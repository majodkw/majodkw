"""Checks for the generated static pixel scenes in assets/."""
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from garden.palette import CARD_BG, PAGE_BG
from svgcheck import assert_text_inside

REPO = Path(__file__).resolve().parent.parent
ASSETS = REPO / "assets"
BUILD = REPO / "scripts" / "build_assets.py"
SVG_NS = "{http://www.w3.org/2000/svg}"
EXPECTED = ["title.svg", "intro.svg", "quests.svg", "inventory.svg",
            "shelf.svg", "footer.svg", "divider.svg", "status.svg",
            "btn-paper.svg", "btn-linkedin.svg", "btn-email.svg", "btn-spotify.svg", "btn-steam.svg"]
ALLOWED_URIS = {"http://www.w3.org/2000/svg", "http://www.w3.org/1999/xlink"}


def _text(name: str) -> str:
    return (ASSETS / name).read_text(encoding="utf-8")


def _title(name: str) -> str:
    return ET.fromstring(_text(name)).find(f"{SVG_NS}title").text


@pytest.mark.parametrize("name", EXPECTED)
def test_asset_exists_and_is_small(name):
    path = ASSETS / name
    assert path.is_file(), f"missing {name}"
    assert path.stat().st_size < 150_000  # bitmap text is many rects; GitHub is fine with this


@pytest.mark.parametrize("name", EXPECTED)
def test_asset_is_standalone_svg(name):
    root = ET.fromstring(_text(name))
    assert root.tag == f"{SVG_NS}svg"
    for attr in ("width", "height", "viewBox"):
        assert root.get(attr), f"{name} lacks {attr}"


@pytest.mark.parametrize("name", EXPECTED)
def test_asset_has_no_external_refs_or_scripts(name):
    raw = _text(name)
    uris = set(re.findall(r"https?://[^\s\"'<>)]+", raw))
    assert uris <= ALLOWED_URIS, uris - ALLOWED_URIS
    assert "<script" not in raw.lower()
    assert "@import" not in raw
    assert "url(http" not in raw


@pytest.mark.parametrize("name", EXPECTED)
def test_animated_assets_respect_reduced_motion(name):
    raw = _text(name)
    if "@keyframes" in raw:
        assert "prefers-reduced-motion" in raw


@pytest.mark.parametrize("name", EXPECTED)
def test_assets_carry_their_own_dark_background(name):
    root = ET.fromstring(_text(name))
    fills = {r.get("fill", "").upper() for r in root.iter(f"{SVG_NS}rect")}
    assert fills & {PAGE_BG.upper(), CARD_BG.upper()}


@pytest.mark.parametrize("name", EXPECTED)
def test_title_matches_aria_label(name):
    root = ET.fromstring(_text(name))
    assert root.get("aria-label") == root.find(f"{SVG_NS}title").text


def test_title_screen_size_text_and_motion():
    root = ET.fromstring(_text("title.svg"))
    assert (root.get("width"), root.get("height")) == ("810", "276")
    title = _title("title.svg")
    for s in ("HI, I'M MAJO", "~ welcome to my garden ~", "> press start"):
        assert s in title
    raw = _text("title.svg")
    assert raw.count('class="petal') == 8
    for anim in ("@keyframes steam", "@keyframes fall", "@keyframes blink", "@keyframes twinkle"):
        assert anim in raw


def test_divider_is_270_by_12():
    root = ET.fromstring(_text("divider.svg"))
    assert root.get("viewBox") == "0 0 270 12"


def test_intro_lines():
    title = _title("intro.svg")
    for s in ("MAJO", "software engineer & research assistant.",
              "i try a little of everything: it helps me",
              "see problems from more angles.",
              "i like tech that helps people.", "Asunción, PY"):
        assert s in title


def test_quests_have_the_research_numbers_and_no_employers():
    title = _title("quests.svg")
    for s in ("QUEST LOG", "MAIN: decentralized traffic lights",
              "SUMO + fuzzy logic + PSO + BlockDAG",
              "2000 sensors in 67.6s · ~1s confirms",
              "<$0.000012/report · >60% lower latency",
              "thesis done ✓ · CONACYT project ongoing",
              "SIDE: ERP dashboards, KPIs & reports",
              "SIDE: newspaper CMS analytics",
              "???: next to bloom...",
              "★ ACCEPTED: 1st author · Springer Nature (Q2)",
              "accepted for publication in SN Computer Science (Springer Nature, Q2)",
              "From Sensing to Signal Actuation: A Multi-Rate System for Adaptive Urban Traffic Control"):
        assert s in title
    assert "PUBLISHED" not in title.upper()
    assert "face recognition" not in title.lower()
    assert "5dias" not in _text("quests.svg").lower()


def test_quest_and_intro_text_stays_inside_the_window():
    for name in ("quests.svg", "intro.svg", "status.svg"):
        w, h = (int(v) for v in ET.fromstring(_text(name)).get("viewBox").split()[2:])
        assert_text_inside(_text(name), right=w - 3, bottom=h - 3)


def test_intro_portrait_frame_leaves_the_text_column_clear():
    from scripts.build_assets import build_intro
    root = ET.fromstring(build_intro())
    texts = [r for g in root.iter(f"{SVG_NS}g") if g.get("fill") for r in g.findall(f"{SVG_NS}rect")]
    text_left = min(int(r.get("x")) for r in texts)
    portrait = [r for r in root.iter(f"{SVG_NS}rect") if r.get("fill") == "#DBA77C"]
    assert portrait, "portrait uses the tan skin tone"
    assert max(int(r.get("x")) + int(r.get("width")) for r in portrait) < text_left


def test_inventory_names_every_tool():
    title = _title("inventory.svg")
    for s in ("Python", "TypeScript", "JavaScript", "React & React Native", "Tailwind CSS",
              "PostgreSQL", "FastAPI", "Flask", "Docker", "Java"):
        assert s in title
    for gone in ("latex", "yolo", "sumo"):
        assert gone not in title.lower()


def test_shelf_names_every_game():
    title = _title("shelf.svg")
    for s in ("Yakuza / Like a Dragon", "Hades I & II", "Hollow Knight",
              "Stardew Valley", "Outer Wilds"):
        assert s in title


def test_footer_says_thanks():
    assert "thanks for visiting ~ have a cup of tea" in _title("footer.svg")


@pytest.mark.parametrize("name,label,color", [
    ("btn-linkedin.svg", "LINKEDIN", "#A3C585"), ("btn-email.svg", "EMAIL", "#FF8FAB"),
    ("btn-spotify.svg", "SPOTIFY", "#39C5BB"), ("btn-steam.svg", "STEAM", "#FF4D6D"),
    ("btn-paper.svg", "▶ READ THE PAPER", "#FFD166"),
])
def test_buttons_have_label_and_palette_border(name, label, color):
    assert _title(name) == f"{label} link button"
    assert color.lower() in _text(name).lower()


def _build(out: Path, cwd: Path) -> None:
    subprocess.run([sys.executable, str(BUILD), "--out", str(out)],
                   cwd=cwd, check=True, capture_output=True)


def test_build_is_deterministic_and_matches_committed_assets(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    _build(a, cwd=tmp_path)  # any CWD works
    _build(b, cwd=tmp_path)
    assert sorted(p.name for p in a.iterdir()) == sorted(EXPECTED)
    for name in EXPECTED:
        assert (a / name).read_bytes() == (b / name).read_bytes(), name
        assert (a / name).read_bytes() == (ASSETS / name).read_bytes(), f"{name} is stale"
