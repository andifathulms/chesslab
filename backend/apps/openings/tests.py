"""Tests for opening seeding / indexing logic."""
from django.test import TestCase

from apps.openings.management.commands.seed_openings import Command
from apps.openings.models import Opening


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
