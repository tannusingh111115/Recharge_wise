import uuid
from django.conf import settings
from django.db import models


class Operator(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=64, unique=True)
    short_name = models.CharField(max_length=32)
    website_url = models.URLField(blank=True)
    recharge_url = models.URLField(blank=True)
    supports_prepaid = models.BooleanField(default=True)
    supports_postpaid = models.BooleanField(default=True)
    supports_5g = models.BooleanField(default=True)
    brand_color = models.CharField(max_length=16, default="#2563EB")
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class TelecomCircle(models.Model):
    name = models.CharField(max_length=120, unique=True)
    code = models.CharField(max_length=16, unique=True)
    region = models.CharField(max_length=80, blank=True)
    major_cities = models.JSONField(default=list, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.code})"


class TelecomPlan(models.Model):
    class ConnectionType(models.TextChoices):
        PREPAID = "prepaid", "Prepaid"
        POSTPAID = "postpaid", "Postpaid"

    class CallingType(models.TextChoices):
        UNLIMITED = "unlimited", "Unlimited"
        LIMITED = "limited", "Limited Minutes"
        NONE = "none", "No Calling / Data Only"

    class AvailabilityStatus(models.TextChoices):
        ACTIVE = "active", "Active"
        DISCONTINUED = "discontinued", "Discontinued"
        PENDING_REVIEW = "pending_review", "Pending Admin Review"
        STALE = "stale", "Stale / Unverified"

    class SourceType(models.TextChoices):
        OFFICIAL_WEBSITE = "official_website", "Official Operator Website"
        TRAI = "trai", "TRAI Tariff Filing"
        PARTNER_API = "partner_api", "Authorised Partner API"
        ADMIN_MANUAL = "admin_manual", "Admin Verified Entry"
        DEMONSTRATION = "demonstration", "Clearly Labelled Demonstration Data"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    operator = models.ForeignKey(
        Operator, on_delete=models.CASCADE, related_name="plans"
    )
    plan_code = models.CharField(max_length=80, db_index=True)
    name = models.CharField(max_length=180)
    connection_type = models.CharField(
        max_length=16, choices=ConnectionType.choices, default=ConnectionType.PREPAID
    )
    price = models.DecimalField(max_digits=10, decimal_places=2, db_index=True)
    validity_days = models.PositiveIntegerField(db_index=True)

    # Data
    daily_data_gb = models.DecimalField(
        max_digits=6, decimal_places=2, null=True, blank=True
    )
    total_data_gb = models.DecimalField(
        max_digits=8, decimal_places=2, null=True, blank=True
    )
    is_unlimited_data = models.BooleanField(default=False)
    post_quota_speed = models.CharField(max_length=64, blank=True, default="64 Kbps")

    # Calling & SMS
    calling_type = models.CharField(
        max_length=16, choices=CallingType.choices, default=CallingType.UNLIMITED
    )
    calling_details = models.CharField(
        max_length=200, default="Unlimited Local, STD & Roaming"
    )
    sms_per_day = models.PositiveIntegerField(null=True, blank=True)
    sms_total = models.PositiveIntegerField(null=True, blank=True)
    sms_details = models.CharField(max_length=160, default="100 SMS/day")

    # 4G/5G & Network
    supports_4g = models.BooleanField(default=True)
    supports_5g = models.BooleanField(default=False)
    five_g_notes = models.CharField(max_length=200, blank=True)

    # Circle availability
    is_pan_india = models.BooleanField(default=True)
    circles = models.ManyToManyField(
        TelecomCircle, blank=True, related_name="plans"
    )

    # Eligibility & notes
    eligibility_conditions = models.TextField(blank=True)
    ott_summary = models.CharField(max_length=255, blank=True)
    other_benefits_summary = models.CharField(max_length=255, blank=True)

    # Provenance & Freshness
    effective_date = models.DateField(null=True, blank=True)
    last_checked_at = models.DateTimeField(null=True, blank=True)
    last_verified_at = models.DateTimeField(null=True, blank=True)
    source_url = models.URLField(blank=True)
    source_type = models.CharField(
        max_length=32,
        choices=SourceType.choices,
        default=SourceType.DEMONSTRATION,
    )
    availability_status = models.CharField(
        max_length=24,
        choices=AvailabilityStatus.choices,
        default=AvailabilityStatus.ACTIVE,
        db_index=True,
    )
    is_demonstration_data = models.BooleanField(default=True)
    purchase_url = models.URLField(blank=True)
    version = models.PositiveIntegerField(default=1)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["price", "validity_days"]
        unique_together = [("operator", "plan_code")]
        indexes = [
            models.Index(fields=["operator", "availability_status", "price"]),
            models.Index(fields=["connection_type", "validity_days"]),
        ]

    def __str__(self):
        return f"{self.operator.short_name} ₹{self.price} ({self.validity_days}d)"

    @property
    def effective_total_data_gb(self) -> float:
        if self.total_data_gb is not None:
            return float(self.total_data_gb)
        if self.daily_data_gb is not None:
            return round(float(self.daily_data_gb) * self.validity_days, 2)
        return 0.0

    @property
    def monthly_equivalent_price(self) -> float:
        if self.validity_days <= 0:
            return float(self.price)
        return round(float(self.price) * (30.0 / self.validity_days), 2)


class PlanBenefit(models.Model):
    plan = models.ForeignKey(
        TelecomPlan, on_delete=models.CASCADE, related_name="benefits"
    )
    category = models.CharField(max_length=64)
    title = models.CharField(max_length=160)
    description = models.TextField(blank=True)
    estimated_monthly_value = models.DecimalField(
        max_digits=8, decimal_places=2, default=0
    )

    def __str__(self):
        return f"{self.plan} - {self.title}"


class PlanEligibility(models.Model):
    plan = models.OneToOneField(
        TelecomPlan, on_delete=models.CASCADE, related_name="eligibility"
    )
    requires_5g_handset = models.BooleanField(default=False)
    new_users_only = models.BooleanField(default=False)
    student_only = models.BooleanField(default=False)
    postpaid_family_required = models.BooleanField(default=False)
    min_existing_plan_price = models.DecimalField(
        max_digits=8, decimal_places=2, null=True, blank=True
    )
    notes = models.TextField(blank=True)

    def __str__(self):
        return f"Eligibility({self.plan})"


class PlanSubscription(models.Model):
    """Links a TelecomPlan to an exact SubscriptionTier offered in the bundle."""

    plan = models.ForeignKey(
        TelecomPlan, on_delete=models.CASCADE, related_name="bundled_subscriptions"
    )
    subscription_tier = models.ForeignKey(
        "subscriptions.SubscriptionTier",
        on_delete=models.CASCADE,
        related_name="bundled_in_plans",
    )
    duration_days = models.PositiveIntegerField(
        help_text="How long the bundled subscription lasts (may differ from plan validity)."
    )
    redemption_required = models.BooleanField(default=True)
    redemption_instructions = models.CharField(max_length=255, blank=True)
    replaces_existing = models.BooleanField(default=False)
    extends_existing = models.BooleanField(default=False)
    is_usable_certain = models.BooleanField(default=True)
    notes = models.TextField(blank=True)

    class Meta:
        unique_together = [("plan", "subscription_tier")]

    def __str__(self):
        return f"{self.plan} -> {self.subscription_tier}"


class SavedPlan(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="saved_plans"
    )
    plan = models.ForeignKey(
        TelecomPlan, on_delete=models.CASCADE, related_name="saved_by"
    )
    notes = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("user", "plan")]
        ordering = ["-created_at"]


class RecentlyViewedPlan(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="recently_viewed_plans",
    )
    plan = models.ForeignKey(
        TelecomPlan, on_delete=models.CASCADE, related_name="recent_views"
    )
    viewed_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = [("user", "plan")]
        ordering = ["-viewed_at"]


class NetworkExperienceReport(models.Model):
    class SourceType(models.TextChoices):
        OFFICIAL_COVERAGE = "official_coverage", "Official Coverage Info"
        THIRD_PARTY = "third_party_measurement", "Third-Party Measurement"
        USER_REPORTED = "user_reported", "User-Reported Experience"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="network_reports",
    )
    operator = models.ForeignKey(
        Operator, on_delete=models.CASCADE, related_name="network_reports"
    )
    telecom_circle = models.ForeignKey(
        TelecomCircle, on_delete=models.CASCADE, related_name="network_reports"
    )
    city = models.CharField(max_length=100, blank=True)
    rating_overall = models.PositiveSmallIntegerField(default=4)
    rating_5g = models.PositiveSmallIntegerField(null=True, blank=True)
    rating_indoor = models.PositiveSmallIntegerField(null=True, blank=True)
    source_type = models.CharField(
        max_length=32, choices=SourceType.choices, default=SourceType.USER_REPORTED
    )
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
