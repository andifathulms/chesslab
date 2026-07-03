from django.contrib import admin

from .models import ChessPulseSnapshot


@admin.register(ChessPulseSnapshot)
class ChessPulseSnapshotAdmin(admin.ModelAdmin):
    list_display = ("captured_at", "games_per_minute")
    list_filter = ("captured_at",)
    readonly_fields = ("captured_at",)
