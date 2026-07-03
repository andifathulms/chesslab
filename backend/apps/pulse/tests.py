"""Tests for World Chess Pulse capture + endpoints (Build Step 6, mocked API)."""
from unittest import mock

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.pulse.models import ChessPulseSnapshot

FAKE_TV = {
    "bullet": {"user": {"name": "A"}, "rating": 2028, "gameId": "g1"},
    "blitz": {"user": {"name": "B"}, "rating": 2190, "gameId": "g2"},
    "rapid": {"user": {"name": "C"}, "rating": 1550, "gameId": "g3"},
    "computer": {"user": {"name": "D"}, "gameId": "g4"},  # no rating → skipped
}


class CapturePulseTests(TestCase):
    def test_capture_builds_snapshot(self):
        from apps.pulse.tasks import capture_chess_pulse

        with mock.patch("apps.pulse.tasks.fetch_tv_channels", return_value=FAKE_TV):
            snap_id = capture_chess_pulse()

        snap = ChessPulseSnapshot.objects.get(id=snap_id)
        self.assertEqual(snap.games_per_minute, 4)  # 4 channels
        # 2028→2000, 2190→2000, 1550→1400; computer has no rating.
        self.assertEqual(snap.rating_distribution, {"2000": 2, "1400": 1})
        self.assertEqual(set(snap.time_control_breakdown), set(FAKE_TV))

    def test_capture_survives_api_error(self):
        from apps.pulse.tasks import capture_chess_pulse

        with mock.patch("apps.pulse.tasks.fetch_tv_channels", side_effect=Exception("down")):
            snap_id = capture_chess_pulse()  # must not raise
        snap = ChessPulseSnapshot.objects.get(id=snap_id)
        self.assertEqual(snap.games_per_minute, 0)


class PulseEndpointTests(APITestCase):
    def test_latest_404_when_empty(self):
        r = self.client.get("/api/pulse/")
        self.assertEqual(r.status_code, 404)

    def test_latest_returns_most_recent(self):
        ChessPulseSnapshot.objects.create(captured_at=timezone.now(), games_per_minute=7)
        r = self.client.get("/api/pulse/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["games_per_minute"], 7)

    def test_history_returns_plain_array(self):
        for i in range(3):
            ChessPulseSnapshot.objects.create(captured_at=timezone.now(), games_per_minute=i)
        r = self.client.get("/api/pulse/history/")
        self.assertEqual(r.status_code, 200)
        # Not paginated — a bare list the frontend can map over directly.
        self.assertIsInstance(r.data, list)
        self.assertEqual(len(r.data), 3)
