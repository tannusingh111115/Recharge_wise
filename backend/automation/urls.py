from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import (
    AdminCSVImportView,
    DataCollectionRunListView,
    DataSourceViewSet,
    PlanHistoryListView,
    PublicFreshnessView,
    SystemMonitoringView,
    VerificationLogViewSet,
)

router = DefaultRouter()
router.register("sources", DataSourceViewSet, basename="data-sources")
router.register("verifications", VerificationLogViewSet, basename="verification-logs")

urlpatterns = [
    path("freshness/", PublicFreshnessView.as_view(), name="public-freshness"),
    path("runs/", DataCollectionRunListView.as_view(), name="automation-runs"),
    path("import/", AdminCSVImportView.as_view(), name="admin-csv-import"),
    path("monitoring/", SystemMonitoringView.as_view(), name="system-monitoring"),
    path("plan-history/", PlanHistoryListView.as_view(), name="admin-plan-history"),
    path("", include(router.urls)),
]
