from datetime import timedelta

from django.db import models
from django.utils import timezone

from apps.common.models import BaseModel

# Cached player profiles are refreshed at most once per this window.
CACHE_TTL = timedelta(hours=24)


class PlayerProfile(BaseModel):
    """Cached snapshot of a Lichess user's public profile and ratings."""

    lichess_username = models.CharField(max_length=64, unique=True, db_index=True)
    fetched_at = models.DateTimeField(default=timezone.now)

    bullet_rating = models.IntegerField(null=True, blank=True)
    blitz_rating = models.IntegerField(null=True, blank=True)
    rapid_rating = models.IntegerField(null=True, blank=True)
    classical_rating = models.IntegerField(null=True, blank=True)

    total_games = models.IntegerField(default=0)
    win_rate = models.FloatField(null=True, blank=True)
    country = models.CharField(max_length=8, blank=True, default="")
    title = models.CharField(max_length=8, blank=True, default="")

    # {"bullet": [[ts, rating], ...], "blitz": [...], ...}
    rating_history = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["lichess_username"]

    def __str__(self):
        return self.lichess_username

    @property
    def is_stale(self) -> bool:
        return timezone.now() - self.fetched_at > CACHE_TTL
