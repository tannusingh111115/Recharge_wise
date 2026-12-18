from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import (
    NetworkExperienceReportViewSet,
    NetworkSummaryView,
    OperatorViewSet,
    RecentlyViewedListView,
    SavedPlanViewSet,
    TelecomCircleViewSet,
    TelecomPlanViewSet,
)

router = DefaultRouter()
router.register("operators", OperatorViewSet, basename="operators")
router.register("circles", TelecomCircleViewSet, basename="circles")
router.register("plans", TelecomPlanViewSet, basename="plans")
router.register("saved-plans", SavedPlanViewSet, basename="saved-plans")
router.register("network-reports", NetworkExperienceReportViewSet, basename="network-reports")

urlpatterns = [
    path("recently-viewed/", RecentlyViewedListView.as_view(), name="recently-viewed"),
    path("network-summary/", NetworkSummaryView.as_view(), name="network-summary"),
    path("", include(router.urls)),
]
