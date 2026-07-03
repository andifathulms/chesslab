"""Tests for opening seeding / indexing logic."""
from datetime import date
from unittest import mock

from django.core.management import call_command
from django.test import TestCase

from apps.openings.management.commands.seed_openings import Command
from apps.openings.models import Opening, OpeningSnapshot


def mk(name, variation, uci, first_move="e4"):
    return Opening.objects.create(
        eco_code="B90" if "Najdorf" in variation else "A00",
        name=name,
        variation=variation,
        uci_moves=uci,
        first_move=first_move,
    )


class CuratedIndexingTests(TestCase):
    def test_curated_variation_indexed_over_shorter_junk(self):
        # A famous but deep line …
        najdorf = mk(
            "Sicilian Defense",
            "Najdorf Variation",
            "e2e4 c7c5 g1f3 d7d6 d2d4 c5d4 f3d4 g8f6 b1c3 a7a6",
        )
        # … and a short novelty that the fewest-plies fill would otherwise prefer.
        grob = mk("Grob Opening", "", "g2g4", first_move="other")
        # Some mainstream filler.
        for i in range(5):
            mk("Filler Opening", f"Line {i}", "e2e4 e7e5")

        indexed = Command()._reindex(Opening, index_top=3)

        najdorf.refresh_from_db()
        grob.refresh_from_db()
        self.assertTrue(najdorf.is_indexed, "curated Najdorf must be indexed")
        self.assertFalse(grob.is_indexed, "novelty must not displace curated line")
        self.assertLessEqual(indexed, 3)

    def test_exact_index_count(self):
        mk("Sicilian Defense", "Najdorf Variation", "e2e4 c7c5")
        for i in range(20):
            mk("Filler", f"L{i}", "e2e4 e7e5")
        indexed = Command()._reindex(Opening, index_top=10)
        self.assertEqual(indexed, 10)


# --- Explorer sync pipeline (Build Step 2 verification, mocked Lichess API) ---

def fake_stats(white, draws, black):
    """Build a canned Opening Explorer response."""
    return {"white": white, "draws": draws, "black": black, "moves": []}


class ExplorerSyncTests(TestCase):
    def setUp(self):
        self.opening = Opening.objects.create(
            eco_code="B90",
            name="Sicilian Defense",
            variation="Najdorf",
            uci_moves="e2e4 c7c5 g1f3 d7d6",
            first_move="e4",
            is_indexed=True,
        )

    @mock.patch("apps.openings.tasks.explorer_sync.fetch_opening_stats")
    def test_sync_creates_snapshots_all_dims(self, m):
        from apps.openings.tasks.explorer_sync import sync_opening_for_month

        m.return_value = fake_stats(50, 20, 30)  # total 100, white 50%
        sync_opening_for_month(self.opening, date(2024, 3, 1), "2024-03")

        # 3 time controls × 4 brackets = 12 snapshots.
        snaps = OpeningSnapshot.objects.filter(opening=self.opening)
        self.assertEqual(snaps.count(), 12)
        s = snaps.first()
        self.assertEqual(s.total_games, 100)
        self.assertAlmostEqual(s.white_win_rate, 0.5)

    @mock.patch("apps.openings.tasks.explorer_sync.fetch_opening_stats")
    def test_low_volume_positions_skipped(self, m):
        from apps.openings.tasks.explorer_sync import sync_opening_for_month

        m.return_value = fake_stats(3, 2, 4)  # total 9 < MIN_GAMES
        sync_opening_for_month(self.opening, date(2024, 3, 1), "2024-03")
        self.assertEqual(OpeningSnapshot.objects.count(), 0)

    @mock.patch("apps.openings.tasks.explorer_sync.fetch_opening_stats")
    def test_resync_updates_not_duplicates(self, m):
        from apps.openings.tasks.explorer_sync import sync_opening_for_month

        m.return_value = fake_stats(50, 20, 30)
        sync_opening_for_month(self.opening, date(2024, 3, 1), "2024-03")
        m.return_value = fake_stats(80, 10, 10)  # same month re-synced
        sync_opening_for_month(self.opening, date(2024, 3, 1), "2024-03")

        self.assertEqual(OpeningSnapshot.objects.count(), 12)  # not 24
        s = OpeningSnapshot.objects.first()
        self.assertEqual(s.white_wins, 80)
        self.assertAlmostEqual(s.white_win_rate, 0.8)

    @mock.patch("apps.openings.tasks.explorer_sync.fetch_opening_stats")
    def test_one_bad_call_does_not_abort_run(self, m):
        from apps.openings.tasks.explorer_sync import sync_opening_for_month

        # First call raises, the rest succeed → 11 of 12 snapshots written.
        m.side_effect = [Exception("429 boom")] + [fake_stats(50, 20, 30)] * 11
        sync_opening_for_month(self.opening, date(2024, 3, 1), "2024-03")
        self.assertEqual(OpeningSnapshot.objects.count(), 11)

    @mock.patch("apps.openings.tasks.explorer_sync.fetch_opening_stats")
    def test_sync_command_single_opening(self, m):
        m.return_value = fake_stats(50, 20, 30)
        call_command("sync_openings", "--opening", str(self.opening.id), "--month", "2024-03")
        self.assertEqual(OpeningSnapshot.objects.count(), 12)

    def test_sync_command_dry_run_makes_no_requests(self):
        with mock.patch("apps.openings.tasks.explorer_sync.fetch_opening_stats") as m:
            call_command("sync_openings", "--backfill", "6", "--dry-run")
            m.assert_not_called()
        self.assertEqual(OpeningSnapshot.objects.count(), 0)


class LichessClientTests(TestCase):
    def test_play_param_normalized_to_comma_separated(self):
        from apps.common import lichess

        captured = {}

        class Resp:
            status_code = 200

            def raise_for_status(self):
                pass

            def json(self):
                return fake_stats(1, 1, 1)

        def fake_get(url, headers=None, params=None, timeout=None):
            captured.update(params)
            return Resp()

        with mock.patch.object(lichess, "requests") as req, \
                mock.patch.object(lichess.time, "sleep"):
            req.get.side_effect = fake_get
            lichess.fetch_opening_stats("e2e4 e7e5 g1f3", ["blitz"], [1600], "2024-01", "2024-01")

        # The Explorer requires comma-separated UCI, not the space-separated
        # form we store in the DB.
        self.assertEqual(captured["play"], "e2e4,e7e5,g1f3")

    def test_retry_backs_off_on_429_then_succeeds(self):
        from apps.common import lichess

        class Resp:
            def __init__(self, code):
                self.status_code = code

            def raise_for_status(self):
                pass

            def json(self):
                return {"ok": True}

        responses = [Resp(429), Resp(200)]

        with mock.patch.object(lichess, "requests") as req, \
                mock.patch.object(lichess.time, "sleep") as slept:
            req.get.side_effect = lambda *a, **k: responses.pop(0)
            out = lichess.lichess_get_with_retry("http://x", {}, delay=0)

        self.assertEqual(out, {"ok": True})
        self.assertTrue(slept.called)  # backed off before retrying
