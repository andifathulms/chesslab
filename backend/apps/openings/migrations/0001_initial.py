import django.db.models.deletion
from django.db import migrations, models

from apps.common.db import run_pg_sql


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.RunPython(
            run_pg_sql("CREATE EXTENSION IF NOT EXISTS timescaledb;"),
            migrations.RunPython.noop,
        ),
        migrations.CreateModel(
            name="Opening",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("eco_code", models.CharField(db_index=True, max_length=3)),
                ("name", models.CharField(db_index=True, max_length=200)),
                ("variation", models.CharField(blank=True, default="", max_length=200)),
                ("pgn_moves", models.TextField(blank=True, default="")),
                ("uci_moves", models.TextField(blank=True, default="")),
                (
                    "first_move",
                    models.CharField(
                        choices=[
                            ("e4", "1.e4"),
                            ("d4", "1.d4"),
                            ("c4", "1.c4"),
                            ("Nf3", "1.Nf3"),
                            ("other", "Other"),
                        ],
                        default="other",
                        max_length=8,
                    ),
                ),
                ("is_indexed", models.BooleanField(db_index=True, default=False)),
            ],
            options={"ordering": ["eco_code", "name"]},
        ),
        migrations.CreateModel(
            name="OpeningSnapshot",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("month", models.DateField(db_index=True)),
                (
                    "time_control",
                    models.CharField(
                        choices=[
                            ("BULLET", "Bullet"),
                            ("BLITZ", "Blitz"),
                            ("RAPID", "Rapid"),
                            ("CLASSICAL", "Classical"),
                            ("ALL", "All"),
                        ],
                        max_length=12,
                    ),
                ),
                (
                    "rating_bracket",
                    models.IntegerField(
                        choices=[
                            (1200, "1200"),
                            (1600, "1600"),
                            (2000, "2000"),
                            (2500, "2500+"),
                            (0, "All"),
                        ]
                    ),
                ),
                ("white_wins", models.IntegerField(default=0)),
                ("draws", models.IntegerField(default=0)),
                ("black_wins", models.IntegerField(default=0)),
                ("total_games", models.IntegerField(default=0)),
                ("white_win_rate", models.FloatField(default=0.0)),
                (
                    "opening",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="snapshots",
                        to="openings.opening",
                    ),
                ),
            ],
            options={"ordering": ["-month"]},
        ),
        migrations.AddConstraint(
            model_name="opening",
            constraint=models.UniqueConstraint(
                fields=("eco_code", "name", "variation"),
                name="uniq_opening_eco_name_variation",
            ),
        ),
        migrations.AddIndex(
            model_name="openingsnapshot",
            index=models.Index(
                fields=["opening", "time_control", "rating_bracket"],
                name="openings_op_opening_5b0e0f_idx",
            ),
        ),
        migrations.AddIndex(
            model_name="openingsnapshot",
            index=models.Index(
                fields=["month", "time_control", "rating_bracket"],
                name="openings_op_month_9c1a4d_idx",
            ),
        ),
        migrations.AddConstraint(
            model_name="openingsnapshot",
            constraint=models.UniqueConstraint(
                fields=("opening", "month", "time_control", "rating_bracket"),
                name="uniq_snapshot_dimensions",
            ),
        ),
        # Convert OpeningSnapshot into a TimescaleDB hypertable partitioned on
        # month. TimescaleDB requires the partition column to be in every unique
        # index, so drop the id-only primary key first (the composite unique
        # constraint above includes `month`; Django still uses id as its logical
        # pk, kept unique by the serial sequence).
        migrations.RunPython(
            run_pg_sql(
                "ALTER TABLE openings_openingsnapshot "
                "DROP CONSTRAINT IF EXISTS openings_openingsnapshot_pkey; "
                "SELECT create_hypertable('openings_openingsnapshot', 'month', "
                "if_not_exists => TRUE, migrate_data => TRUE);"
            ),
            migrations.RunPython.noop,
        ),
    ]
