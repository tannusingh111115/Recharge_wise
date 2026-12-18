from rest_framework import serializers
from .models import Notification, NotificationPreference, UserFeedback


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = [
            "id",
            "notification_type",
            "title",
            "message",
            "related_plan",
            "is_read",
            "created_at",
        ]


class NotificationPreferenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = NotificationPreference
        fields = [
            "in_app_enabled",
            "email_enabled",
            "push_enabled",
            "price_change_alerts",
            "benefit_change_alerts",
            "better_plan_alerts",
            "renewal_alerts",
            "expiry_alerts",
            "source_issue_alerts",
        ]


class UserFeedbackSerializer(serializers.ModelSerializer):
    user_email = serializers.EmailField(source="user.email", read_only=True)

    class Meta:
        model = UserFeedback
        fields = [
            "id",
            "user_email",
            "feedback_type",
            "plan",
            "subscription",
            "operator",
            "subject",
            "description",
            "status",
            "admin_notes",
            "created_at",
            "resolved_at",
        ]
        read_only_fields = ["id", "user_email", "status", "admin_notes", "created_at", "resolved_at"]
