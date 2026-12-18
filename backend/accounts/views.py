from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from notifications.models import NotificationPreference
from .models import (
    AuditLog,
    EmailVerificationToken,
    PasswordResetToken,
    UserPreferences,
    UserProfile,
)
from .permissions import IsAdminRole
from .serializers import (
    AdminUserUpdateSerializer,
    AuditLogSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    RegisterSerializer,
    UserPreferencesSerializer,
    UserProfileSerializer,
    UserSerializer,
)

User = get_user_model()


def _log_audit(user, action, target_type="", target_id="", metadata=None, request=None):
    ip = None
    if request:
        xff = request.META.get("HTTP_X_FORWARDED_FOR")
        ip = xff.split(",")[0].strip() if xff else request.META.get("REMOTE_ADDR")
    AuditLog.objects.create(
        user=user if user and user.is_authenticated else None,
        action=action,
        target_type=target_type,
        target_id=str(target_id),
        metadata=metadata or {},
        ip_address=ip,
    )


def _tokens_for_user(user):
    refresh = RefreshToken.for_user(user)
    return {
        "refresh": str(refresh),
        "access": str(refresh.access_token),
    }


class RegisterView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    @transaction.atomic
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        user = User.objects.create_user(
            email=data["email"],
            password=data["password"],
        )
        UserProfile.objects.create(
            user=user,
            display_name=data.get("display_name", ""),
            privacy_policy_accepted_at=(
                timezone.now() if data.get("accept_privacy_policy") else None
            ),
        )
        UserPreferences.objects.create(
            user=user,
            priority_weights={
                "affordability": 8,
                "data": 7,
                "calling": 7,
                "validity": 6,
                "ott": 5,
                "ai": 4,
                "productivity": 4,
                "design": 2,
                "cloud": 3,
                "music": 4,
            },
            flexible_constraints={"budget": True, "validity": True, "operator": True},
        )
        NotificationPreference.objects.create(user=user)

        token_obj = EmailVerificationToken.objects.create(user=user)
        verify_url = f"{settings.FRONTEND_URL}/verify-email?token={token_obj.token}"
        send_mail(
            subject="Verify your RechargeWise email",
            message=f"Welcome to RechargeWise! Verify your email at: {verify_url}",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=True,
        )
        _log_audit(user, "user.registered", "User", user.id, request=request)

        return Response(
            {
                "user": UserSerializer(user).data,
                "tokens": _tokens_for_user(user),
                "verification_token_preview": str(token_obj.token) if settings.DEBUG else None,
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request):
        email = (request.data.get("email") or "").lower().strip()
        password = request.data.get("password") or ""
        user = authenticate(request, email=email, password=password)
        if not user:
            return Response(
                {"detail": "Invalid email or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        if not user.is_active:
            return Response(
                {"detail": "This account has been deactivated."},
                status=status.HTTP_403_FORBIDDEN,
            )
        _log_audit(user, "user.login", "User", user.id, request=request)
        return Response(
            {
                "user": UserSerializer(user).data,
                "tokens": _tokens_for_user(user),
            }
        )


class LogoutView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get("refresh")
        if refresh_token:
            try:
                token = RefreshToken(refresh_token)
                token.blacklist()
            except Exception:
                pass
        _log_audit(request.user, "user.logout", "User", request.user.id, request=request)
        return Response({"detail": "Logged out successfully."})


class VerifyEmailView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        token_str = request.data.get("token")
        if not token_str:
            return Response(
                {"detail": "Verification token is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            token_obj = EmailVerificationToken.objects.select_related("user").get(
                token=token_str
            )
        except EmailVerificationToken.DoesNotExist:
            return Response(
                {"detail": "Invalid verification token."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not token_obj.is_valid:
            return Response(
                {"detail": "Verification token has expired or was already used."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        token_obj.used_at = timezone.now()
        token_obj.save(update_fields=["used_at"])
        token_obj.user.is_email_verified = True
        token_obj.user.save(update_fields=["is_email_verified"])
        return Response({"detail": "Email verified successfully."})


class PasswordResetRequestView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].lower().strip()
        user = User.objects.filter(email=email, is_active=True).first()
        preview_token = None
        if user:
            token_obj = PasswordResetToken.objects.create(user=user)
            reset_url = f"{settings.FRONTEND_URL}/reset-password?token={token_obj.token}"
            send_mail(
                subject="Reset your RechargeWise password",
                message=f"Reset your password at: {reset_url}",
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=True,
            )
            if settings.DEBUG:
                preview_token = str(token_obj.token)
        return Response(
            {
                "detail": "If an account exists for that email, a reset link has been sent.",
                "reset_token_preview": preview_token,
            }
        )


class PasswordResetConfirmView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            token_obj = PasswordResetToken.objects.select_related("user").get(
                token=serializer.validated_data["token"]
            )
        except PasswordResetToken.DoesNotExist:
            return Response(
                {"detail": "Invalid password reset token."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not token_obj.is_valid:
            return Response(
                {"detail": "Password reset token has expired or was already used."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        token_obj.user.set_password(serializer.validated_data["new_password"])
        token_obj.user.save(update_fields=["password"])
        token_obj.used_at = timezone.now()
        token_obj.save(update_fields=["used_at"])
        _log_audit(
            token_obj.user,
            "user.password_reset",
            "User",
            token_obj.user.id,
            request=request,
        )
        return Response({"detail": "Password has been reset successfully."})


class MeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)

    def patch(self, request):
        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        serializer = UserProfileSerializer(profile, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(UserSerializer(request.user).data)


class PreferencesView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        prefs, _ = UserPreferences.objects.get_or_create(user=request.user)
        return Response(UserPreferencesSerializer(prefs).data)

    def put(self, request):
        prefs, _ = UserPreferences.objects.get_or_create(user=request.user)
        serializer = UserPreferencesSerializer(prefs, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def patch(self, request):
        return self.put(request)


class OnboardingView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        prefs, _ = UserPreferences.objects.get_or_create(user=request.user)

        profile_data = request.data.get("profile", {})
        if profile_data:
            p_ser = UserProfileSerializer(profile, data=profile_data, partial=True)
            p_ser.is_valid(raise_exception=True)
            p_ser.save()

        prefs_data = request.data.get("preferences", {})
        prefs_data["onboarding_completed"] = True
        pref_ser = UserPreferencesSerializer(prefs, data=prefs_data, partial=True)
        pref_ser.is_valid(raise_exception=True)
        pref_ser.save()

        _log_audit(request.user, "user.onboarding_completed", "User", request.user.id, request=request)
        return Response(UserSerializer(request.user).data)


class ExportUserDataView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        saved = list(
            user.saved_plans.values("plan__name", "plan__price", "plan__operator__name", "created_at")
        )
        subs = list(
            user.subscription_inventory.values(
                "subscription_tier__subscription__name",
                "subscription_tier__tier_name",
                "custom_service_name",
                "intent",
                "expiry_date",
            )
        )
        return Response(
            {
                "exported_at": timezone.now(),
                "account": UserSerializer(user).data,
                "saved_plans": saved,
                "subscription_inventory": subs,
            }
        )


class DeleteAccountView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request):
        user = request.user
        email = user.email
        _log_audit(user, "user.deleted", "User", user.id, {"email": email}, request=request)
        user.delete()
        return Response(
            {"detail": "Your account and personal data have been permanently deleted."},
            status=status.HTTP_200_OK,
        )


class AdminUserListView(generics.ListAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = UserSerializer
    queryset = User.objects.select_related("profile", "preferences").all()
    search_fields = ["email", "profile__display_name"]
    filterset_fields = ["role", "is_active", "is_email_verified"]


class AdminUserDetailView(generics.RetrieveUpdateAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = AdminUserUpdateSerializer
    queryset = User.objects.all()

    def perform_update(self, serializer):
        instance = serializer.save()
        _log_audit(
            self.request.user,
            "admin.user_updated",
            "User",
            instance.id,
            serializer.validated_data,
            request=self.request,
        )


class AdminAuditLogListView(generics.ListAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = AuditLogSerializer
    queryset = AuditLog.objects.select_related("user").all()
