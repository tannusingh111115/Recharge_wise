from django.utils import timezone
from rest_framework import generics, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAdminRole
from telecom.models import TelecomPlan
from .models import DataCollectionRun, DataSource, PlanHistory, VerificationLog
from .pipeline import run_source_pipeline
from .serializers import (
    DataCollectionRunSerializer,
    DataSourceSerializer,
    PlanHistorySerializer,
    VerificationLogSerializer,
)


class DataSourceViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdminRole]
    serializer_class = DataSourceSerializer
    queryset = DataSource.objects.all()
    pagination_class = None

    @action(detail=True, methods=["post"], url_path="run")
    def trigger_run(self, request, pk=None):
        source = self.get_object()
        payload = request.data.get("payload")
        run = run_source_pipeline(
            source, triggered_by=f"admin:{request.user.email}", payload=payload
        )
        return Response(DataCollectionRunSerializer(run).data)


class DataCollectionRunListView(generics.ListAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = DataCollectionRunSerializer
    queryset = DataCollectionRun.objects.select_related("source").all()


class VerificationLogViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAdminRole]
    serializer_class = VerificationLogSerializer
    queryset = VerificationLog.objects.select_related("reviewer").all()
    filterset_fields = ["status", "target_type"]

    @action(detail=True, methods=["post"], url_path="approve")
    def approve(self, request, pk=None):
        log = self.get_object()
        if log.target_type == "TelecomPlan" and "new_price" in log.diff_payload:
            plan = TelecomPlan.objects.filter(id=log.target_id).first()
            if plan:
                plan.price = log.diff_payload["new_price"]
                if "new_validity" in log.diff_payload:
                    plan.validity_days = int(log.diff_payload["new_validity"])
                plan.version += 1
                plan.last_verified_at = timezone.now()
                plan.save()
        log.status = VerificationLog.ReviewStatus.APPROVED
        log.reviewer = request.user
        log.reviewed_at = timezone.now()
        log.notes = request.data.get("notes", "")
        log.save()
        return Response(VerificationLogSerializer(log).data)

    @action(detail=True, methods=["post"], url_path="reject")
    def reject(self, request, pk=None):
        log = self.get_object()
        log.status = VerificationLog.ReviewStatus.REJECTED
        log.reviewer = request.user
        log.reviewed_at = timezone.now()
        log.notes = request.data.get("notes", "")
        log.save()
        return Response(VerificationLogSerializer(log).data)


class AdminCSVImportView(APIView):
    permission_classes = [IsAdminRole]

    def post(self, request):
        csv_text = request.data.get("csv_text")
        records = request.data.get("records")
        payload = csv_text if csv_text else records
        if not payload:
            return Response(
                {"detail": "Provide 'csv_text' or 'records' list."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        source, _ = DataSource.objects.get_or_create(
            slug="admin-csv-import",
            defaults={
                "name": "Admin CSV / Structured Import",
                "adapter_key": "csv_import",
                "source_type": "admin_manual",
            },
        )
        run = run_source_pipeline(
            source, triggered_by=f"admin_import:{request.user.email}", payload=payload
        )
        return Response(DataCollectionRunSerializer(run).data)


class SystemMonitoringView(APIView):
    permission_classes = [IsAdminRole]

    def get(self, request):
        stale_cutoff = timezone.now() - timezone.timedelta(days=7)
        stale_plans_count = TelecomPlan.objects.filter(
            last_verified_at__lt=stale_cutoff,
            availability_status=TelecomPlan.AvailabilityStatus.ACTIVE,
        ).count()
        pending_reviews = VerificationLog.objects.filter(
            status=VerificationLog.ReviewStatus.PENDING_REVIEW
        ).count()
        failed_runs = DataCollectionRun.objects.filter(
            status=DataCollectionRun.RunStatus.FAILED
        ).count()
        sources_summary = list(
            DataSource.objects.values("id", "name", "slug", "status", "is_enabled", "last_run_at")
        )
        return Response(
            {
                "database_healthy": True,
                "active_plans_count": TelecomPlan.objects.filter(
                    availability_status=TelecomPlan.AvailabilityStatus.ACTIVE
                ).count(),
                "stale_plans_count": stale_plans_count,
                "pending_reviews_count": pending_reviews,
                "failed_runs_count": failed_runs,
                "sources": sources_summary,
            }
        )


class PublicFreshnessView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        latest_plan = TelecomPlan.objects.order_by("-last_verified_at").first()
        return Response(
            {
                "last_verified_at": latest_plan.last_verified_at if latest_plan else None,
                "active_plans_count": TelecomPlan.objects.filter(
                    availability_status=TelecomPlan.AvailabilityStatus.ACTIVE
                ).count(),
                "demonstration_data_notice": (
                    "Plans marked 'Demonstration Data' are representative examples for testing. "
                    "Always verify final pricing on the official operator website before recharging."
                ),
            }
        )


class PlanHistoryListView(generics.ListAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = PlanHistorySerializer
    queryset = PlanHistory.objects.select_related("plan").all()
