import uuid
from django.conf import settings
from django.db import models


class DataSource(models.Model):
    class Status(models.TextChoices):
        HEALTHY = "healthy", "Healthy"
        DEGRADED = "degraded", "Degraded / Retrying"
        FAILED = "failed", "Failed"
        DISABLED = "disabled", "Disabled"
        REQUIRES_CONFIG = "requires_config", "Awaiting External Config"

    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=64, unique=True)
    adapter_key = models.CharField(max_length=64)
    source_type = models.CharField(max_length=64, default="official_website")
    base_url = models.URLField(blank=True)
    is_enabled = models.BooleanField(default=True)
    update_frequency_hours = models.PositiveIntegerField(default=24)
    last_run_at = models.DateTimeField(null=True, blank=True)
    last_success_at = models.DateTimeField(null=True, blank=True)
    next_run_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(
        max_length=24, choices=Status.choices, default=Status.HEALTHY
    )
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.status})"


class DataCollectionRun(models.Model):
    class RunStatus(models.TextChoices):
        RUNNING = "running", "Running"
        SUCCESS = "success", "Success"
        PARTIAL = "partial", "Partial / Flagged"
        FAILED = "failed", "Failed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    source = models.ForeignKey(
        DataSource, on_delete=models.CASCADE, related_name="runs"
    )
    triggered_by = models.CharField(max_length=64, default="scheduler")
    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(
        max_length=20, choices=RunStatus.choices, default=RunStatus.RUNNING
    )
    records_fetched = models.PositiveIntegerField(default=0)
    records_added = models.PositiveIntegerField(default=0)
    records_updated = models.PositiveIntegerField(default=0)
    records_flagged = models.PositiveIntegerField(default=0)
    error_message = models.TextField(blank=True)
    report = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-started_at"]


class PlanHistory(models.Model):
    plan = models.ForeignKey(
        "telecom.TelecomPlan", on_delete=models.CASCADE, related_name="history"
    )
    version = models.PositiveIntegerField()
    snapshot = models.JSONField(default=dict)
    change_summary = models.CharField(max_length=255)
    changed_by = models.CharField(max_length=120, default="system")
    source_run = models.ForeignKey(
        DataCollectionRun, on_delete=models.SET_NULL, null=True, blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class SubscriptionHistory(models.Model):
    subscription_tier = models.ForeignKey(
        "subscriptions.SubscriptionTier",
        on_delete=models.CASCADE,
        related_name="history",
    )
    snapshot = models.JSONField(default=dict)
    change_summary = models.CharField(max_length=255)
    source_run = models.ForeignKey(
        DataCollectionRun, on_delete=models.SET_NULL, null=True, blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class VerificationLog(models.Model):
    class ReviewStatus(models.TextChoices):
        AUTO_APPROVED = "auto_approved", "Auto-Approved"
        PENDING_REVIEW = "pending_review", "Pending Admin Review"
        APPROVED = "approved", "Admin Approved"
        REJECTED = "rejected", "Rejected"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    target_type = models.CharField(max_length=64)
    target_id = models.CharField(max_length=120)
    target_label = models.CharField(max_length=200, blank=True)
    status = models.CharField(
        max_length=24, choices=ReviewStatus.choices, default=ReviewStatus.PENDING_REVIEW
    )
    diff_payload = models.JSONField(default=dict, blank=True)
    source_run = models.ForeignKey(
        DataCollectionRun, on_delete=models.SET_NULL, null=True, blank=True
    )
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_verifications",
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
