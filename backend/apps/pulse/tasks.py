"""World Chess Pulse — hourly snapshot of live Lichess activity."""
import logging

from celery import shared_task
from django.utils import timezone

from apps.common.lichess import fetch_tv_channels
from apps.pulse.models import ChessPulseSnapshot

logger = logging.getLogger(__name__)


@shared_task
def capture_chess_pulse():
    """Snapshot the current state of Lichess and store a ChessPulseSnapshot."""
    try:
        tv = fetch_tv_channels()
    except Exception as e:  # noqa: BLE001
        logger.error("Pulse: failed to fetch TV channels: %s", e)
        tv = {}

    # TV channels give us the featured game per speed and its players' ratings —
    # a cheap live proxy for what's being played and at what level right now.
    time_control_breakdown = {channel: 1 for channel in tv.keys()}
    rating_distribution = {}
    for channel, game in tv.items():
        rating = (game or {}).get("rating")
        if rating is None:
            continue
        bucket = (rating // 200) * 200
        key = str(bucket)
        rating_distribution[key] = rating_distribution.get(key, 0) + 1

    snapshot = ChessPulseSnapshot.objects.create(
        captured_at=timezone.now(),
        games_per_minute=len(tv),
        top_openings=[],
        time_control_breakdown=time_control_breakdown,
        rating_distribution=rating_distribution,
    )
    logger.info("Pulse captured: %s", snapshot)
    return snapshot.id
