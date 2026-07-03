"""
Opening Explorer sync — pull last month's win/draw/loss stats for every indexed
opening across time controls and rating brackets into OpeningSnapshot.
"""
import logging
from datetime import date, timedelta

from celery import shared_task

from apps.common.constants import RATING_BRACKETS, TIME_CONTROLS
from apps.common.lichess import fetch_opening_stats
from apps.openings.models import Opening, OpeningSnapshot

logger = logging.getLogger(__name__)

MIN_GAMES = 10  # discard low-volume positions


def first_of_month(offset: int = 0) -> date:
    """First day of the month `offset` months before the current month."""
    d = date.today().replace(day=1)
    for _ in range(offset):
        d = (d - timedelta(days=1)).replace(day=1)
    return d


def sync_opening_for_month(opening: Opening, snapshot_month: date, month_str: str):
    """Fetch and upsert all (time_control × bracket) snapshots for one opening."""
    for tc_name, speeds in TIME_CONTROLS.items():
        for bracket, ratings in RATING_BRACKETS.items():
            try:
                data = fetch_opening_stats(
                    uci_moves=opening.uci_moves,
                    speeds=speeds,
                    ratings=ratings,
                    since=month_str,
                    until=month_str,
                )
                total = data["white"] + data["draws"] + data["black"]
                if total < MIN_GAMES:
                    continue
                OpeningSnapshot.objects.update_or_create(
                    opening=opening,
                    month=snapshot_month,
                    time_control=tc_name,
                    rating_bracket=bracket,
                    defaults={
                        "white_wins": data["white"],
                        "draws": data["draws"],
                        "black_wins": data["black"],
                        "total_games": total,
                        "white_win_rate": data["white"] / total,
                    },
                )
            except Exception as e:  # noqa: BLE001 — never let one call kill the run
                logger.error(
                    "Failed syncing %s %s %s: %s",
                    opening.eco_code,
                    tc_name,
                    bracket,
                    e,
                )
                continue


@shared_task
def sync_opening_stats_monthly():
    """
    Run on the 1st of each month. Fetch last month's stats for all indexed
    openings. Runs as a single serial task to respect Lichess rate limits.
    """
    target = first_of_month(1)  # last completed month
    month_str = target.strftime("%Y-%m")
    qs = Opening.objects.filter(is_indexed=True).order_by("id")
    logger.info("Explorer sync: %s openings for %s", qs.count(), month_str)
    for opening in qs:
        sync_opening_for_month(opening, target, month_str)
    logger.info("Explorer sync complete for %s", month_str)


@shared_task
def backfill_opening_stats(months: int = 6):
    """
    Backfill the last N completed months for all indexed openings. Used once
    during setup (Build Step 2).
    """
    for offset in range(1, months + 1):
        target = first_of_month(offset)
        month_str = target.strftime("%Y-%m")
        logger.info("Backfilling %s", month_str)
        for opening in Opening.objects.filter(is_indexed=True).order_by("id"):
            sync_opening_for_month(opening, target, month_str)
