"""API tests for the opening endpoints (Build Step 3)."""
from datetime import date

from rest_framework.test import APITestCase

from apps.openings.models import Opening, OpeningSnapshot


def make_snapshot(opening, month, tc="BLITZ", bracket=1600, w=40, d=20, b=40):
    total = w + d + b
    return OpeningSnapshot.objects.create(
        opening=opening,
        month=month,
        time_control=tc,
        rating_bracket=bracket,
        white_wins=w,
        draws=d,
        black_wins=b,
        total_games=total,
        white_win_rate=w / total,
    )


class OpeningEndpointTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.najdorf = Opening.objects.create(
            eco_code="B90",
            name="Sicilian Defense",
            variation="Najdorf Variation",
            pgn_moves="1. e4 c5 2. Nf3 d6 3. d4 cxd4 4. Nxd4 Nf6 5. Nc3 a6",
            uci_moves="e2e4 c7c5 g1f3 d7d6 d2d4 c5d4 f3d4 g8f6 b1c3 a7a6",
            first_move="e4",
            is_indexed=True,
        )
        cls.french = Opening.objects.create(
            eco_code="C00",
            name="French Defense",
            variation="",
            pgn_moves="1. e4 e6",
            uci_moves="e2e4 e7e6",
            first_move="e4",
            is_indexed=True,
        )
        cls.london = Opening.objects.create(
            eco_code="D02",
            name="London System",
            variation="",
            pgn_moves="1. d4 d5 2. Nf3 Nf6 3. Bf4",
            uci_moves="d2d4 d7d5 g1f3 g8f6 c1f4",
            first_move="d4",
            is_indexed=True,
        )
        # Two months of data so history / trending have something to diff.
        make_snapshot(cls.najdorf, date(2024, 1, 1), w=100, d=50, b=90)
        make_snapshot(cls.najdorf, date(2024, 2, 1), w=200, d=60, b=140)
        # A different bracket present only in the latest month.
        make_snapshot(cls.najdorf, date(2024, 2, 1), bracket=2000, w=30, d=20, b=50)

    def test_search_by_name(self):
        r = self.client.get("/api/openings/search/?q=sicilian")
        self.assertEqual(r.status_code, 200)
        ecos = [o["eco_code"] for o in r.data["results"]]
        self.assertIn("B90", ecos)

    def test_search_by_eco(self):
        r = self.client.get("/api/openings/search/?q=B90")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(any(o["eco_code"] == "B90" for o in r.data["results"]))

    def test_detail_includes_latest_snapshots_all_brackets(self):
        r = self.client.get(f"/api/openings/{self.najdorf.id}/")
        self.assertEqual(r.status_code, 200)
        brackets = {s["rating_bracket"] for s in r.data["latest_snapshots"]}
        # Both the 1600 and the sparse 2000 bracket must survive.
        self.assertEqual(brackets, {1600, 2000})

    def test_winrate_percentages_computed(self):
        r = self.client.get(f"/api/openings/{self.najdorf.id}/stats/?bracket=2000")
        self.assertEqual(r.status_code, 200)
        snap = r.data[0]
        self.assertEqual(snap["white_pct"], 30.0)  # 30 / 100
        self.assertEqual(snap["black_pct"], 50.0)

    def test_history_aggregates_by_month_sorted(self):
        r = self.client.get(f"/api/openings/{self.najdorf.id}/history/")
        self.assertEqual(r.status_code, 200)
        history = r.data["history"]
        months = [h["month"] for h in history]
        self.assertEqual(months, sorted(months))
        feb = next(h for h in history if h["month"] == "2024-02")
        # Feb sums 1600 (400) + 2000 (100) game rows.
        self.assertEqual(feb["total"], 500)

    def test_trending_returns_movers(self):
        r = self.client.get("/api/openings/trending/")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(any(m["eco_code"] == "B90" for m in r.data))

    def test_matchups_share_first_move(self):
        r = self.client.get(f"/api/openings/{self.najdorf.id}/matchups/")
        self.assertEqual(r.status_code, 200)
        ecos = {o["eco_code"] for o in r.data}
        self.assertIn("C00", ecos)  # French — also 1.e4
        self.assertNotIn("D02", ecos)  # London — 1.d4, excluded


class TrendAndMetaTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.a = Opening.objects.create(
            eco_code="B90", name="Sicilian Defense", variation="Najdorf", first_move="e4"
        )
        cls.b = Opening.objects.create(
            eco_code="C00", name="French Defense", variation="", first_move="e4"
        )
        jan, feb = date(2024, 1, 1), date(2024, 2, 1)
        # A: Jan total 100 → Feb total 150 (a +50% mover); Feb white 60%, black 10%.
        make_snapshot(cls.a, jan, w=60, d=20, b=20)          # total 100
        make_snapshot(cls.a, feb, w=90, d=45, b=15)          # total 150
        # B: higher volume overall; Feb white 40%, black 30%.
        make_snapshot(cls.b, jan, w=80, d=40, b=80)          # total 200
        make_snapshot(cls.b, feb, w=72, d=54, b=54)          # total 180

    # --- Trend heatmap ---
    def test_heatmap_months_and_mom_change(self):
        r = self.client.get("/api/trends/heatmap/?tc=BLITZ&bracket=1600")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["months"], ["2024-01", "2024-02"])
        row_a = next(x for x in r.data["rows"] if x["opening"]["eco_code"] == "B90")
        self.assertIsNone(row_a["cells"][0]["pct_change"])   # first month: no prior
        self.assertEqual(row_a["cells"][1]["pct_change"], 50.0)  # 100 → 150

    def test_heatmap_rows_sorted_by_volume(self):
        r = self.client.get("/api/trends/heatmap/?tc=BLITZ&bracket=1600")
        # B volume 380 > A volume 250, so B comes first.
        self.assertEqual(r.data["rows"][0]["opening"]["eco_code"], "C00")

    def test_heatmap_empty_slice(self):
        r = self.client.get("/api/trends/heatmap/?tc=CLASSICAL&bracket=2500")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["rows"], [])

    # --- Rating meta ---
    def test_meta_uses_latest_month_and_ranks_white(self):
        r = self.client.get("/api/meta/?bracket=1600&color=white&tc=BLITZ")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["month"], "2024-02")
        # A white 90/150 = 60% beats B white 72/180 = 40%.
        self.assertEqual(r.data["top_by_win_rate"][0]["opening"]["eco_code"], "B90")
        self.assertEqual(r.data["top_by_win_rate"][0]["win_rate"], 60.0)
        # Most common by volume: B (180) > A (150).
        self.assertEqual(r.data["most_common"][0]["opening"]["eco_code"], "C00")

    def test_meta_black_flips_ranking(self):
        r = self.client.get("/api/meta/?bracket=1600&color=black&tc=BLITZ")
        # A black 15/150 = 10%, B black 54/180 = 30% → B on top.
        self.assertEqual(r.data["top_by_win_rate"][0]["opening"]["eco_code"], "C00")
        self.assertEqual(r.data["top_by_win_rate"][0]["win_rate"], 30.0)
