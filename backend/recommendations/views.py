from django.db import transaction
from rest_framework import generics, permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from telecom.serializers import TelecomPlanSerializer
from .engine import generate_recommendations_for_user, optimize_bundle_vs_separate
from .models import Recommendation, RecommendationBreakdown
from .serializers import RecommendationSerializer


def _serialize_engine_result(item: dict) -> dict:
    return {
        "category": item["category"],
        "plan": str(item["plan"].id),
        "plan_detail": TelecomPlanSerializer(item["plan"]).data,
        "score_total": item["score_total"],
        "monthly_equivalent_cost": item["monthly_equivalent_cost"],
        "advertised_bundle_value": item["advertised_bundle_value"],
        "usable_benefit_value": item["usable_benefit_value"],
        "incremental_value": item["incremental_value"],
        "explanation_summary": item["explanation_summary"],
        "met_requirements": item["met_requirements"],
        "unmet_requirements": item["unmet_requirements"],
        "relevant_benefits": item["relevant_benefits"],
        "unused_or_overlapping_benefits": item["unused_or_overlapping_benefits"],
        "disadvantages": item["disadvantages"],
        "runner_up_comparison": item["runner_up_comparison"],
        "assumptions": item["assumptions"],
        "breakdowns": item["breakdowns"],
    }


class GenerateRecommendationsView(APIView):
    """Generates live personalised recommendations (supports both authenticated users and guest previews)."""

    permission_classes = [permissions.AllowAny]

    @transaction.atomic
    def post(self, request):
        prefs_override = request.data.get("preferences")
        persist = bool(request.user.is_authenticated and request.data.get("save", True))

        raw_results = generate_recommendations_for_user(
            user=request.user if request.user.is_authenticated and not prefs_override else None,
            prefs_override=prefs_override,
        )

        if persist and raw_results:
            Recommendation.objects.filter(user=request.user, is_stale=False).update(
                is_stale=True
            )
            for item in raw_results:
                rec = Recommendation.objects.create(
                    user=request.user,
                    category=item["category"],
                    plan=item["plan"],
                    score_total=item["score_total"],
                    monthly_equivalent_cost=item["monthly_equivalent_cost"],
                    advertised_bundle_value=item["advertised_bundle_value"],
                    usable_benefit_value=item["usable_benefit_value"],
                    incremental_value=item["incremental_value"],
                    explanation_summary=item["explanation_summary"],
                    met_requirements=item["met_requirements"],
                    unmet_requirements=item["unmet_requirements"],
                    relevant_benefits=item["relevant_benefits"],
                    unused_or_overlapping_benefits=item["unused_or_overlapping_benefits"],
                    disadvantages=item["disadvantages"],
                    runner_up_comparison=item["runner_up_comparison"],
                    assumptions=item["assumptions"],
                )
                RecommendationBreakdown.objects.bulk_create(
                    [
                        RecommendationBreakdown(recommendation=rec, **b)
                        for b in item["breakdowns"]
                    ]
                )

        return Response(
            {
                "count": len(raw_results),
                "recommendations": [_serialize_engine_result(r) for r in raw_results],
            }
        )

    def get(self, request):
        return self.post(request)


class RecommendationHistoryView(generics.ListAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = RecommendationSerializer

    def get_queryset(self):
        return (
            Recommendation.objects.select_related("plan", "plan__operator")
            .prefetch_related("breakdowns")
            .filter(user=self.request.user)[:30]
        )


class BundleOptimiserView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        period_days = int(request.data.get("period_days", 30))
        period_days = max(28, min(365, period_days))
        prefs_override = request.data.get("preferences")
        result = optimize_bundle_vs_separate(
            user=request.user if request.user.is_authenticated and not prefs_override else None,
            period_days=period_days,
            prefs_override=prefs_override,
        )
        return Response(result)

    def get(self, request):
        return self.post(request)
