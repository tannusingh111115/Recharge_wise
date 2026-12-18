from rest_framework import generics, permissions, viewsets
from accounts.permissions import IsAdminRole
from .models import (
    DigitalSubscription,
    SubscriptionProvider,
    SubscriptionTier,
    UserSubscription,
)
from .serializers import (
    DigitalSubscriptionSerializer,
    SubscriptionProviderSerializer,
    SubscriptionTierSerializer,
    UserSubscriptionSerializer,
)


class SubscriptionProviderListView(generics.ListAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = SubscriptionProviderSerializer
    queryset = SubscriptionProvider.objects.filter(is_active=True)
    pagination_class = None


class DigitalSubscriptionViewSet(viewsets.ModelViewSet):
    serializer_class = DigitalSubscriptionSerializer
    queryset = (
        DigitalSubscription.objects.select_related("provider")
        .prefetch_related("tiers")
        .all()
    )
    filterset_fields = ["category", "provider__slug", "is_active"]
    search_fields = ["name", "description", "provider__name"]

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [permissions.AllowAny()]
        return [IsAdminRole()]


class SubscriptionTierViewSet(viewsets.ModelViewSet):
    serializer_class = SubscriptionTierSerializer
    queryset = SubscriptionTier.objects.select_related("subscription").all()
    filterset_fields = ["subscription__slug", "subscription__category", "is_active"]

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [permissions.AllowAny()]
        return [IsAdminRole()]


class UserSubscriptionViewSet(viewsets.ModelViewSet):
    serializer_class = UserSubscriptionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return UserSubscription.objects.select_related(
            "subscription_tier", "subscription_tier__subscription"
        ).filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
