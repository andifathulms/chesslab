from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="BlunderSquare",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("square", models.CharField(db_index=True, max_length=2)),
                (
                    "piece_type",
                    models.CharField(
                        choices=[
                            ("P", "Pawn"),
                            ("N", "Knight"),
                            ("B", "Bishop"),
                            ("R", "Rook"),
                            ("Q", "Queen"),
                            ("K", "King"),
                            ("ALL", "All"),
                        ],
                        max_length=3,
                    ),
                ),
                (
                    "game_phase",
                    models.CharField(
                        choices=[
                            ("OPENING", "Opening"),
                            ("MIDDLEGAME", "Middlegame"),
                            ("ENDGAME", "Endgame"),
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
                ("blunder_count", models.IntegerField(default=0)),
                ("total_games_context", models.IntegerField(default=0)),
                ("blunder_rate", models.FloatField(default=0.0)),
            ],
            options={"ordering": ["square"]},
        ),
        migrations.AddIndex(
            model_name="blundersquare",
            index=models.Index(
                fields=["piece_type", "game_phase", "rating_bracket"],
                name="blunders_bl_piece_t_2f1b7a_idx",
            ),
        ),
        migrations.AddConstraint(
            model_name="blundersquare",
            constraint=models.UniqueConstraint(
                fields=("square", "piece_type", "game_phase", "rating_bracket"),
                name="uniq_blunder_dimensions",
            ),
        ),
    ]
