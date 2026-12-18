import uuid
from django.conf import settings
from django.db import models


class SubscriptionProvider(models.Model):
    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=64, unique=True)
    website_url = models.URLField(blank=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class DigitalSubscription(models.Model):
    class Category(models.TextChoices):
        ENTERTAINMENT = "entertainment", "Entertainment & OTT"
        MUSIC = "music", "Music & Audio"
        AI = "ai", "AI Tools"
        DESIGN = "design", "Design & Creativity"
        PRODUCTIVITY = "productivity", "Productivity Software"
        CLOUD = "cloud", "Cloud Storage"
        OTHER = "other", "Other Digital Services"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    provider = models.ForeignKey(
        SubscriptionProvider, on_delete=models.CASCADE, related_name="services"
    )
    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=80, unique=True)
    category = models.CharField(
        max_length=32, choices=Category.choices, db_index=True
    )
    description = models.TextField(blank=True)
    country_availability = models.CharField(max_length=80, default="India")
    official_purchase_url = models.URLField(blank=True)
    last_verified_at = models.DateTimeField(null=True, blank=True)
    data_source = models.CharField(
        max_length=120, default="Clearly Labelled Demonstration Data"
    )
    is_demonstration_data = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["category", "name"]

    def __str__(self):
        return f"{self.name} ({self.get_category_display()})"


class SubscriptionTier(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    subscription = models.ForeignKey(
        DigitalSubscription, on_delete=models.CASCADE, related_name="tiers"
    )
    tier_name = models.CharField(max_length=120)
    tier_rank = models.PositiveSmallIntegerField(
        default=1,
        help_text="Relative tier rank within this service (1=Basic/Mobile, 2=Standard, 3=Premium/Pro).",
    )
    price = models.DecimalField(max_digits=10, decimal_places=2)
    billing_duration_days = models.PositiveIntegerField(default=30)
    billing_cycle_label = models.CharField(max_length=40, default="Monthly")
    features = models.JSONField(default=list, blank=True)
    limitations = models.TextField(blank=True)
    device_restrictions = models.CharField(max_length=200, blank=True)
    user_restrictions = models.CharField(max_length=200, blank=True)
    promotional_offer = models.CharField(max_length=200, blank=True)
    renewal_conditions = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    last_verified_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["subscription__name", "tier_rank", "price"]
        unique_together = [("subscription", "tier_name")]

    def __str__(self):
        return f"{self.subscription.name} - {self.tier_name} (₹{self.price}/{self.billing_cycle_label})"

    @property
    def monthly_equivalent_price(self) -> float:
        if self.billing_duration_days <= 0:
            return float(self.price)
        return round(float(self.price) * (30.0 / self.billing_duration_days), 2)


class UserSubscription(models.Model):
    class Intent(models.TextChoices):
        CONTINUE = "continue", "Continue keeping it"
        REPLACE = "replace", "Replace via telecom bundle if cheaper"
        CANCEL = "cancel", "Planning to cancel"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="subscription_inventory",
    )
    subscription_tier = models.ForeignKey(
        SubscriptionTier,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="user_holdings",
    )
    custom_service_name = models.CharField(max_length=120, blank=True)
    monthly_cost_override = models.DecimalField(
        max_digits=8, decimal_places=2, null=True, blank=True
    )
    renewal_date = models.DateField(null=True, blank=True)
    expiry_date = models.DateField(null=True, blank=True)
    intent = models.CharField(
        max_length=16, choices=Intent.choices, default=Intent.CONTINUE
    )
    notes = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        name = (
            str(self.subscription_tier)
            if self.subscription_tier
            else self.custom_service_name
        )
        return f"{self.user.email}: {name}"
