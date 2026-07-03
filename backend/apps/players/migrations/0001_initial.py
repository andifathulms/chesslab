import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="PlayerProfile",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("lichess_username", models.CharField(db_index=True, max_length=64, unique=True)),
                ("fetched_at", models.DateTimeField(default=django.utils.timezone.now)),
                ("bullet_rating", models.IntegerField(blank=True, null=True)),
                ("blitz_rating", models.IntegerField(blank=True, null=True)),
                ("rapid_rating", models.IntegerField(blank=True, null=True)),
                ("classical_rating", models.IntegerField(blank=True, null=True)),
                ("total_games", models.IntegerField(default=0)),
                ("win_rate", models.FloatField(blank=True, null=True)),
                ("country", models.CharField(blank=True, default="", max_length=8)),
                ("title", models.CharField(blank=True, default="", max_length=8)),
                ("rating_history", models.JSONField(blank=True, default=dict)),
            ],
            options={"ordering": ["lichess_username"]},
        ),
    ]
