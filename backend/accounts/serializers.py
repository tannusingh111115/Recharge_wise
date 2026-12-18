from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from .models import AuditLog, UserPreferences, UserProfile

User = get_user_model()


class UserProfileSerializer(serializers.ModelSerializer):
    telecom_circle_name = serializers.CharField(
        source="telecom_circle.name", read_only=True
    )

    class Meta:
        model = UserProfile
        fields = [
            "display_name",
            "age_group",
            "occupation",
            "city",
            "telecom_circle",
            "telecom_circle_name",
            "theme_preference",
            "consent_location",
            "consent_analytics",
            "consent_notifications",
            "privacy_policy_accepted_at",
        ]


class UserPreferencesSerializer(serializers.ModelSerializer):
    current_operator_name = serializers.CharField(
        source="current_operator.name", read_only=True
    )
    current_operator_slug = serializers.CharField(
        source="current_operator.slug", read_only=True
    )

    class Meta:
        model = UserPreferences
        fields = [
            "current_operator",
            "current_operator_name",
            "current_operator_slug",
            "allow_operator_switch",
            "connection_type",
            "current_recharge_amount",
            "monthly_data_gb",
            "daily_data_gb",
            "data_preference",
            "calling_requirement",
            "sms_requirement",
            "preferred_validity_days",
            "requires_5g",
            "network_preference",
            "preferred_ott_services",
            "preferred_music_services",
            "preferred_ai_services",
            "preferred_design_services",
            "preferred_productivity_services",
            "preferred_cloud_services",
            "monthly_telecom_budget",
            "monthly_subscription_budget",
            "combined_monthly_budget",
            "max_recharge_amount",
            "priority_weights",
            "flexible_constraints",
            "current_recharge_expiry_date",
            "onboarding_completed",
            "updated_at",
        ]
        read_only_fields = ["updated_at"]


class UserSerializer(serializers.ModelSerializer):
    profile = UserProfileSerializer(read_only=True)
    preferences = UserPreferencesSerializer(read_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "role",
            "is_email_verified",
            "is_active",
            "created_at",
            "profile",
            "preferences",
        ]
        read_only_fields = ["id", "role", "is_email_verified", "created_at"]


class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    display_name = serializers.CharField(max_length=120, required=False, allow_blank=True)
    accept_privacy_policy = serializers.BooleanField(default=True)

    def validate_email(self, value):
        email = value.lower().strip()
        if User.objects.filter(email=email).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return email

    def validate_password(self, value):
        validate_password(value)
        return value


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    token = serializers.UUIDField()
    new_password = serializers.CharField(write_only=True, min_length=8)

    def validate_new_password(self, value):
        validate_password(value)
        return value


class AdminUserUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["role", "is_active", "is_email_verified"]


class AuditLogSerializer(serializers.ModelSerializer):
    user_email = serializers.EmailField(source="user.email", read_only=True)

    class Meta:
        model = AuditLog
        fields = [
            "id",
            "user_email",
            "action",
            "target_type",
            "target_id",
            "metadata",
            "created_at",
        ]
