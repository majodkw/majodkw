"""Tiny urllib-based HTTP helpers. Errors (HTTPError, URLError) propagate."""

import json
import urllib.request
from typing import Any


def _open(url: str, method: str, headers: dict | None, data: bytes | None, timeout: float) -> bytes:
    req = urllib.request.Request(url, data=data, method=method, headers=headers or {})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def request_json(
    url: str,
    *,
    method: str = "GET",
    headers: dict | None = None,
    data: bytes | None = None,
    timeout: float = 20,
) -> Any:
    """Send a request and decode the JSON response; raises on HTTP errors."""
    return json.loads(_open(url, method, headers, data, timeout))


def fetch_bytes(url: str, timeout: float = 20) -> bytes:
    """GET a URL and return the raw body; raises on HTTP errors."""
    return _open(url, "GET", None, None, timeout)
