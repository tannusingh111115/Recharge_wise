from django.urls import path
from .views import (
    BundleOptimiserView,
    GenerateRecommendationsView,
    RecommendationHistoryView,
)

urlpatterns = [
    path("generate/", GenerateRecommendationsView.as_view(), name="recommendations-generate"),
    path("history/", RecommendationHistoryView.as_view(), name="recommendations-history"),
    path("optimise/", BundleOptimiserView.as_view(), name="bundle-optimiser"),
]
