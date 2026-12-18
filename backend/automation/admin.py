from django.contrib import admin
from .models import DataCollectionRun, DataSource, PlanHistory, VerificationLog

admin.site.register(DataSource)
admin.site.register(DataCollectionRun)
admin.site.register(PlanHistory)
admin.site.register(VerificationLog)
