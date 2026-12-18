from django.utils import timezone
from rest_framework import generics, permissions, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAdminRole
from .models import Notification, NotificationPreference, UserFeedback
from .serializers import (
    NotificationPreferenceSerializer,
    NotificationSerializer,
    UserFeedbackSerializer,
)


class NotificationViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Notification.objects.filter(user=self.request.user)

    @action(detail=True, methods=["post"], url_path="read")
    def mark_read(self, request, pk=None):
        notif = self.get_object()
        notif.is_read = True
        notif.save(update_fields=["is_read"])
        return Response(NotificationSerializer(notif).data)

    @action(detail=False, methods=["post"], url_path="read-all")
    def mark_all_read(self, request):
        self.get_queryset().filter(is_read=False).update(is_read=True)
        return Response({"detail": "All notifications marked as read."})


class NotificationPreferenceView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        prefs, _ = NotificationPreference.objects.get_or_create(user=request.user)
        return Response(NotificationPreferenceSerializer(prefs).data)

    def put(self, request):
        prefs, _ = NotificationPreference.objects.get_or_create(user=request.user)
        ser = NotificationPreferenceSerializer(prefs, data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        ser.save()
        return Response(ser.data)


class UserFeedbackCreateListView(generics.ListCreateAPIView):
    serializer_class = UserFeedbackSerializer

    def get_permissions(self):
        if self.request.method == "POST":
            return [permissions.AllowAny()]
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        if self.request.user.is_admin_role:
            return UserFeedback.objects.select_related("user").all()
        return UserFeedback.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        user = self.request.user if self.request.user.is_authenticated else None
        serializer.save(user=user)


class AdminFeedbackUpdateView(generics.UpdateAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = UserFeedbackSerializer
    queryset = UserFeedback.objects.all()

    def patch(self, request, *args, **kwargs):
        obj = self.get_object()
        if "status" in request.data:
            obj.status = request.data["status"]
            if obj.status in (UserFeedback.Status.RESOLVED, UserFeedback.Status.DISMISSED):
                obj.resolved_at = timezone.now()
        if "admin_notes" in request.data:
            obj.admin_notes = request.data["admin_notes"]
        obj.save()
        return Response(UserFeedbackSerializer(obj).data)
