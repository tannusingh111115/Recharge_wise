from django.db.models import Avg, Count
from rest_framework import generics, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAdminRole
from automation.models import PlanHistory
from .filters import TelecomPlanFilter
from .models import (
    NetworkExperienceReport,
    Operator,
    RecentlyViewedPlan,
    SavedPlan,
    TelecomCircle,
    TelecomPlan,
)
from .serializers import (
    NetworkExperienceReportSerializer,
    OperatorSerializer,
    RecentlyViewedPlanSerializer,
    SavedPlanSerializer,
    TelecomCircleSerializer,
    TelecomPlanSerializer,
)


class OperatorViewSet(viewsets.ModelViewSet):
    serializer_class = OperatorSerializer
    queryset = Operator.objects.all()
    pagination_class = None

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [permissions.AllowAny()]
        return [IsAdminRole()]


class TelecomCircleViewSet(viewsets.ModelViewSet):
    serializer_class = TelecomCircleSerializer
    queryset = TelecomCircle.objects.all()
    pagination_class = None

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [permissions.AllowAny()]
        return [IsAdminRole()]


class TelecomPlanViewSet(viewsets.ModelViewSet):
    serializer_class = TelecomPlanSerializer
    filterset_class = TelecomPlanFilter
    search_fields = [
        "name",
        "plan_code",
        "ott_summary",
        "other_benefits_summary",
        "operator__name",
        "operator__short_name",
    ]
    ordering_fields = [
        "price",
        "validity_days",
        "daily_data_gb",
        "total_data_gb",
        "last_verified_at",
    ]

    def get_queryset(self):
        qs = TelecomPlan.objects.select_related("operator", "eligibility").prefetch_related(
            "benefits",
            "circles",
            "bundled_subscriptions__subscription_tier__subscription",
        )
        if not (
            self.request.user.is_authenticated and self.request.user.is_admin_role
        ):
            qs = qs.filter(availability_status=TelecomPlan.AvailabilityStatus.ACTIVE)
        return qs

    def get_permissions(self):
        if self.action in ("list", "retrieve", "compare", "history"):
            return [permissions.AllowAny()]
        return [IsAdminRole()]

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if request.user.is_authenticated:
            RecentlyViewedPlan.objects.update_or_create(
                user=request.user, plan=instance
            )
        serializer = self.get_serializer(instance)
        return Response(serializer.data)

    def perform_update(self, serializer):
        old = self.get_object()
        old_price = old.price
        instance = serializer.save(version=old.version + 1)
        PlanHistory.objects.create(
            plan=instance,
            version=instance.version,
            snapshot={
                "price": str(instance.price),
                "validity_days": instance.validity_days,
                "daily_data_gb": str(instance.daily_data_gb),
                "availability_status": instance.availability_status,
            },
            change_summary=f"Admin updated plan (₹{old_price} -> ₹{instance.price})",
            changed_by=self.request.user.email,
        )

    @action(detail=False, methods=["post"], url_path="compare")
    def compare(self, request):
        plan_ids = request.data.get("plan_ids", [])
        if not isinstance(plan_ids, list) or len(plan_ids) == 0:
            return Response(
                {"detail": "Provide 1 to 4 plan_ids to compare."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        plan_ids = plan_ids[:4]
        plans = list(self.get_queryset().filter(id__in=plan_ids))
        serialized = self.get_serializer(plans, many=True).data

        # Optional personalised scores if authenticated
        if request.user.is_authenticated:
            from recommendations.engine import score_single_plan

            for item, plan_obj in zip(serialized, plans):
                scored = score_single_plan(plan_obj, request.user)
                item["personalised_score"] = scored["score_total"]
                item["usable_benefit_value"] = scored["usable_benefit_value"]

        return Response({"plans": serialized, "count": len(serialized)})

    @action(detail=True, methods=["get"], url_path="history")
    def history(self, request, pk=None):
        plan = self.get_object()
        entries = PlanHistory.objects.filter(plan=plan).values(
            "id", "version", "snapshot", "change_summary", "changed_by", "created_at"
        )
        return Response(list(entries))


class SavedPlanViewSet(viewsets.ModelViewSet):
    serializer_class = SavedPlanSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return SavedPlan.objects.select_related(
            "plan", "plan__operator"
        ).filter(user=self.request.user)

    def create(self, request, *args, **kwargs):
        plan_id = request.data.get("plan")
        notes = request.data.get("notes", "")
        obj, created = SavedPlan.objects.get_or_create(
            user=request.user, plan_id=plan_id, defaults={"notes": notes}
        )
        if not created and notes:
            obj.notes = notes
            obj.save(update_fields=["notes"])
        return Response(
            SavedPlanSerializer(obj).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )

    @action(detail=False, methods=["post"], url_path="toggle")
    def toggle(self, request):
        plan_id = request.data.get("plan")
        existing = SavedPlan.objects.filter(user=request.user, plan_id=plan_id).first()
        if existing:
            existing.delete()
            return Response({"saved": False})
        obj = SavedPlan.objects.create(
            user=request.user, plan_id=plan_id, notes=request.data.get("notes", "")
        )
        return Response({"saved": True, "item": SavedPlanSerializer(obj).data}, status=status.HTTP_201_CREATED)


class RecentlyViewedListView(generics.ListAPIView):
    serializer_class = RecentlyViewedPlanSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return RecentlyViewedPlan.objects.select_related(
            "plan", "plan__operator"
        ).filter(user=self.request.user)[:12]


class NetworkExperienceReportViewSet(viewsets.ModelViewSet):
    serializer_class = NetworkExperienceReportSerializer
    filterset_fields = ["operator__slug", "telecom_circle", "source_type"]

    def get_queryset(self):
        return NetworkExperienceReport.objects.select_related(
            "operator", "telecom_circle"
        ).all()

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [permissions.AllowAny()]
        return [permissions.IsAuthenticated()]

    def perform_create(self, serializer):
        serializer.save(
            user=self.request.user,
            source_type=NetworkExperienceReport.SourceType.USER_REPORTED,
        )


class NetworkSummaryView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        circle_id = request.query_params.get("circle")
        qs = NetworkExperienceReport.objects.all()
        if circle_id:
            qs = qs.filter(telecom_circle_id=circle_id)
        summary = (
            qs.values("operator__id", "operator__name", "operator__slug", "source_type")
            .annotate(
                avg_overall=Avg("rating_overall"),
                avg_5g=Avg("rating_5g"),
                avg_indoor=Avg("rating_indoor"),
                report_count=Count("id"),
            )
            .order_by("operator__name", "source_type")
        )
        return Response(
            {
                "disclaimer": (
                    "Coverage and experience ratings combine official/third-party summaries "
                    "with user-reported experiences and do not guarantee actual indoor speed."
                ),
                "summary": list(summary),
            }
        )
