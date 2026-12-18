from rest_framework import serializers
from subscriptions.serializers import SubscriptionTierSerializer
from .models import (
    NetworkExperienceReport,
    Operator,
    PlanBenefit,
    PlanEligibility,
    PlanSubscription,
    RecentlyViewedPlan,
    SavedPlan,
    TelecomCircle,
    TelecomPlan,
)


class OperatorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Operator
        fields = [
            "id",
            "name",
            "slug",
            "short_name",
            "website_url",
            "recharge_url",
            "supports_prepaid",
            "supports_postpaid",
            "supports_5g",
            "brand_color",
            "description",
            "is_active",
        ]


class TelecomCircleSerializer(serializers.ModelSerializer):
    class Meta:
        model = TelecomCircle
        fields = ["id", "name", "code", "region", "major_cities", "is_active"]


class PlanBenefitSerializer(serializers.ModelSerializer):
    class Meta:
        model = PlanBenefit
        fields = ["id", "category", "title", "description", "estimated_monthly_value"]


class PlanEligibilitySerializer(serializers.ModelSerializer):
    class Meta:
        model = PlanEligibility
        fields = [
            "requires_5g_handset",
            "new_users_only",
            "student_only",
            "postpaid_family_required",
            "min_existing_plan_price",
            "notes",
        ]


class PlanSubscriptionSerializer(serializers.ModelSerializer):
    tier = SubscriptionTierSerializer(source="subscription_tier", read_only=True)

    class Meta:
        model = PlanSubscription
        fields = [
            "id",
            "subscription_tier",
            "tier",
            "duration_days",
            "redemption_required",
            "redemption_instructions",
            "replaces_existing",
            "extends_existing",
            "is_usable_certain",
            "notes",
        ]


class TelecomPlanSerializer(serializers.ModelSerializer):
    operator_detail = OperatorSerializer(source="operator", read_only=True)
    benefits = PlanBenefitSerializer(many=True, read_only=True)
    eligibility = PlanEligibilitySerializer(read_only=True)
    bundled_subscriptions = PlanSubscriptionSerializer(many=True, read_only=True)
    circles_detail = TelecomCircleSerializer(source="circles", many=True, read_only=True)
    effective_total_data_gb = serializers.FloatField(read_only=True)
    monthly_equivalent_price = serializers.FloatField(read_only=True)

    class Meta:
        model = TelecomPlan
        fields = [
            "id",
            "operator",
            "operator_detail",
            "plan_code",
            "name",
            "connection_type",
            "price",
            "validity_days",
            "daily_data_gb",
            "total_data_gb",
            "effective_total_data_gb",
            "monthly_equivalent_price",
            "is_unlimited_data",
            "post_quota_speed",
            "calling_type",
            "calling_details",
            "sms_per_day",
            "sms_total",
            "sms_details",
            "supports_4g",
            "supports_5g",
            "five_g_notes",
            "is_pan_india",
            "circles",
            "circles_detail",
            "eligibility_conditions",
            "ott_summary",
            "other_benefits_summary",
            "effective_date",
            "last_checked_at",
            "last_verified_at",
            "source_url",
            "source_type",
            "availability_status",
            "is_demonstration_data",
            "purchase_url",
            "version",
            "benefits",
            "eligibility",
            "bundled_subscriptions",
            "updated_at",
        ]


class SavedPlanSerializer(serializers.ModelSerializer):
    plan_detail = TelecomPlanSerializer(source="plan", read_only=True)

    class Meta:
        model = SavedPlan
        fields = ["id", "plan", "plan_detail", "notes", "created_at"]
        read_only_fields = ["id", "created_at"]


class RecentlyViewedPlanSerializer(serializers.ModelSerializer):
    plan_detail = TelecomPlanSerializer(source="plan", read_only=True)

    class Meta:
        model = RecentlyViewedPlan
        fields = ["id", "plan", "plan_detail", "viewed_at"]


class NetworkExperienceReportSerializer(serializers.ModelSerializer):
    operator_name = serializers.CharField(source="operator.name", read_only=True)
    circle_name = serializers.CharField(source="telecom_circle.name", read_only=True)

    class Meta:
        model = NetworkExperienceReport
        fields = [
            "id",
            "operator",
            "operator_name",
            "telecom_circle",
            "circle_name",
            "city",
            "rating_overall",
            "rating_5g",
            "rating_indoor",
            "source_type",
            "comment",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]
