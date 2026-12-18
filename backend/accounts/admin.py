from django.contrib import admin
from .models import AuditLog, User, UserPreferences, UserProfile

admin.site.register(User)
admin.site.register(UserProfile)
admin.site.register(UserPreferences)
admin.site.register(AuditLog)
