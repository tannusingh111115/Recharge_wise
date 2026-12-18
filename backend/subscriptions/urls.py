from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import (
    DigitalSubscriptionViewSet,
    SubscriptionProviderListView,
    SubscriptionTierViewSet,
    UserSubscriptionViewSet,
)

router = DefaultRouter()
router.register("catalog", DigitalSubscriptionViewSet, basename="subscription-catalog")
router.register("tiers", SubscriptionTierViewSet, basename="subscription-tiers")
router.register("inventory", UserSubscriptionViewSet, basename="user-subscriptions")

urlpatterns = [
    path("providers/", SubscriptionProviderListView.as_view(), name="subscription-providers"),
    path("", include(router.urls)),
]
