"""
Process the Lichess puzzle database CSV into BlunderSquare aggregates.

Puzzle CSV columns:
  PuzzleId, FEN, Moves, Rating, RatingDeviation, Popularity, NbPlays, Themes,
  GameUrl, OpeningTags

Each puzzle is a position where a blunder was just played. We track the square
the first puzzle move originates from as the "blunder square", sliced by piece
type, game phase and rating bracket. Aggregates are written into BlunderSquare.
"""
import csv
from collections import defaultdict

import chess
from django.core.management.base import BaseCommand


def get_game_phase(board: chess.Board) -> str:
    """Opening: ≤10 full moves. Endgame: <26 material points. Else middlegame."""
    if board.fullmove_number <= 10:
        return "OPENING"
    material = sum(
        len(board.pieces(pt, c)) * val
        for c in [chess.WHITE, chess.BLACK]
        for pt, val in [
            (chess.QUEEN, 9),
            (chess.ROOK, 5),
            (chess.BISHOP, 3),
            (chess.KNIGHT, 3),
            (chess.PAWN, 1),
        ]
    )
    return "ENDGAME" if material < 26 else "MIDDLEGAME"


def get_rating_bracket(rating: int) -> int:
    if rating < 1400:
        return 1200
    if rating < 1800:
        return 1600
    if rating < 2200:
        return 2000
    return 2500


def process_puzzle_row(row: dict):
    """Extract blunder context from a single puzzle row, or None on any error."""
    try:
        board = chess.Board(row["FEN"])
        moves = row["Moves"].split()
        if not moves:
            return None
        blunder_move = chess.Move.from_uci(moves[0])
        from_sq = blunder_move.from_square
        piece = board.piece_at(from_sq)
        if piece is None:
            return None
        return {
            "square": chess.square_name(from_sq),
            "piece_type": piece.symbol().upper(),
            "game_phase": get_game_phase(board),
            "rating_bracket": get_rating_bracket(int(row["Rating"])),
        }
    except Exception:
        return None


class Command(BaseCommand):
    help = "Aggregate the Lichess puzzle CSV into BlunderSquare rows."

    def add_arguments(self, parser):
        parser.add_argument("csv_path", type=str, help="Path to puzzle CSV.")
        parser.add_argument(
            "--limit",
            type=int,
            default=None,
            help="Only process the first N rows (for testing).",
        )

    def handle(self, *args, **options):
        from apps.blunders.models import BlunderSquare

        # counts[(square, piece, phase, bracket)] = blunder_count
        counts = defaultdict(int)
        # per-bracket total context for computing rates
        bracket_totals = defaultdict(int)

        processed = 0
        with open(options["csv_path"], newline="") as f:
            reader = csv.DictReader(f)
            for i, row in enumerate(reader):
                if options["limit"] and i >= options["limit"]:
                    break
                ctx = process_puzzle_row(row)
                if ctx is None:
                    continue
                processed += 1
                bracket = ctx["rating_bracket"]
                bracket_totals[bracket] += 1
                # Store per exact dims plus rolled-up ALL slices.
                for piece in (ctx["piece_type"], "ALL"):
                    for phase in (ctx["game_phase"], "ALL"):
                        for br in (bracket, 0):
                            counts[(ctx["square"], piece, phase, br)] += 1

        # Total context per (piece, phase, bracket) for rate denominators.
        totals = defaultdict(int)
        for (square, piece, phase, br), n in counts.items():
            totals[(piece, phase, br)] += n

        BlunderSquare.objects.all().delete()
        objs = []
        for (square, piece, phase, br), n in counts.items():
            denom = totals[(piece, phase, br)] or 1
            objs.append(
                BlunderSquare(
                    square=square,
                    piece_type=piece,
                    game_phase=phase,
                    rating_bracket=br,
                    blunder_count=n,
                    total_games_context=denom,
                    blunder_rate=n / denom,
                )
            )
        BlunderSquare.objects.bulk_create(objs, batch_size=1000)

        self.stdout.write(
            self.style.SUCCESS(
                f"Processed {processed} puzzles → {len(objs)} BlunderSquare rows."
            )
        )
