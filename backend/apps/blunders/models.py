from django.db import models

from apps.common.constants import (
    GAME_PHASE_CHOICES,
    PIECE_TYPE_CHOICES,
    RATING_BRACKET_CHOICES,
)
from apps.common.models import BaseModel


class BlunderSquare(BaseModel):
    """
    Precomputed aggregate: how often a blunder involves a given square, sliced
    by piece type, game phase and rating bracket. Rebuilt monthly from the
    Lichess puzzle database.
    """

    square = models.CharField(max_length=2, db_index=True)  # "a1".."h8"
    piece_type = models.CharField(max_length=3, choices=PIECE_TYPE_CHOICES)
    game_phase = models.CharField(max_length=12, choices=GAME_PHASE_CHOICES)
    rating_bracket = models.IntegerField(choices=RATING_BRACKET_CHOICES)

    blunder_count = models.IntegerField(default=0)
    total_games_context = models.IntegerField(default=0)
    blunder_rate = models.FloatField(default=0.0)

    class Meta:
        ordering = ["square"]
        constraints = [
            models.UniqueConstraint(
                fields=["square", "piece_type", "game_phase", "rating_bracket"],
                name="uniq_blunder_dimensions",
            )
        ]
        indexes = [
            models.Index(fields=["piece_type", "game_phase", "rating_bracket"]),
        ]

    def __str__(self):
        return (
            f"{self.square} {self.piece_type}/{self.game_phase}/"
            f"{self.rating_bracket} rate={self.blunder_rate:.3f}"
        )
