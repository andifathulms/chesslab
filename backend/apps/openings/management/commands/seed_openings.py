"""
Seed the Opening table from ECO reference data.

By default loads the bundled ``data/eco_openings.json``. You may pass a CSV
exported from github.com/lichess-org/chess-openings (columns: eco, name, pgn)
via ``--csv`` and it is converted on the fly.

UCI moves and the coarse ``first_move`` label are derived from the PGN with
python-chess, so the seed file only needs to carry SAN move text.
"""
import csv
import json
from pathlib import Path

import chess
import chess.pgn
import io

from django.conf import settings
from django.core.management.base import BaseCommand

FIRST_MOVE_MAP = {"e4": "e4", "d4": "d4", "c4": "c4", "Nf3": "Nf3"}


def pgn_to_uci(pgn_moves: str) -> str:
    """Convert a SAN move string (with move numbers) to space-separated UCI."""
    game = chess.pgn.read_game(io.StringIO(pgn_moves))
    if game is None:
        return ""
    board = game.board()
    ucis = []
    for move in game.mainline_moves():
        ucis.append(move.uci())
        board.push(move)
    return " ".join(ucis)


def first_move_label(pgn_moves: str) -> str:
    game = chess.pgn.read_game(io.StringIO(pgn_moves))
    if game is None:
        return "other"
    board = game.board()
    for move in game.mainline_moves():
        san = board.san(move)
        return FIRST_MOVE_MAP.get(san, "other")
    return "other"


class Command(BaseCommand):
    help = "Seed the Opening table with ECO reference data."

    def add_arguments(self, parser):
        parser.add_argument(
            "--csv",
            type=str,
            default=None,
            help="Path to a lichess chess-openings CSV (eco,name,pgn).",
        )
        parser.add_argument(
            "--index-top",
            type=int,
            default=200,
            help="Mark the first N openings (by ECO order) as is_indexed.",
        )

    def _load_rows(self, csv_path):
        if csv_path:
            with open(csv_path, newline="") as f:
                reader = csv.DictReader(f, delimiter="\t")
                rows = []
                for r in reader:
                    rows.append(
                        {
                            "eco": r.get("eco", "").strip(),
                            "name": r.get("name", "").strip(),
                            "variation": "",
                            "pgn": r.get("pgn", "").strip(),
                        }
                    )
                return rows
        seed_path = Path(settings.BASE_DIR) / "data" / "eco_openings.json"
        with open(seed_path) as f:
            return json.load(f)

    def handle(self, *args, **options):
        from apps.openings.models import Opening

        rows = self._load_rows(options["csv"])
        rows.sort(key=lambda r: (r["eco"], r["name"], r.get("variation", "")))

        created, updated = 0, 0
        for row in rows:
            pgn = row.get("pgn", "")
            defaults = {
                "pgn_moves": pgn,
                "uci_moves": row.get("uci") or pgn_to_uci(pgn),
                "first_move": first_move_label(pgn),
            }
            _, was_created = Opening.objects.update_or_create(
                eco_code=row["eco"],
                name=row["name"],
                variation=row.get("variation", ""),
                defaults=defaults,
            )
            created += was_created
            updated += not was_created

        # Index in a second pass over persisted rows so the count is exact even
        # when source rows collide on (eco, name, variation) via transposition.
        # Popularity proxy: mainstream first moves (e4/d4/c4/Nf3) rank above
        # novelties (Grob, Amar, …) so the sync doesn't waste calls on junk;
        # within that, the broadest/earliest positions (fewest plies) come first.
        Opening.objects.update(is_indexed=False)
        mainstream = {"e4", "d4", "c4", "Nf3"}
        ranked = sorted(
            Opening.objects.all(),
            key=lambda o: (
                0 if o.first_move in mainstream else 1,
                len(o.uci_moves.split()),
                o.eco_code,
                o.name,
            ),
        )
        top_ids = [o.id for o in ranked[: options["index_top"]]]
        Opening.objects.filter(id__in=top_ids).update(is_indexed=True)

        total = Opening.objects.count()
        indexed = Opening.objects.filter(is_indexed=True).count()
        self.stdout.write(
            self.style.SUCCESS(
                f"Seed complete: {created} created, {updated} updated. "
                f"Total openings={total}, indexed={indexed}."
            )
        )
