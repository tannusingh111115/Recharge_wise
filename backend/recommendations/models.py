import uuid
from django.conf import settings
from django.db import models


class Recommendation(models.Model):
    class Category(models.TextChoices):
        BEST_OVERALL = "best_overall", "Best Overall Match"
        CHEAPEST_SUITABLE = "cheapest_suitable", "Cheapest Suitable"
        BEST_BUNDLE = "best_bundle", "Best Relevant Bundle"
        LONG_VALIDITY = "long_validity", "Best Long-Validity"
        DATA_FOCUSED = "data_focused", "Best Data-Focused"
        ENTERTAINMENT = "entertainment", "Best Entertainment"
        PRODUCTIVITY_AI = "productivity_ai", "Best Productivity & AI"
        BEST_VALUE = "best_value", "Best Overall Value"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="recommendations",
    )
    category = models.CharField(max_length=32, choices=Category.choices)
    plan = models.ForeignKey(
        "telecom.TelecomPlan",
        on_delete=models.CASCADE,
        related_name="recommendations",
    )
    score_total = models.DecimalField(max_digits=5, decimal_places=2)
    monthly_equivalent_cost = models.DecimalField(max_digits=10, decimal_places=2)
    advertised_bundle_value = models.DecimalField(
        max_digits=10, decimal_places=2, default=0
    )
    usable_benefit_value = models.DecimalField(
        max_digits=10, decimal_places=2, default=0
    )
    incremental_value = models.DecimalField(
        max_digits=10, decimal_places=2, default=0
    )
    explanation_summary = models.TextField()
    met_requirements = models.JSONField(default=list, blank=True)
    unmet_requirements = models.JSONField(default=list, blank=True)
    relevant_benefits = models.JSONField(default=list, blank=True)
    unused_or_overlapping_benefits = models.JSONField(default=list, blank=True)
    disadvantages = models.JSONField(default=list, blank=True)
    runner_up_comparison = models.JSONField(default=dict, blank=True)
    assumptions = models.JSONField(default=list, blank=True)
    is_stale = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at", "-score_total"]

    def __str__(self):
        return f"{self.user.email} - {self.category}: {self.plan} ({self.score_total})"


class RecommendationBreakdown(models.Model):
    recommendation = models.ForeignKey(
        Recommendation, on_delete=models.CASCADE, related_name="breakdowns"
    )
    criterion = models.CharField(max_length=64)
    weight = models.DecimalField(max_digits=6, decimal_places=2)
    raw_score = models.DecimalField(max_digits=6, decimal_places=2)
    weighted_score = models.DecimalField(max_digits=6, decimal_places=2)
    notes = models.CharField(max_length=255, blank=True)

    def __str__(self):
        return f"{self.criterion}: {self.raw_score} (w={self.weight})"
