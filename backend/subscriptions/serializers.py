from rest_framework import serializers
from .models import (
    DigitalSubscription,
    SubscriptionProvider,
    SubscriptionTier,
    UserSubscription,
)


class SubscriptionProviderSerializer(serializers.ModelSerializer):
    class Meta:
        model = SubscriptionProvider
        fields = ["id", "name", "slug", "website_url", "description", "is_active"]


class SubscriptionTierSerializer(serializers.ModelSerializer):
    subscription_name = serializers.CharField(
        source="subscription.name", read_only=True
    )
    subscription_category = serializers.CharField(
        source="subscription.category", read_only=True
    )
    monthly_equivalent_price = serializers.FloatField(read_only=True)

    class Meta:
        model = SubscriptionTier
        fields = [
            "id",
            "subscription",
            "subscription_name",
            "subscription_category",
            "tier_name",
            "tier_rank",
            "price",
            "billing_duration_days",
            "billing_cycle_label",
            "monthly_equivalent_price",
            "features",
            "limitations",
            "device_restrictions",
            "user_restrictions",
            "promotional_offer",
            "renewal_conditions",
            "is_active",
            "last_verified_at",
        ]


class DigitalSubscriptionSerializer(serializers.ModelSerializer):
    provider_name = serializers.CharField(source="provider.name", read_only=True)
    tiers = SubscriptionTierSerializer(many=True, read_only=True)

    class Meta:
        model = DigitalSubscription
        fields = [
            "id",
            "provider",
            "provider_name",
            "name",
            "slug",
            "category",
            "description",
            "country_availability",
            "official_purchase_url",
            "last_verified_at",
            "data_source",
            "is_demonstration_data",
            "is_active",
            "tiers",
        ]


class UserSubscriptionSerializer(serializers.ModelSerializer):
    tier_details = SubscriptionTierSerializer(
        source="subscription_tier", read_only=True
    )

    class Meta:
        model = UserSubscription
        fields = [
            "id",
            "subscription_tier",
            "tier_details",
            "custom_service_name",
            "monthly_cost_override",
            "renewal_date",
            "expiry_date",
            "intent",
            "notes",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]
