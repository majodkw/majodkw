"""CLI: regenerate card SVGs, keeping the last good file when a target fails."""
import argparse
import os
import re
import sys
import tempfile
from pathlib import Path

from garden import daily, github_data, http, spotify, stats, steam

TARGETS = ("daily", "stats", "music", "games")


class _Missing(Exception):
    pass


def _log(target: str, reason: str) -> None:
    reason = re.sub(r"key=[^&\s'\"]*", "key=***", reason).replace("\n", " ")
    prefix = "::warning::" if os.environ.get("GITHUB_ACTIONS") == "true" else ""
    print(f"{prefix}garden: {target} skipped: {reason}", file=sys.stderr)


def _env(*names: str) -> list[str]:
    values = []
    for name in names:
        value = os.environ.get(name)
        if not value:
            raise _Missing(f"missing {name}")
        values.append(value)
    return values


def _write_atomic(path: Path, text: str) -> None:
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def _optional_bytes(url: str | None) -> bytes | None:
    if not url:
        return None
    try:
        return http.fetch_bytes(url)
    except Exception:
        return None


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="garden")
    parser.add_argument("targets", nargs="+", choices=TARGETS)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    login = os.environ.get("GARDEN_LOGIN") or "majodkw"
    today = daily.today_in_asuncion()
    calendar_cache: list = []

    def calendar():
        if not calendar_cache:
            (token,) = _env("GITHUB_TOKEN")
            calendar_cache.append(github_data.fetch_calendar(login, token))
        return calendar_cache[0]

    def build_daily() -> dict[str, str]:
        days = calendar()
        return {"daily.svg": daily.render_daily(today, stats.commits_last_7d(days, today))}

    def build_stats() -> dict[str, str]:
        (token,) = _env("GITHUB_TOKEN")
        days = calendar()
        langs = github_data.fetch_public_languages(login, token)
        return {
            "streak.svg": stats.render_streak(
                stats.current_streak(days, today),
                stats.longest_streak(days),
                sum(n for _, n in days),
            ),
            "languages.svg": stats.render_languages(stats.top_languages(langs)),
        }

    def build_music() -> dict[str, str]:
        cid, secret, refresh = _env(
            "SPOTIFY_CLIENT_ID", "SPOTIFY_CLIENT_SECRET", "SPOTIFY_REFRESH_TOKEN"
        )
        token = spotify.refresh_access_token(cid, secret, refresh)
        track = spotify.fetch_recent_track(token)
        art = _optional_bytes(track.album_art_url) if track else None
        return {"spotify.svg": spotify.render_spotify(track, art)}

    def build_games() -> dict[str, str]:
        key, steam_id = _env("STEAM_API_KEY", "STEAM_ID")
        games = steam.fetch_recent_games(key, steam_id)
        header = _optional_bytes(steam.header_url(games[0].appid)) if games else None
        return {"steam.svg": steam.render_steam(games, header)}

    resting = {
        "music": ("spotify.svg", lambda: spotify.render_spotify(None, None)),
        "games": ("steam.svg", lambda: steam.render_steam([], None)),
    }
    builders = {"daily": build_daily, "stats": build_stats, "music": build_music, "games": build_games}
    for target in dict.fromkeys(args.targets):
        try:
            files = builders[target]()
            for name, svg in files.items():
                _write_atomic(out / name, svg)
        except _Missing as e:
            _log(target, str(e))
            if target in resting:
                name, render = resting[target]
                if not (out / name).exists():
                    _write_atomic(out / name, render())
        except Exception as e:
            _log(target, f"{type(e).__name__}: {e}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
