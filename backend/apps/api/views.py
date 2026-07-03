"""DRF views for all ChessLab endpoints."""
from collections import defaultdict
from datetime import date

from django.db.models import Q, Sum
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.generics import ListAPIView
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.blunders.models import BlunderSquare
from apps.openings.models import Opening, OpeningSnapshot
from apps.players.services import get_profile
from apps.pulse.models import ChessPulseSnapshot

from .serializers import (
    BlunderSquareSerializer,
    ChessPulseSnapshotSerializer,
    OpeningDetailSerializer,
    OpeningSerializer,
    PlayerProfileSerializer,
    WinRateSerializer,
)


def _bracket_param(request, default=0):
    try:
        return int(request.query_params.get("bracket", default))
    except (TypeError, ValueError):
        return default


class OpeningViewSet(viewsets.ReadOnlyModelViewSet):
    """
    /api/openings/                list + ?search=
    /api/openings/{id}/           detail
    /api/openings/search/?q=      search by name or ECO
    /api/openings/trending/       biggest movers this month
    /api/openings/{id}/stats/     win rates (optionally ?bracket=&tc=)
    /api/openings/{id}/history/   popularity over time
    /api/openings/{id}/matchups/  vs common responses
    """

    queryset = Opening.objects.all()

    def get_serializer_class(self):
        if self.action == "retrieve":
            return OpeningDetailSerializer
        return OpeningSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        search = self.request.query_params.get("search")
        if search:
            qs = qs.filter(Q(name__icontains=search) | Q(eco_code__istartswith=search))
        if self.request.query_params.get("indexed") == "true":
            qs = qs.filter(is_indexed=True)
        return qs

    @action(detail=False, methods=["get"])
    def search(self, request):
        q = request.query_params.get("q", "").strip()
        qs = self.queryset
        if q:
            qs = qs.filter(
                Q(name__icontains=q)
                | Q(variation__icontains=q)
                | Q(eco_code__istartswith=q)
            )
        page = self.paginate_queryset(qs)
        serializer = OpeningSerializer(page, many=True)
        return self.get_paginated_response(serializer.data)

    @action(detail=True, methods=["get"])
    def stats(self, request, pk=None):
        opening = self.get_object()
        snaps = opening.snapshots.all()
        bracket = _bracket_param(request, default=None)
        tc = request.query_params.get("tc")
        if bracket is not None:
            snaps = snaps.filter(rating_bracket=bracket)
        if tc:
            snaps = snaps.filter(time_control=tc.upper())
        snaps = snaps.order_by("-month")[:100]
        return Response(WinRateSerializer(snaps, many=True).data)

    @action(detail=True, methods=["get"])
    def history(self, request, pk=None):
        """Monthly popularity trend (total_games per month), summed across dims."""
        opening = self.get_object()
        tc = request.query_params.get("tc")
        bracket = _bracket_param(request, default=None)
        snaps = opening.snapshots.all()
        if tc:
            snaps = snaps.filter(time_control=tc.upper())
        if bracket:
            snaps = snaps.filter(rating_bracket=bracket)

        by_month = defaultdict(lambda: {"white": 0, "draws": 0, "black": 0, "total": 0})
        for s in snaps:
            m = by_month[s.month.strftime("%Y-%m")]
            m["white"] += s.white_wins
            m["draws"] += s.draws
            m["black"] += s.black_wins
            m["total"] += s.total_games
        history = [{"month": k, **v} for k, v in sorted(by_month.items())]
        return Response({"opening": OpeningSerializer(opening).data, "history": history})

    @action(detail=False, methods=["get"])
    def trending(self, request):
        """Openings with the biggest month-over-month change in total_games."""
        months = sorted(
            OpeningSnapshot.objects.values_list("month", flat=True).distinct()
        )
        if len(months) < 2:
            return Response([])
        latest, prev = months[-1], months[-2]

        def totals(m):
            rows = (
                OpeningSnapshot.objects.filter(month=m)
                .values("opening")
                .annotate(t=Sum("total_games"))
            )
            return {r["opening"]: r["t"] for r in rows}

        cur, old = totals(latest), totals(prev)
        movers = []
        for opening_id, cur_total in cur.items():
            prev_total = old.get(opening_id, 0)
            if prev_total == 0:
                continue
            change = (cur_total - prev_total) / prev_total
            movers.append((opening_id, change, cur_total))
        movers.sort(key=lambda x: abs(x[1]), reverse=True)
        top = movers[:20]
        openings = {o.id: o for o in Opening.objects.filter(id__in=[m[0] for m in top])}
        result = []
        for opening_id, change, cur_total in top:
            o = openings.get(opening_id)
            if not o:
                continue
            result.append(
                {
                    **OpeningSerializer(o).data,
                    "pct_change": round(change * 100, 1),
                    "total_games": cur_total,
                }
            )
        return Response(result)

    @action(detail=True, methods=["get"])
    def matchups(self, request, pk=None):
        """
        Openings that share this opening's first move — a lightweight proxy for
        "responses you'll face", each with its latest aggregate win rates.
        """
        opening = self.get_object()
        peers = (
            Opening.objects.filter(first_move=opening.first_move, is_indexed=True)
            .exclude(id=opening.id)
            .order_by("eco_code")[:15]
        )
        result = []
        for peer in peers:
            latest = peer.snapshots.order_by("-month").first()
            entry = OpeningSerializer(peer).data
            entry["latest"] = WinRateSerializer(latest).data if latest else None
            result.append(entry)
        return Response(result)


class TrendHeatmapView(APIView):
    """/api/trends/heatmap/ — openings (rows) × months (cols) with MoM % change."""

    def get(self, request):
        tc = request.query_params.get("tc", "BLITZ").upper()
        bracket = _bracket_param(request, default=1600)
        snaps = OpeningSnapshot.objects.filter(
            time_control=tc, rating_bracket=bracket
        ).select_related("opening")

        # {opening_id: {month: total}}
        grid = defaultdict(dict)
        months = set()
        openings = {}
        for s in snaps:
            key = s.month.strftime("%Y-%m")
            grid[s.opening_id][key] = s.total_games
            months.add(key)
            openings[s.opening_id] = s.opening
        months = sorted(months)

        rows = []
        for opening_id, series in grid.items():
            o = openings[opening_id]
            cells = []
            prev = None
            for m in months:
                total = series.get(m)
                if total is None or prev is None or prev == 0:
                    change = None
                else:
                    change = round((total - prev) / prev * 100, 1)
                cells.append({"month": m, "total": total, "pct_change": change})
                if total is not None:
                    prev = total
            volume = sum(v for v in series.values())
            rows.append(
                {
                    "opening": {
                        "id": o.id,
                        "eco_code": o.eco_code,
                        "name": o.name,
                        "variation": o.variation,
                    },
                    "volume": volume,
                    "cells": cells,
                }
            )
        rows.sort(key=lambda r: r["volume"], reverse=True)
        return Response({"months": months, "rows": rows[:30]})


class RatingMetaView(APIView):
    """/api/meta/?bracket=&color=&tc= — best openings at a rating bracket."""

    def get(self, request):
        bracket = _bracket_param(request, default=1600)
        color = request.query_params.get("color", "white").lower()
        tc = request.query_params.get("tc", "BLITZ").upper()

        # Use the most recent month available for this slice.
        latest = (
            OpeningSnapshot.objects.filter(rating_bracket=bracket, time_control=tc)
            .order_by("-month")
            .values_list("month", flat=True)
            .first()
        )
        if latest is None:
            return Response({"bracket": bracket, "color": color, "openings": []})

        snaps = OpeningSnapshot.objects.filter(
            rating_bracket=bracket, time_control=tc, month=latest, total_games__gte=10
        ).select_related("opening")

        entries = []
        for s in snaps:
            if not s.total_games:
                continue
            wr = (
                s.white_wins / s.total_games
                if color == "white"
                else s.black_wins / s.total_games
            )
            entries.append(
                {
                    "opening": {
                        "id": s.opening.id,
                        "eco_code": s.opening.eco_code,
                        "name": s.opening.name,
                        "variation": s.opening.variation,
                    },
                    "win_rate": round(wr * 100, 1),
                    "total_games": s.total_games,
                }
            )
        top = sorted(entries, key=lambda e: e["win_rate"], reverse=True)[:10]
        most_common = sorted(entries, key=lambda e: e["total_games"], reverse=True)[:10]
        return Response(
            {
                "bracket": bracket,
                "color": color,
                "time_control": tc,
                "month": latest.strftime("%Y-%m"),
                "top_by_win_rate": top,
                "most_common": most_common,
            }
        )


class BlunderHeatmapView(APIView):
    """/api/blunders/heatmap/?bracket=&phase=&piece= — 8×8 grid of blunder rates."""

    def get(self, request):
        bracket = _bracket_param(request, default=0)
        phase = request.query_params.get("phase", "ALL").upper()
        piece = request.query_params.get("piece", "ALL").upper()
        qs = BlunderSquare.objects.filter(
            rating_bracket=bracket, game_phase=phase, piece_type=piece
        )
        squares = {b.square: BlunderSquareSerializer(b).data for b in qs}
        return Response(
            {
                "bracket": bracket,
                "phase": phase,
                "piece": piece,
                "squares": squares,
            }
        )


class PlayerProfileView(APIView):
    """/api/players/{username}/ — cached Lichess profile."""

    def get(self, request, username):
        try:
            profile = get_profile(username)
        except Exception as e:  # noqa: BLE001
            return Response({"detail": f"Lichess lookup failed: {e}"}, status=502)
        return Response(PlayerProfileSerializer(profile).data)


class PlayerTrajectoryView(APIView):
    """/api/players/{username}/trajectory/ — rating history time-series."""

    def get(self, request, username):
        try:
            profile = get_profile(username)
        except Exception as e:  # noqa: BLE001
            return Response({"detail": f"Lichess lookup failed: {e}"}, status=502)
        return Response(
            {
                "username": profile.lichess_username,
                "rating_history": profile.rating_history,
            }
        )


class PulseLatestView(APIView):
    """/api/pulse/ — latest ChessPulseSnapshot."""

    def get(self, request):
        latest = ChessPulseSnapshot.objects.order_by("-captured_at").first()
        if latest is None:
            return Response({"detail": "No pulse data yet."}, status=404)
        return Response(ChessPulseSnapshotSerializer(latest).data)


class PulseHistoryView(ListAPIView):
    """/api/pulse/history/ — hourly snapshots over the last 24h."""

    serializer_class = ChessPulseSnapshotSerializer
    # Bounded 24-item feed → return a plain array (the frontend expects one),
    # not a paginated envelope.
    pagination_class = None

    def get_queryset(self):
        return ChessPulseSnapshot.objects.order_by("-captured_at")[:24]
