"""Fetch-and-cache logic for Lichess player profiles (24h TTL)."""
import logging

from django.utils import timezone

from apps.common.lichess import fetch_player, fetch_player_rating_history
from apps.players.models import PlayerProfile

logger = logging.getLogger(__name__)


def _perf(perfs: dict, key: str):
    return (perfs.get(key) or {}).get("rating")


def refresh_profile(username: str) -> PlayerProfile:
    """Fetch fresh data from Lichess and upsert the cached PlayerProfile."""
    data = fetch_player(username)
    perfs = data.get("perfs", {})
    count = data.get("count", {})
    total = count.get("all", 0)
    wins = count.get("win", 0)
    win_rate = (wins / total) if total else None

    try:
        history = fetch_player_rating_history(username)
        rating_history = {
            entry["name"].lower(): entry.get("points", []) for entry in history
        }
    except Exception as e:  # noqa: BLE001
        logger.warning("rating-history failed for %s: %s", username, e)
        rating_history = {}

    profile, _ = PlayerProfile.objects.update_or_create(
        lichess_username=username.lower(),
        defaults={
            "fetched_at": timezone.now(),
            "bullet_rating": _perf(perfs, "bullet"),
            "blitz_rating": _perf(perfs, "blitz"),
            "rapid_rating": _perf(perfs, "rapid"),
            "classical_rating": _perf(perfs, "classical"),
            "total_games": total,
            "win_rate": win_rate,
            "country": (data.get("profile", {}) or {}).get("country", ""),
            "title": data.get("title", "") or "",
            "rating_history": rating_history,
        },
    )
    return profile


def get_profile(username: str) -> PlayerProfile:
    """Return a cached profile, refreshing from Lichess only when stale/missing."""
    username = username.strip()
    existing = PlayerProfile.objects.filter(
        lichess_username=username.lower()
    ).first()
    if existing and not existing.is_stale:
        return existing
    try:
        return refresh_profile(username)
    except Exception as e:  # noqa: BLE001
        if existing:  # serve stale data rather than fail
            logger.warning("Serving stale profile for %s: %s", username, e)
            return existing
        raise
