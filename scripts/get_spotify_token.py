"""One-time local helper: authorise the app and print a Spotify refresh token.

Usage: SPOTIFY_CLIENT_ID=... SPOTIFY_CLIENT_SECRET=... python scripts/get_spotify_token.py
The app's redirect URI must be exactly http://127.0.0.1:8888/callback.
"""

import base64
import json
import os
import secrets
import sys
import urllib.parse
import urllib.request
import webbrowser
from getpass import getpass
from http.server import BaseHTTPRequestHandler, HTTPServer

REDIRECT = "http://127.0.0.1:8888/callback"
SCOPE = "user-read-recently-played"


def main() -> None:
    client_id = os.environ.get("SPOTIFY_CLIENT_ID") or input("Client ID: ").strip()
    client_secret = os.environ.get("SPOTIFY_CLIENT_SECRET") or getpass("Client secret: ").strip()
    state = secrets.token_urlsafe(16)
    result: dict[str, str] = {}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            query = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            result.update({k: v[0] for k, v in query.items()})
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"All set - you can close this tab.")

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 8888), Handler)
    url = "https://accounts.spotify.com/authorize?" + urllib.parse.urlencode(
        {
            "client_id": client_id,
            "response_type": "code",
            "redirect_uri": REDIRECT,
            "scope": SCOPE,
            "state": state,
        }
    )
    print("Opening your browser to authorise Spotify...", file=sys.stderr)
    webbrowser.open(url)
    server.handle_request()
    server.server_close()

    if result.get("state") != state:
        raise SystemExit("State mismatch - aborting.")
    if "code" not in result:
        raise SystemExit(f"Authorisation failed: {result.get('error', 'no code returned')}")

    basic = base64.b64encode(f"{client_id}:{client_secret}".encode()).decode()
    req = urllib.request.Request(
        "https://accounts.spotify.com/api/token",
        data=urllib.parse.urlencode(
            {"grant_type": "authorization_code", "code": result["code"], "redirect_uri": REDIRECT}
        ).encode(),
        headers={
            "Authorization": f"Basic {basic}",
            "Content-Type": "application/x-www-form-urlencoded",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        token = json.loads(resp.read())["refresh_token"]
    print(token)
    print("^ Save this as the SPOTIFY_REFRESH_TOKEN repo secret; it expires after ~180 days.")


if __name__ == "__main__":
    main()
