from django.contrib import admin

from .models import BlunderSquare


@admin.register(BlunderSquare)
class BlunderSquareAdmin(admin.ModelAdmin):
    list_display = (
        "square",
        "piece_type",
        "game_phase",
        "rating_bracket",
        "blunder_count",
        "blunder_rate",
    )
    list_filter = ("piece_type", "game_phase", "rating_bracket")
    search_fields = ("square",)
