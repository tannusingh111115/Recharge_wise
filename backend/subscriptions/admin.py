from django.contrib import admin
from .models import (
    DigitalSubscription,
    SubscriptionProvider,
    SubscriptionTier,
    UserSubscription,
)

admin.site.register(SubscriptionProvider)
admin.site.register(DigitalSubscription)
admin.site.register(SubscriptionTier)
admin.site.register(UserSubscription)
