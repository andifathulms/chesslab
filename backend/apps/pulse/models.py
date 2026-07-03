from django.db import models
from django.utils import timezone

from apps.common.models import BaseModel


class ChessPulseSnapshot(BaseModel):
    """
    Hourly snapshot of the live state of Lichess. Stored as a TimescaleDB
    hypertable on ``captured_at``.
    """

    captured_at = models.DateTimeField(default=timezone.now, db_index=True)
    games_per_minute = models.IntegerField(default=0)

    top_openings = models.JSONField(default=list, blank=True)  # [{eco, name, count}]
    time_control_breakdown = models.JSONField(default=dict, blank=True)
    rating_distribution = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-captured_at"]

    def __str__(self):
        return f"Pulse @ {self.captured_at:%Y-%m-%d %H:%M}"
