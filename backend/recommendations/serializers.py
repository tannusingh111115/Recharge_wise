from rest_framework import serializers
from telecom.serializers import TelecomPlanSerializer
from .models import Recommendation, RecommendationBreakdown


class RecommendationBreakdownSerializer(serializers.ModelSerializer):
    class Meta:
        model = RecommendationBreakdown
        fields = ["criterion", "weight", "raw_score", "weighted_score", "notes"]


class RecommendationSerializer(serializers.ModelSerializer):
    plan_detail = TelecomPlanSerializer(source="plan", read_only=True)
    breakdowns = RecommendationBreakdownSerializer(many=True, read_only=True)

    class Meta:
        model = Recommendation
        fields = [
            "id",
            "category",
            "plan",
            "plan_detail",
            "score_total",
            "monthly_equivalent_cost",
            "advertised_bundle_value",
            "usable_benefit_value",
            "incremental_value",
            "explanation_summary",
            "met_requirements",
            "unmet_requirements",
            "relevant_benefits",
            "unused_or_overlapping_benefits",
            "disadvantages",
            "runner_up_comparison",
            "assumptions",
            "is_stale",
            "breakdowns",
            "created_at",
        ]
