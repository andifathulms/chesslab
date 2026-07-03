"""Tests for puzzle processing → BlunderSquare aggregation (Build Step 5)."""
import csv
import tempfile

import chess
from django.core.management import call_command
from rest_framework.test import APITestCase

from apps.blunders.management.commands.process_puzzles import (
    get_game_phase,
    get_rating_bracket,
    process_puzzle_row,
)
from apps.blunders.models import BlunderSquare

START_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
# Lone king-and-pawn endgame, deep into the game (fullmove 40).
ENDGAME_FEN = "8/8/8/4k3/8/4K3/4P3/8 w - - 0 40"
# Fully-populated middlegame position at move 15.
MIDGAME_FEN = "r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R w KQkq - 4 15"

PUZZLE_COLS = [
    "PuzzleId", "FEN", "Moves", "Rating", "RatingDeviation",
    "Popularity", "NbPlays", "Themes", "GameUrl", "OpeningTags",
]


class PuzzleLogicTests(APITestCase):
    def test_game_phase_opening(self):
        self.assertEqual(get_game_phase(chess.Board(START_FEN)), "OPENING")

    def test_game_phase_endgame(self):
        # 1 pawn = 1 material point < 26 → endgame (and past move 10).
        self.assertEqual(get_game_phase(chess.Board(ENDGAME_FEN)), "ENDGAME")

    def test_game_phase_middlegame(self):
        self.assertEqual(get_game_phase(chess.Board(MIDGAME_FEN)), "MIDDLEGAME")

    def test_rating_brackets(self):
        self.assertEqual(get_rating_bracket(1399), 1200)
        self.assertEqual(get_rating_bracket(1400), 1600)
        self.assertEqual(get_rating_bracket(1799), 1600)
        self.assertEqual(get_rating_bracket(1800), 2000)
        self.assertEqual(get_rating_bracket(2200), 2500)

    def test_process_row_extracts_square_and_piece(self):
        row = {"FEN": START_FEN, "Moves": "e2e4 e7e5", "Rating": "1500"}
        ctx = process_puzzle_row(row)
        self.assertEqual(ctx["square"], "e2")
        self.assertEqual(ctx["piece_type"], "P")
        self.assertEqual(ctx["game_phase"], "OPENING")
        self.assertEqual(ctx["rating_bracket"], 1600)

    def test_process_row_bad_data_returns_none(self):
        self.assertIsNone(process_puzzle_row({"FEN": "garbage", "Moves": "e2e4", "Rating": "1500"}))
        self.assertIsNone(process_puzzle_row({"FEN": START_FEN, "Moves": "", "Rating": "1500"}))


def write_csv(rows):
    f = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, newline="")
    writer = csv.DictWriter(f, fieldnames=PUZZLE_COLS)
    writer.writeheader()
    for r in rows:
        full = {c: "" for c in PUZZLE_COLS}
        full.update(r)
        writer.writerow(full)
    f.close()
    return f.name


class ProcessPuzzlesCommandTests(APITestCase):
    def test_aggregation_and_rates(self):
        # Two opening pawn blunders (e2, d2), both in the 1600 bracket.
        path = write_csv([
            {"PuzzleId": "p1", "FEN": START_FEN, "Moves": "e2e4 e7e5", "Rating": "1500"},
            {"PuzzleId": "p2", "FEN": START_FEN, "Moves": "d2d4 d7d5", "Rating": "1500"},
        ])
        call_command("process_puzzles", path)

        # Within (P, OPENING, 1600) each square holds half the slice's blunders.
        e2 = BlunderSquare.objects.get(
            square="e2", piece_type="P", game_phase="OPENING", rating_bracket=1600
        )
        self.assertEqual(e2.blunder_count, 1)
        self.assertEqual(e2.total_games_context, 2)
        self.assertAlmostEqual(e2.blunder_rate, 0.5)

        # Rolled-up ALL/ALL/all-brackets slice also carries both squares.
        rollup = BlunderSquare.objects.filter(
            piece_type="ALL", game_phase="ALL", rating_bracket=0
        )
        self.assertEqual(rollup.count(), 2)
        self.assertAlmostEqual(sum(b.blunder_rate for b in rollup), 1.0)

    def test_rebuild_is_idempotent(self):
        path = write_csv([
            {"PuzzleId": "p1", "FEN": START_FEN, "Moves": "e2e4 e7e5", "Rating": "1500"},
        ])
        call_command("process_puzzles", path)
        first = BlunderSquare.objects.count()
        call_command("process_puzzles", path)  # wipes + rebuilds
        self.assertEqual(BlunderSquare.objects.count(), first)


class BlunderHeatmapEndpointTests(APITestCase):
    def setUp(self):
        path = write_csv([
            {"PuzzleId": "p1", "FEN": START_FEN, "Moves": "e2e4 e7e5", "Rating": "1500"},
            {"PuzzleId": "p2", "FEN": START_FEN, "Moves": "d2d4 d7d5", "Rating": "1500"},
        ])
        call_command("process_puzzles", path)

    def test_default_slice_returns_squares(self):
        r = self.client.get("/api/blunders/heatmap/")
        self.assertEqual(r.status_code, 200)
        self.assertIn("e2", r.data["squares"])
        self.assertIn("d2", r.data["squares"])

    def test_filtered_slice(self):
        r = self.client.get("/api/blunders/heatmap/?bracket=1600&phase=OPENING&piece=P")
        self.assertEqual(r.status_code, 200)
        self.assertAlmostEqual(r.data["squares"]["e2"]["blunder_rate"], 0.5)
