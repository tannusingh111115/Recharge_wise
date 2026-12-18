import uuid
from django.conf import settings
from django.db import models


class Notification(models.Model):
    class Type(models.TextChoices):
        PRICE_CHANGED = "price_changed", "Saved Plan Price Changed"
        BENEFITS_CHANGED = "benefits_changed", "Plan Benefits Changed"
        BETTER_PLAN = "better_plan", "Better Matching Plan Discovered"
        RENEWAL_APPROACHING = "renewal_approaching", "Subscription Renewal Approaching"
        EXPIRY_APPROACHING = "expiry_approaching", "Recharge Expiry Approaching"
        PLAN_DISCONTINUED = "plan_discontinued", "Saved Plan Discontinued"
        SOURCE_ISSUE = "source_issue", "Data-Source Verification Issue"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    notification_type = models.CharField(max_length=32, choices=Type.choices)
    title = models.CharField(max_length=180)
    message = models.TextField()
    related_plan = models.ForeignKey(
        "telecom.TelecomPlan",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    is_read = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]


class NotificationPreference(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notification_preferences",
    )
    in_app_enabled = models.BooleanField(default=True)
    email_enabled = models.BooleanField(default=False)
    push_enabled = models.BooleanField(default=False)
    price_change_alerts = models.BooleanField(default=True)
    benefit_change_alerts = models.BooleanField(default=True)
    better_plan_alerts = models.BooleanField(default=True)
    renewal_alerts = models.BooleanField(default=True)
    expiry_alerts = models.BooleanField(default=True)
    source_issue_alerts = models.BooleanField(default=True)


class UserFeedback(models.Model):
    class FeedbackType(models.TextChoices):
        INCORRECT_PLAN = "incorrect_plan", "Incorrect Plan Details"
        DISCONTINUED_PLAN = "discontinued_plan", "Discontinued Plan"
        BROKEN_LINK = "broken_link", "Broken Purchase Link"
        INACCURATE_SUBSCRIPTION = "inaccurate_subscription", "Inaccurate Subscription Info"
        NETWORK_FEEDBACK = "network_feedback", "Operator / Network Feedback"
        MISSING_PLAN = "missing_plan", "Suggest Missing Plan or Service"

    class Status(models.TextChoices):
        OPEN = "open", "Open"
        IN_REVIEW = "in_review", "In Review"
        RESOLVED = "resolved", "Resolved"
        DISMISSED = "dismissed", "Dismissed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="feedback_reports",
    )
    feedback_type = models.CharField(max_length=32, choices=FeedbackType.choices)
    plan = models.ForeignKey(
        "telecom.TelecomPlan", on_delete=models.SET_NULL, null=True, blank=True
    )
    subscription = models.ForeignKey(
        "subscriptions.DigitalSubscription",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    operator = models.ForeignKey(
        "telecom.Operator", on_delete=models.SET_NULL, null=True, blank=True
    )
    subject = models.CharField(max_length=180)
    description = models.TextField()
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.OPEN
    )
    admin_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
