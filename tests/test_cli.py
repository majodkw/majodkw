from datetime import date

import pytest

from garden import __main__ as cli
from garden.spotify import Track
from garden.steam import Game

ENV = [
    "GITHUB_TOKEN", "SPOTIFY_CLIENT_ID", "SPOTIFY_CLIENT_SECRET",
    "SPOTIFY_REFRESH_TOKEN", "STEAM_API_KEY", "STEAM_ID",
]


@pytest.fixture(autouse=True)
def env(monkeypatch):
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    for name in ENV:
        monkeypatch.setenv(name, "x")

    def no_network(*a, **k):
        raise AssertionError("unexpected network call")

    monkeypatch.setattr(cli.http, "fetch_bytes", no_network)


def fake_calendar(monkeypatch, calls=None):
    def fetch(login, token):
        if calls is not None:
            calls.append(login)
        return [(date(2026, 12, 17), 3), (date(2026, 12, 18), 2)]

    monkeypatch.setattr(cli.github_data, "fetch_calendar", fetch)
    monkeypatch.setattr(cli.github_data, "fetch_public_languages", lambda l, t: {"Python": 10})


def test_success_writes_files(tmp_path, monkeypatch):
    fake_calendar(monkeypatch)
    out = tmp_path / "new" / "dist"
    assert cli.main(["daily", "stats", "--out", str(out)]) == 0
    assert sorted(p.name for p in out.iterdir()) == ["daily.svg", "languages.svg", "streak.svg"]
    assert "past year" in (out / "streak.svg").read_text()


def test_calendar_fetched_once(tmp_path, monkeypatch):
    calls = []
    fake_calendar(monkeypatch, calls)
    cli.main(["daily", "stats", "--out", str(tmp_path)])
    assert len(calls) == 1


def test_fetch_error_keeps_existing_file(tmp_path, monkeypatch, capsys):
    (tmp_path / "daily.svg").write_bytes(b"OLD\xff")

    def boom(login, token):
        raise RuntimeError("api down")

    monkeypatch.setattr(cli.github_data, "fetch_calendar", boom)
    assert cli.main(["daily", "--out", str(tmp_path)]) == 0
    assert (tmp_path / "daily.svg").read_bytes() == b"OLD\xff"
    assert "garden: daily skipped: RuntimeError: api down" in capsys.readouterr().err
    assert [p.name for p in tmp_path.iterdir()] == ["daily.svg"]


def test_missing_secret_skips(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("STEAM_API_KEY")
    monkeypatch.setattr(cli.steam, "fetch_recent_games", lambda k, s: pytest.fail("called"))
    assert cli.main(["games", "--out", str(tmp_path)]) == 0
    assert "garden: games skipped: missing STEAM_API_KEY" in capsys.readouterr().err


def test_missing_secret_no_file_writes_resting_cards(tmp_path, monkeypatch):
    monkeypatch.delenv("STEAM_API_KEY")
    monkeypatch.delenv("SPOTIFY_CLIENT_ID")
    assert cli.main(["music", "games", "--out", str(tmp_path)]) == 0
    assert (tmp_path / "steam.svg").read_text() == cli.steam.render_steam([], None)
    assert (tmp_path / "spotify.svg").read_text() == cli.spotify.render_spotify(None, None)


def test_missing_secret_existing_file_untouched(tmp_path, monkeypatch):
    monkeypatch.delenv("STEAM_API_KEY")
    monkeypatch.delenv("SPOTIFY_CLIENT_ID")
    (tmp_path / "steam.svg").write_bytes(b"OLD\xff")
    (tmp_path / "spotify.svg").write_bytes(b"OLD2")
    assert cli.main(["music", "games", "--out", str(tmp_path)]) == 0
    assert (tmp_path / "steam.svg").read_bytes() == b"OLD\xff"
    assert (tmp_path / "spotify.svg").read_bytes() == b"OLD2"


def test_failure_with_no_file_writes_nothing(tmp_path, monkeypatch):
    monkeypatch.setattr(cli.steam, "fetch_recent_games", lambda k, s: 1 / 0)
    assert cli.main(["games", "--out", str(tmp_path)]) == 0
    assert list(tmp_path.iterdir()) == []


def test_actions_annotation_format(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.delenv("STEAM_API_KEY")
    cli.main(["games", "--out", str(tmp_path)])
    assert "::warning::garden: games skipped: missing STEAM_API_KEY" in capsys.readouterr().err


def test_plain_format_outside_actions(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    monkeypatch.delenv("STEAM_API_KEY")
    cli.main(["games", "--out", str(tmp_path)])
    assert "::warning::" not in capsys.readouterr().err


def test_failed_target_does_not_stop_others(tmp_path, monkeypatch):
    monkeypatch.delenv("GITHUB_TOKEN")
    monkeypatch.setattr(cli.steam, "fetch_recent_games", lambda k, s: [])
    assert cli.main(["daily", "games", "--out", str(tmp_path)]) == 0
    assert [p.name for p in tmp_path.iterdir()] == ["steam.svg"]


def test_music_art_failure_still_writes(tmp_path, monkeypatch):
    monkeypatch.setattr(cli.spotify, "refresh_access_token", lambda *a: "tok")
    monkeypatch.setattr(
        cli.spotify, "fetch_recent_track",
        lambda t: Track("Song", "Artist", "https://img/x.jpg", "https://open.spotify.com/x"),
    )

    def fail(url):
        raise OSError("img down")

    monkeypatch.setattr(cli.http, "fetch_bytes", fail)
    assert cli.main(["music", "--out", str(tmp_path)]) == 0
    assert "Song" in (tmp_path / "spotify.svg").read_text()


def test_games_header_failure_still_writes(tmp_path, monkeypatch):
    monkeypatch.setattr(cli.steam, "fetch_recent_games", lambda k, s: [Game("Hades", 1145360, 120)])
    monkeypatch.setattr(cli.http, "fetch_bytes", lambda url: (_ for _ in ()).throw(OSError("x")))
    assert cli.main(["games", "--out", str(tmp_path)]) == 0
    assert (tmp_path / "steam.svg").exists()


def test_secret_not_printed(tmp_path, monkeypatch, capsys):
    def boom(k, s):
        raise RuntimeError("HTTP 403 for https://api.steampowered.com/x?key=SECRET&steamid=1")

    monkeypatch.setattr(cli.steam, "fetch_recent_games", boom)
    assert cli.main(["games", "--out", str(tmp_path)]) == 0
    err = capsys.readouterr().err
    assert "SECRET" not in err and "garden: games skipped:" in err


def test_usage_error_exits_nonzero(tmp_path):
    with pytest.raises(SystemExit) as e:
        cli.main(["bogus", "--out", str(tmp_path)])
    assert e.value.code != 0
