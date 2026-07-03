from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    BlunderHeatmapView,
    OpeningViewSet,
    PlayerProfileView,
    PlayerTrajectoryView,
    PulseHistoryView,
    PulseLatestView,
    RatingMetaView,
    TrendHeatmapView,
)

router = DefaultRouter()
router.register(r"openings", OpeningViewSet, basename="opening")

urlpatterns = [
    path("", include(router.urls)),
    path("trends/heatmap/", TrendHeatmapView.as_view(), name="trend-heatmap"),
    path("meta/", RatingMetaView.as_view(), name="rating-meta"),
    path("blunders/heatmap/", BlunderHeatmapView.as_view(), name="blunder-heatmap"),
    path("players/<str:username>/", PlayerProfileView.as_view(), name="player-profile"),
    path(
        "players/<str:username>/trajectory/",
        PlayerTrajectoryView.as_view(),
        name="player-trajectory",
    ),
    path("pulse/", PulseLatestView.as_view(), name="pulse-latest"),
    path("pulse/history/", PulseHistoryView.as_view(), name="pulse-history"),
]
