"""GitHub GraphQL data: contribution calendar and public-repo languages."""

import json
from datetime import date

from garden.http import request_json

GRAPHQL_URL = "https://api.github.com/graphql"

CALENDAR_QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""

LANGUAGES_QUERY = """
query($login: String!) {
  user(login: $login) {
    repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC) {
      nodes {
        isFork
        languages(first: 10) { edges { size node { name } } }
      }
    }
  }
}
"""


def _check(payload: dict) -> None:
    if payload.get("errors"):
        raise RuntimeError(f"GitHub GraphQL error: {payload['errors']}")


def calendar_from_graphql(payload: dict) -> list[tuple[date, int]]:
    """Flatten a contributionCalendar payload into (date, count) pairs sorted by date."""
    _check(payload)
    weeks = payload["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return sorted(
        (date.fromisoformat(d["date"]), d["contributionCount"])
        for w in weeks
        for d in w["contributionDays"]
    )


def languages_from_graphql(payload: dict) -> dict[str, int]:
    """Sum language bytes over non-fork repositories."""
    _check(payload)
    totals: dict[str, int] = {}
    for repo in payload["data"]["user"]["repositories"]["nodes"]:
        if repo.get("isFork"):
            continue
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            totals[name] = totals.get(name, 0) + edge["size"]
    return totals


def _query(query: str, login: str, token: str) -> dict:
    return request_json(
        GRAPHQL_URL,
        method="POST",
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"},
        data=json.dumps({"query": query, "variables": {"login": login}}).encode(),
    )


def fetch_calendar(login: str, token: str) -> list[tuple[date, int]]:
    return calendar_from_graphql(_query(CALENDAR_QUERY, login, token))


def fetch_public_languages(login: str, token: str) -> dict[str, int]:
    return languages_from_graphql(_query(LANGUAGES_QUERY, login, token))
