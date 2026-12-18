from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from .views import (
    AdminAuditLogListView,
    AdminUserDetailView,
    AdminUserListView,
    DeleteAccountView,
    ExportUserDataView,
    LoginView,
    LogoutView,
    MeView,
    OnboardingView,
    PasswordResetConfirmView,
    PasswordResetRequestView,
    PreferencesView,
    RegisterView,
    VerifyEmailView,
)

urlpatterns = [
    path("register/", RegisterView.as_view(), name="auth-register"),
    path("login/", LoginView.as_view(), name="auth-login"),
    path("logout/", LogoutView.as_view(), name="auth-logout"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path("verify-email/", VerifyEmailView.as_view(), name="verify-email"),
    path("forgot-password/", PasswordResetRequestView.as_view(), name="forgot-password"),
    path("reset-password/", PasswordResetConfirmView.as_view(), name="reset-password"),
    path("me/", MeView.as_view(), name="auth-me"),
    path("preferences/", PreferencesView.as_view(), name="auth-preferences"),
    path("onboarding/", OnboardingView.as_view(), name="auth-onboarding"),
    path("export-data/", ExportUserDataView.as_view(), name="export-data"),
    path("account/", DeleteAccountView.as_view(), name="delete-account"),
    path("admin/users/", AdminUserListView.as_view(), name="admin-users"),
    path("admin/users/<uuid:pk>/", AdminUserDetailView.as_view(), name="admin-user-detail"),
    path("admin/audit-logs/", AdminAuditLogListView.as_view(), name="admin-audit-logs"),
]
