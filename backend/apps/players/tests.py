"""Tests for player profile fetch/cache (Build Step 6, mocked Lichess API)."""
from datetime import timedelta
from unittest import mock

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.players.models import PlayerProfile

FAKE_USER = {
    "title": "GM",
    "perfs": {
        "bullet": {"rating": 2800},
        "blitz": {"rating": 3153},
        "rapid": {"rating": 2900},
        "classical": {"rating": 2700},
    },
    "count": {"all": 100, "win": 60},
    "profile": {"country": "NO"},
}
FAKE_HISTORY = [
    {"name": "Blitz", "points": [[2024, 0, 1, 1500], [2024, 1, 1, 1550]]},
    {"name": "Rapid", "points": [[2024, 0, 1, 1600]]},
]


def patch_api(user=FAKE_USER, history=FAKE_HISTORY):
    return (
        mock.patch("apps.players.services.fetch_player", return_value=user),
        mock.patch("apps.players.services.fetch_player_rating_history", return_value=history),
    )


class RefreshProfileTests(TestCase):
    def test_parses_perfs_count_and_history(self):
        from apps.players.services import refresh_profile

        p_user, p_hist = patch_api()
        with p_user, p_hist:
            profile = refresh_profile("DrNykterstein")

        self.assertEqual(profile.lichess_username, "drnykterstein")  # lowercased
        self.assertEqual(profile.blitz_rating, 3153)
        self.assertEqual(profile.title, "GM")
        self.assertEqual(profile.country, "NO")
        self.assertAlmostEqual(profile.win_rate, 0.6)  # 60 / 100
        # rating-history reshaped to lowercased {mode: points}.
        self.assertEqual(profile.rating_history["blitz"], [[2024, 0, 1, 1500], [2024, 1, 1, 1550]])

    def test_missing_perf_is_none_not_error(self):
        from apps.players.services import refresh_profile

        user = {"perfs": {"blitz": {"rating": 1500}}, "count": {}}  # no bullet/rapid
        p_user, p_hist = patch_api(user=user, history=[])
        with p_user, p_hist:
            profile = refresh_profile("someone")
        self.assertEqual(profile.blitz_rating, 1500)
        self.assertIsNone(profile.bullet_rating)
        self.assertIsNone(profile.win_rate)  # no games


class GetProfileCacheTests(TestCase):
    def test_cache_hit_skips_api(self):
        from apps.players.services import get_profile

        p_user, p_hist = patch_api()
        with p_user as m_user, p_hist:
            get_profile("magnus")       # first call → API
            get_profile("magnus")       # second → served from cache
        self.assertEqual(m_user.call_count, 1)

    def test_stale_profile_refetches(self):
        from apps.players.services import get_profile

        stale = PlayerProfile.objects.create(
            lichess_username="magnus",
            fetched_at=timezone.now() - timedelta(hours=25),
            blitz_rating=1000,
        )
        p_user, p_hist = patch_api()
        with p_user as m_user, p_hist:
            fresh = get_profile("magnus")
        self.assertEqual(m_user.call_count, 1)
        self.assertEqual(fresh.blitz_rating, 3153)  # updated, not the stale 1000

    def test_serves_stale_on_api_error(self):
        from apps.players.services import get_profile

        PlayerProfile.objects.create(
            lichess_username="magnus",
            fetched_at=timezone.now() - timedelta(hours=25),
            blitz_rating=1234,
        )
        with mock.patch("apps.players.services.fetch_player", side_effect=Exception("503")):
            profile = get_profile("magnus")  # must not raise
        self.assertEqual(profile.blitz_rating, 1234)  # stale data served

    def test_raises_when_no_cache_and_api_fails(self):
        from apps.players.services import get_profile

        with mock.patch("apps.players.services.fetch_player", side_effect=Exception("404")):
            with self.assertRaises(Exception):
                get_profile("ghost")


class PlayerEndpointTests(APITestCase):
    def test_profile_endpoint(self):
        p_user, p_hist = patch_api()
        with p_user, p_hist:
            r = self.client.get("/api/players/DrNykterstein/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["blitz_rating"], 3153)
        self.assertEqual(r.data["title"], "GM")

    def test_trajectory_endpoint(self):
        p_user, p_hist = patch_api()
        with p_user, p_hist:
            r = self.client.get("/api/players/DrNykterstein/trajectory/")
        self.assertEqual(r.status_code, 200)
        self.assertIn("blitz", r.data["rating_history"])

    def test_profile_endpoint_502_on_failure(self):
        with mock.patch("apps.players.services.fetch_player", side_effect=Exception("boom")):
            r = self.client.get("/api/players/ghost/")
        self.assertEqual(r.status_code, 502)
