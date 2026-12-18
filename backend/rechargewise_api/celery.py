import os
from celery import Celery
from celery.schedules import crontab

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rechargewise_api.settings")

app = Celery("rechargewise_api")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()

# Daily update at 4:30 AM IST
app.conf.beat_schedule = {
    "daily-telecom-subscription-sync": {
        "task": "automation.tasks.run_daily_data_pipeline",
        "schedule": crontab(hour=4, minute=30),
    },
    "daily-expiry-and-renewal-alerts": {
        "task": "notifications.tasks.generate_renewal_and_expiry_alerts",
        "schedule": crontab(hour=8, minute=0),
    },
}
app.conf.timezone = "Asia/Kolkata"
