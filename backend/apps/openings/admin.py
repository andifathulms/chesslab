from django.contrib import admin

from .models import Opening, OpeningSnapshot


@admin.register(Opening)
class OpeningAdmin(admin.ModelAdmin):
    list_display = ("eco_code", "name", "variation", "first_move", "is_indexed")
    list_filter = ("is_indexed", "first_move")
    search_fields = ("eco_code", "name", "variation")
    list_editable = ("is_indexed",)


@admin.register(OpeningSnapshot)
class OpeningSnapshotAdmin(admin.ModelAdmin):
    list_display = (
        "opening",
        "month",
        "time_control",
        "rating_bracket",
        "total_games",
        "white_win_rate",
    )
    list_filter = ("time_control", "rating_bracket", "month")
    search_fields = ("opening__eco_code", "opening__name")
