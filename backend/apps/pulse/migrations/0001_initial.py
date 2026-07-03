import django.utils.timezone
from django.db import migrations, models

from apps.common.db import run_pg_sql


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="ChessPulseSnapshot",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("captured_at", models.DateTimeField(db_index=True, default=django.utils.timezone.now)),
                ("games_per_minute", models.IntegerField(default=0)),
                ("top_openings", models.JSONField(blank=True, default=list)),
                ("time_control_breakdown", models.JSONField(blank=True, default=dict)),
                ("rating_distribution", models.JSONField(blank=True, default=dict)),
            ],
            options={"ordering": ["-captured_at"]},
        ),
        migrations.RunPython(
            run_pg_sql(
                "ALTER TABLE pulse_chesspulsesnapshot "
                "DROP CONSTRAINT IF EXISTS pulse_chesspulsesnapshot_pkey; "
                "SELECT create_hypertable('pulse_chesspulsesnapshot', 'captured_at', "
                "if_not_exists => TRUE, migrate_data => TRUE);"
            ),
            migrations.RunPython.noop,
        ),
    ]
