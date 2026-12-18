from datetime import timedelta
from celery import shared_task
from django.utils import timezone
from accounts.models import UserPreferences
from subscriptions.models import UserSubscription
from .models import Notification


@shared_task(name="notifications.tasks.generate_renewal_and_expiry_alerts")
def generate_renewal_and_expiry_alerts():
    today = timezone.localdate()
    soon = today + timedelta(days=5)
    created_count = 0

    for us in UserSubscription.objects.select_related("user", "subscription_tier__subscription").filter(
        renewal_date__isnull=False, renewal_date__lte=soon, renewal_date__gte=today
    ):
        name = us.subscription_tier.subscription.name if us.subscription_tier else us.custom_service_name
        _, created = Notification.objects.get_or_create(
            user=us.user,
            notification_type=Notification.Type.RENEWAL_APPROACHING,
            title=f"Renewal approaching: {name}",
            defaults={
                "message": f"Your {name} subscription renews on {us.renewal_date}. Check if a telecom bundle saves you money."
            },
        )
        if created:
            created_count += 1

    for pref in UserPreferences.objects.select_related("user").filter(
        current_recharge_expiry_date__isnull=False,
        current_recharge_expiry_date__lte=soon,
        current_recharge_expiry_date__gte=today,
    ):
        _, created = Notification.objects.get_or_create(
            user=pref.user,
            notification_type=Notification.Type.EXPIRY_APPROACHING,
            title="Your current recharge is expiring soon",
            defaults={
                "message": f"Your recharge expires on {pref.current_recharge_expiry_date}. Review your updated recommendations."
            },
        )
        if created:
            created_count += 1

    return {"alerts_created": created_count}
