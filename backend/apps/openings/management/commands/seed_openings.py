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

        # Precompute UCI once so we can both store it and rank by ply count.
        for row in rows:
            row["_uci"] = row.get("uci") or pgn_to_uci(row.get("pgn", ""))
            row["_plies"] = len(row["_uci"].split()) if row["_uci"] else 0

        # Popularity proxy: the broadest, earliest positions (fewest plies) are
        # the highest-traffic ones, so index the N shortest lines. Ties broken
        # by ECO order for determinism.
        ranked = sorted(rows, key=lambda r: (r["_plies"], r["eco"], r["name"]))
        indexed_ids = {id(r) for r in ranked[: options["index_top"]]}

        created, updated = 0, 0
        for row in rows:
            pgn = row.get("pgn", "")
            defaults = {
                "pgn_moves": pgn,
                "uci_moves": row["_uci"],
                "first_move": first_move_label(pgn),
                "is_indexed": id(row) in indexed_ids,
            }
            obj, was_created = Opening.objects.update_or_create(
                eco_code=row["eco"],
                name=row["name"],
                variation=row.get("variation", ""),
                defaults=defaults,
            )
            created += was_created
            updated += not was_created

        total = Opening.objects.count()
        indexed = Opening.objects.filter(is_indexed=True).count()
        self.stdout.write(
            self.style.SUCCESS(
                f"Seed complete: {created} created, {updated} updated. "
                f"Total openings={total}, indexed={indexed}."
            )
        )
