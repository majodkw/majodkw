# Setup guide 🍵

Everything here is a one-time job (plus one tiny refresh twice a year).

## 1. Spotify (now-playing card)

1. Go to [developer.spotify.com/dashboard](https://developer.spotify.com/dashboard) and create an app. The account that owns the app needs Premium. The Personal tier is fine.
2. Add this redirect URI **exactly**: `http://127.0.0.1:8888/callback` (Spotify rejects `localhost`).
3. Run `python scripts/get_spotify_token.py` and follow the prompts.
4. Save three secrets: `SPOTIFY_CLIENT_ID`, `SPOTIFY_CLIENT_SECRET`, `SPOTIFY_REFRESH_TOKEN`.

The refresh token expires about 180 days after you authorise. Every ~6 months, re-run the script and update `SPOTIFY_REFRESH_TOKEN`. Until then the card just keeps showing the last song.

## 2. Steam (games card)

1. Get a Web API key at [steamcommunity.com/dev/apikey](https://steamcommunity.com/dev/apikey).
2. In Steam, set Profile → Privacy → **Game details** to Public.
3. Save the secret `STEAM_API_KEY`. (Your SteamID is already in the workflow.)

## 3. Add the secrets

Repo → Settings → Secrets and variables → Actions → New repository secret. Four in total: `SPOTIFY_CLIENT_ID`, `SPOTIFY_CLIENT_SECRET`, `SPOTIFY_REFRESH_TOKEN`, `STEAM_API_KEY`.

## 4. First run

After merging to `main`, immediately open the Actions tab, pick "Garden daily" and "Garden hourly", and press **Run workflow** on each. The first run creates the `output` branch. Until the secrets are added, the music and games cards show a cosy "resting" state instead of broken images.

## 5. If schedules pause

GitHub pauses scheduled workflows after 60 days without repo activity. Re-enable them in the Actions tab.

## 6. Rebuilding the static art

`python scripts/build_assets.py`
