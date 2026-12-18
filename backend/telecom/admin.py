from django.contrib import admin
from .models import (
    NetworkExperienceReport,
    Operator,
    PlanBenefit,
    PlanEligibility,
    PlanSubscription,
    SavedPlan,
    TelecomCircle,
    TelecomPlan,
)

admin.site.register(Operator)
admin.site.register(TelecomCircle)
admin.site.register(TelecomPlan)
admin.site.register(PlanBenefit)
admin.site.register(PlanEligibility)
admin.site.register(PlanSubscription)
admin.site.register(SavedPlan)
admin.site.register(NetworkExperienceReport)
