from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import (
    AdminFeedbackUpdateView,
    NotificationPreferenceView,
    NotificationViewSet,
    UserFeedbackCreateListView,
)

router = DefaultRouter()
router.register("alerts", NotificationViewSet, basename="notifications")

urlpatterns = [
    path("preferences/", NotificationPreferenceView.as_view(), name="notification-preferences"),
    path("feedback/", UserFeedbackCreateListView.as_view(), name="user-feedback"),
    path("feedback/<uuid:pk>/admin/", AdminFeedbackUpdateView.as_view(), name="admin-feedback-update"),
    path("", include(router.urls)),
]
