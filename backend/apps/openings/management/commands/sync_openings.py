"""
Run the Opening Explorer sync (Build Step 2).

Examples:
  # Smoke-test one opening for last month, no writes:
  python manage.py sync_openings --limit 1 --dry-run

  # Backfill the last 6 completed months for all indexed openings:
  python manage.py sync_openings --backfill 6

  # Sync a single opening by id for a specific month:
  python manage.py sync_openings --opening 42 --month 2024-03
"""
from datetime import datetime

from django.core.management.base import BaseCommand, CommandError

from apps.common.constants import RATING_BRACKETS, TIME_CONTROLS
from apps.openings.models import Opening, OpeningSnapshot
from apps.openings.tasks.explorer_sync import (
    first_of_month,
    sync_opening_for_month,
)


class Command(BaseCommand):
    help = "Fetch Opening Explorer win/draw/loss stats into OpeningSnapshot."

    def add_arguments(self, parser):
        parser.add_argument(
            "--backfill",
            type=int,
            default=1,
            help="Number of completed months to sync (default: 1 = last month).",
        )
        parser.add_argument(
            "--month",
            type=str,
            default=None,
            help="Sync a single month YYYY-MM instead of --backfill.",
        )
        parser.add_argument(
            "--opening",
            type=int,
            default=None,
            help="Sync only this Opening id (otherwise all indexed openings).",
        )
        parser.add_argument(
            "--limit",
            type=int,
            default=None,
            help="Cap the number of openings processed (for smoke tests).",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Show the plan and estimated API calls; make no requests.",
        )

    def _months(self, options):
        if options["month"]:
            try:
                dt = datetime.strptime(options["month"], "%Y-%m")
            except ValueError as e:
                raise CommandError(f"Bad --month: {e}") from e
            return [dt.date().replace(day=1)]
        return [first_of_month(o) for o in range(1, options["backfill"] + 1)]

    def _openings(self, options):
        if options["opening"]:
            qs = Opening.objects.filter(id=options["opening"])
        else:
            qs = Opening.objects.filter(is_indexed=True)
        qs = qs.order_by("id")
        if options["limit"]:
            qs = qs[: options["limit"]]
        return qs

    def handle(self, *args, **options):
        months = self._months(options)
        openings = list(self._openings(options))
        calls_per_opening = len(TIME_CONTROLS) * len(RATING_BRACKETS)
        planned = len(openings) * len(months) * calls_per_opening

        self.stdout.write(
            f"Openings: {len(openings)} · months: "
            f"{', '.join(m.strftime('%Y-%m') for m in months)} · "
            f"~{planned} API calls (~{planned // 60} min at 1s each)."
        )

        if options["dry_run"]:
            self.stdout.write(self.style.WARNING("Dry run — no requests made."))
            return

        if not openings:
            raise CommandError("No openings matched. Did you run seed_openings?")

        before = OpeningSnapshot.objects.count()
        for target in months:
            month_str = target.strftime("%Y-%m")
            self.stdout.write(f"→ {month_str}")
            for opening in openings:
                sync_opening_for_month(opening, target, month_str)
        after = OpeningSnapshot.objects.count()

        self.stdout.write(
            self.style.SUCCESS(
                f"Done. Snapshots: {before} → {after} (+{after - before})."
            )
        )
