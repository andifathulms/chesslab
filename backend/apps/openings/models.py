from django.db import models

from apps.common.constants import RATING_BRACKET_CHOICES, TIME_CONTROL_CHOICES
from apps.common.models import BaseModel


class Opening(BaseModel):
    """An ECO-classified chess opening / variation."""

    FIRST_MOVE_CHOICES = [
        ("e4", "1.e4"),
        ("d4", "1.d4"),
        ("c4", "1.c4"),
        ("Nf3", "1.Nf3"),
        ("other", "Other"),
    ]

    eco_code = models.CharField(max_length=3, db_index=True)  # e.g. "B90"
    name = models.CharField(max_length=200, db_index=True)
    variation = models.CharField(max_length=200, blank=True, default="")
    pgn_moves = models.TextField(blank=True, default="")
    uci_moves = models.TextField(blank=True, default="")
    first_move = models.CharField(
        max_length=8, choices=FIRST_MOVE_CHOICES, default="other"
    )
    is_indexed = models.BooleanField(default=False, db_index=True)

    class Meta:
        ordering = ["eco_code", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["eco_code", "name", "variation"],
                name="uniq_opening_eco_name_variation",
            )
        ]

    def __str__(self):
        label = self.name
        if self.variation:
            label = f"{label}: {self.variation}"
        return f"[{self.eco_code}] {label}"


class OpeningSnapshot(BaseModel):
    """
    Monthly win/draw/loss snapshot for an opening at a given time control and
    rating bracket. Stored as a TimescaleDB hypertable on ``month``.
    """

    opening = models.ForeignKey(
        Opening, on_delete=models.CASCADE, related_name="snapshots"
    )
    month = models.DateField(db_index=True)  # always the 1st of the month
    time_control = models.CharField(max_length=12, choices=TIME_CONTROL_CHOICES)
    rating_bracket = models.IntegerField(choices=RATING_BRACKET_CHOICES)

    white_wins = models.IntegerField(default=0)
    draws = models.IntegerField(default=0)
    black_wins = models.IntegerField(default=0)
    total_games = models.IntegerField(default=0)
    # Stored for query convenience; source of truth is the raw counts above.
    white_win_rate = models.FloatField(default=0.0)

    class Meta:
        ordering = ["-month"]
        indexes = [
            models.Index(fields=["opening", "time_control", "rating_bracket"]),
            models.Index(fields=["month", "time_control", "rating_bracket"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["opening", "month", "time_control", "rating_bracket"],
                name="uniq_snapshot_dimensions",
            )
        ]

    def __str__(self):
        return (
            f"{self.opening.eco_code} {self.month:%Y-%m} "
            f"{self.time_control}/{self.rating_bracket}"
        )
