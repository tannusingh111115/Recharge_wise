import django_filters
from django.db.models import Q
from .models import TelecomPlan


class TelecomPlanFilter(django_filters.FilterSet):
    operator = django_filters.CharFilter(field_name="operator__slug")
    min_price = django_filters.NumberFilter(field_name="price", lookup_expr="gte")
    max_price = django_filters.NumberFilter(field_name="price", lookup_expr="lte")
    min_validity = django_filters.NumberFilter(field_name="validity_days", lookup_expr="gte")
    max_validity = django_filters.NumberFilter(field_name="validity_days", lookup_expr="lte")
    min_daily_data_gb = django_filters.NumberFilter(
        field_name="daily_data_gb", lookup_expr="gte"
    )
    min_total_data_gb = django_filters.NumberFilter(
        field_name="total_data_gb", lookup_expr="gte"
    )
    supports_5g = django_filters.BooleanFilter(field_name="supports_5g")
    has_ott = django_filters.BooleanFilter(method="filter_has_ott")
    subscription_category = django_filters.CharFilter(
        method="filter_subscription_category"
    )
    circle = django_filters.CharFilter(method="filter_circle")

    class Meta:
        model = TelecomPlan
        fields = [
            "operator",
            "connection_type",
            "calling_type",
            "supports_5g",
            "availability_status",
        ]

    def filter_has_ott(self, queryset, name, value):
        if value is True:
            return queryset.filter(
                bundled_subscriptions__subscription_tier__subscription__category="entertainment"
            ).distinct()
        return queryset

    def filter_subscription_category(self, queryset, name, value):
        if value:
            return queryset.filter(
                bundled_subscriptions__subscription_tier__subscription__category=value
            ).distinct()
        return queryset

    def filter_circle(self, queryset, name, value):
        if value:
            return queryset.filter(
                Q(is_pan_india=True) | Q(circles__code__iexact=value) | Q(circles__id=value if value.isdigit() else -1)
            ).distinct()
        return queryset
