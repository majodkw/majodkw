from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WF = ROOT / ".github" / "workflows"


def read(p):
    return p.read_text(encoding="utf-8")


def test_both_workflows_common_settings():
    for name in ("garden-daily.yml", "garden-hourly.yml"):
        t = read(WF / name)
        assert "group: garden-output" in t
        assert "cancel-in-progress: false" in t
        assert "contents: write" in t
        assert "pip install -r requirements.txt" in t
        assert "workflow_dispatch" in t


def test_daily():
    t = read(WF / "garden-daily.yml")
    assert 'cron: "17 9 * * *"' in t
    assert ("outputs: dist/caterpillar.svg?color_snake=#A3C585&color_dots="
            "#161b22,#3d5229,#5b7f3a,#a3c585,#ff4d6d") in t
    assert "continue-on-error: true" in t.split("name: Snake")[1].split("- name: Build")[0]
    assert "Platane/snk/svg-only@" in t and "# v3" in t
    assert "python -m garden daily stats --out dist" in t


def test_hourly():
    t = read(WF / "garden-hourly.yml")
    assert 'cron: "23 * * * *"' in t
    assert 'STEAM_ID: "76561199018422557"' in t
    assert "python -m garden music games --out dist" in t


def test_setup_md():
    t = read(ROOT / "SETUP.md")
    assert "127.0.0.1:8888/callback" in t
    assert "180 days" in t
    assert "localhost:8888" not in t


def test_output_branch_script_is_strict():
    s = read(ROOT / "scripts" / "output_branch.sh")
    assert "set -euo pipefail" in s
    assert "|| true" not in s
    assert "-eq 2" in s  # only exit code 2 means "branch absent"
    assert "git pull --rebase origin output" in s


def test_workflows_use_shared_script_without_swallowing_errors():
    for name in ("garden-daily.yml", "garden-hourly.yml"):
        t = read(WF / name)
        assert "scripts/output_branch.sh checkout" in t
        assert "scripts/output_branch.sh publish" in t
        assert "|| true" not in t
        assert "ls-remote" not in t
