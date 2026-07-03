"""
Thin client for the Lichess API and Opening Explorer.

CRITICAL: Opening Explorer endpoints live on ``explorer.lichess.org`` — NOT
``lichess.org``. Using the wrong host silently returns wrong data.
"""
import logging
import time

import requests
from django.conf import settings

logger = logging.getLogger(__name__)

EXPLORER_DELAY_SECONDS = 1.0
PLAYER_API_DELAY_SECONDS = 2.0
MAX_RETRIES = 3


def _headers() -> dict:
    return {
        "Authorization": f"Bearer {settings.LICHESS_API_TOKEN}",
        "Accept": "application/json",
    }


def lichess_get_with_retry(url: str, params: dict, delay: float = 1.0) -> dict:
    """GET with 429 backoff (60s, 120s, 180s) and a post-success delay."""
    for attempt in range(MAX_RETRIES):
        resp = requests.get(url, headers=_headers(), params=params, timeout=15)
        if resp.status_code == 429:
            wait = 60 * (attempt + 1)
            logger.warning("Lichess 429 — waiting %ss", wait)
            time.sleep(wait)
            continue
        resp.raise_for_status()
        time.sleep(delay)
        return resp.json()
    raise Exception(f"Lichess API failed after {MAX_RETRIES} retries: {url}")


def fetch_opening_stats(
    uci_moves: str,
    speeds: list[str],
    ratings: list[int],
    since: str,
    until: str,
) -> dict:
    """
    Win/draw/loss stats for a position from the Opening Explorer.

    uci_moves: space-separated UCI moves e.g. "e2e4 e7e5 g1f3"
    speeds: subset of ["ultraBullet","bullet","blitz","rapid","classical"]
    ratings: subset of [1000,1200,1400,1600,1800,2000,2200,2500]
    since/until: "YYYY-MM"
    """
    return lichess_get_with_retry(
        f"{settings.LICHESS_EXPLORER}/lichess",
        params={
            # The Explorer expects comma-separated UCI. We store uci_moves
            # space-separated (CLAUDE.md convention), so normalize here — passing
            # the space form silently returns wrong data.
            "play": ",".join(uci_moves.split()),
            "speeds": ",".join(speeds),
            "ratings": ",".join(str(r) for r in ratings),
            "since": since,
            "until": until,
            "moves": 10,
            "topGames": 0,
            "recentGames": 0,
        },
        delay=EXPLORER_DELAY_SECONDS,
    )


def fetch_opening_history(uci_moves: str, speeds: list[str]) -> list[dict]:
    """Monthly popularity trend for a position."""
    data = lichess_get_with_retry(
        f"{settings.LICHESS_EXPLORER}/lichess/history",
        params={"play": ",".join(uci_moves.split()), "speeds": ",".join(speeds)},
        delay=EXPLORER_DELAY_SECONDS,
    )
    return data.get("history", [])


def fetch_player(username: str) -> dict:
    """Public profile for a Lichess user."""
    return lichess_get_with_retry(
        f"{settings.LICHESS_BASE}/api/user/{username}",
        params={},
        delay=PLAYER_API_DELAY_SECONDS,
    )


def fetch_player_rating_history(username: str) -> list[dict]:
    """Per-mode rating history points for a Lichess user."""
    return lichess_get_with_retry(
        f"{settings.LICHESS_BASE}/api/user/{username}/rating-history",
        params={},
        delay=PLAYER_API_DELAY_SECONDS,
    )


def fetch_tv_channels() -> dict:
    """Currently featured games across TV channels."""
    return lichess_get_with_retry(
        f"{settings.LICHESS_BASE}/api/tv/channels",
        params={},
        delay=1.0,
    )
