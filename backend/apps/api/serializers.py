from rest_framework import serializers

from apps.blunders.models import BlunderSquare
from apps.openings.models import Opening, OpeningSnapshot
from apps.players.models import PlayerProfile
from apps.pulse.models import ChessPulseSnapshot


class OpeningSerializer(serializers.ModelSerializer):
    class Meta:
        model = Opening
        fields = [
            "id",
            "eco_code",
            "name",
            "variation",
            "pgn_moves",
            "uci_moves",
            "first_move",
            "is_indexed",
        ]


class WinRateSerializer(serializers.ModelSerializer):
    """
    Win rates are always computed at serialize time from raw counts — never
    stored as percentages. Emits {white_pct, draw_pct, black_pct, total_games}.
    """

    white_pct = serializers.SerializerMethodField()
    draw_pct = serializers.SerializerMethodField()
    black_pct = serializers.SerializerMethodField()

    class Meta:
        model = OpeningSnapshot
        fields = [
            "id",
            "month",
            "time_control",
            "rating_bracket",
            "white_wins",
            "draws",
            "black_wins",
            "total_games",
            "white_pct",
            "draw_pct",
            "black_pct",
        ]

    def get_white_pct(self, obj):
        if not obj.total_games:
            return None
        return round(obj.white_wins / obj.total_games * 100, 1)

    def get_draw_pct(self, obj):
        if not obj.total_games:
            return None
        return round(obj.draws / obj.total_games * 100, 1)

    def get_black_pct(self, obj):
        if not obj.total_games:
            return None
        return round(obj.black_wins / obj.total_games * 100, 1)


class OpeningDetailSerializer(OpeningSerializer):
    """Opening plus its most recent snapshot per bracket (ALL time controls)."""

    latest_snapshots = serializers.SerializerMethodField()

    class Meta(OpeningSerializer.Meta):
        fields = OpeningSerializer.Meta.fields + ["latest_snapshots"]

    def get_latest_snapshots(self, obj):
        # Return every snapshot for the latest few months (all time controls ×
        # brackets), not a flat row cap — otherwise a sparse bracket can drop
        # out entirely and the detail page's bracket selector shows no data.
        recent_months = list(
            obj.snapshots.order_by("-month")
            .values_list("month", flat=True)
            .distinct()[:3]
        )
        if not recent_months:
            return []
        snaps = obj.snapshots.filter(month__in=recent_months).order_by("-month")
        return WinRateSerializer(snaps, many=True).data


class BlunderSquareSerializer(serializers.ModelSerializer):
    class Meta:
        model = BlunderSquare
        fields = [
            "square",
            "piece_type",
            "game_phase",
            "rating_bracket",
            "blunder_count",
            "total_games_context",
            "blunder_rate",
        ]


class PlayerProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = PlayerProfile
        fields = [
            "lichess_username",
            "fetched_at",
            "bullet_rating",
            "blitz_rating",
            "rapid_rating",
            "classical_rating",
            "total_games",
            "win_rate",
            "country",
            "title",
            "rating_history",
        ]


class ChessPulseSnapshotSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChessPulseSnapshot
        fields = [
            "captured_at",
            "games_per_minute",
            "top_openings",
            "time_control_breakdown",
            "rating_distribution",
        ]
