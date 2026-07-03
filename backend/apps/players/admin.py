from django.contrib import admin

from .models import PlayerProfile


@admin.register(PlayerProfile)
class PlayerProfileAdmin(admin.ModelAdmin):
    list_display = (
        "lichess_username",
        "title",
        "blitz_rating",
        "rapid_rating",
        "total_games",
        "fetched_at",
    )
    search_fields = ("lichess_username",)
    readonly_fields = ("fetched_at",)
