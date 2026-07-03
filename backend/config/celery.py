"""Celery application for ChessLab."""
import os

from celery import Celery
from celery.schedules import crontab

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.local")

app = Celery("chesslab")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()

app.conf.beat_schedule = {
    # Sync Opening Explorer stats on the 1st of every month at 02:00 UTC.
    "sync-opening-stats-monthly": {
        "task": "apps.openings.tasks.explorer_sync.sync_opening_stats_monthly",
        "schedule": crontab(minute=0, hour=2, day_of_month=1),
    },
    # Capture a World Chess Pulse snapshot every hour.
    "capture-chess-pulse-hourly": {
        "task": "apps.pulse.tasks.capture_chess_pulse",
        "schedule": crontab(minute=0),
    },
}


@app.task(bind=True)
def debug_task(self):
    print(f"Request: {self.request!r}")
