import uuid
from datetime import timedelta
from django.contrib.auth.models import (
    AbstractBaseUser,
    BaseUserManager,
    PermissionsMixin,
)
from django.db import models
from django.utils import timezone


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Email address is required")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("role", User.Role.ADMIN)
        extra_fields.setdefault("is_email_verified", True)
        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    class Role(models.TextChoices):
        USER = "user", "User"
        MODERATOR = "moderator", "Moderator"
        ADMIN = "admin", "Admin"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True, db_index=True)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.USER)
    is_email_verified = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.email

    @property
    def is_admin_role(self):
        return self.role == self.Role.ADMIN or self.is_superuser


class UserProfile(models.Model):
    class Theme(models.TextChoices):
        LIGHT = "light", "Light"
        DARK = "dark", "Dark"
        SYSTEM = "system", "System Default"

    class Occupation(models.TextChoices):
        STUDENT = "student", "Student"
        PROFESSIONAL = "professional", "Working Professional"
        ENTERTAINMENT = "entertainment", "Entertainment Enthusiast"
        CREATOR = "creator", "Creator / Freelancer"
        BASIC = "basic", "Basic / Minimal User"
        FAMILY = "family", "Family / Household"
        OTHER = "other", "Other"

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    display_name = models.CharField(max_length=120, blank=True)
    age_group = models.CharField(max_length=32, blank=True)
    occupation = models.CharField(
        max_length=32, choices=Occupation.choices, default=Occupation.OTHER
    )
    city = models.CharField(max_length=100, blank=True)
    telecom_circle = models.ForeignKey(
        "telecom.TelecomCircle",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="users",
    )
    theme_preference = models.CharField(
        max_length=16, choices=Theme.choices, default=Theme.SYSTEM
    )
    consent_location = models.BooleanField(default=False)
    consent_analytics = models.BooleanField(default=True)
    consent_notifications = models.BooleanField(default=True)
    privacy_policy_accepted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Profile({self.user.email})"


class UserPreferences(models.Model):
    class ConnectionType(models.TextChoices):
        PREPAID = "prepaid", "Prepaid"
        POSTPAID = "postpaid", "Postpaid"

    class DataPreference(models.TextChoices):
        DAILY = "daily", "Daily Data Limit"
        MONTHLY = "monthly", "Bulk / Monthly Data"
        ANY = "any", "No Preference"

    class CallingRequirement(models.TextChoices):
        UNLIMITED = "unlimited", "Unlimited Calling"
        MODERATE = "moderate", "Moderate Calling"
        MINIMAL = "minimal", "Minimal / Incoming Only"

    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="preferences"
    )
    current_operator = models.ForeignKey(
        "telecom.Operator",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="preferring_users",
    )
    allow_operator_switch = models.BooleanField(default=True)
    connection_type = models.CharField(
        max_length=16, choices=ConnectionType.choices, default=ConnectionType.PREPAID
    )
    current_recharge_amount = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    monthly_data_gb = models.DecimalField(
        max_digits=8, decimal_places=2, default=30.0
    )
    daily_data_gb = models.DecimalField(
        max_digits=6, decimal_places=2, default=1.5
    )
    data_preference = models.CharField(
        max_length=16, choices=DataPreference.choices, default=DataPreference.DAILY
    )
    calling_requirement = models.CharField(
        max_length=16,
        choices=CallingRequirement.choices,
        default=CallingRequirement.UNLIMITED,
    )
    sms_requirement = models.CharField(max_length=32, default="standard")
    preferred_validity_days = models.PositiveIntegerField(default=28)
    requires_5g = models.BooleanField(default=False)
    network_preference = models.CharField(max_length=64, blank=True)

    # Preferred digital subscription categories & specific services
    preferred_ott_services = models.JSONField(default=list, blank=True)
    preferred_music_services = models.JSONField(default=list, blank=True)
    preferred_ai_services = models.JSONField(default=list, blank=True)
    preferred_design_services = models.JSONField(default=list, blank=True)
    preferred_productivity_services = models.JSONField(default=list, blank=True)
    preferred_cloud_services = models.JSONField(default=list, blank=True)

    # Budget
    monthly_telecom_budget = models.DecimalField(
        max_digits=10, decimal_places=2, default=350.00
    )
    monthly_subscription_budget = models.DecimalField(
        max_digits=10, decimal_places=2, default=300.00
    )
    combined_monthly_budget = models.DecimalField(
        max_digits=10, decimal_places=2, default=650.00
    )
    max_recharge_amount = models.DecimalField(
        max_digits=10, decimal_places=2, default=1000.00
    )

    # Priority weights (0 to 10 scale)
    priority_weights = models.JSONField(default=dict, blank=True)
    # Flexible constraints (e.g. {"budget": True, "validity": True, "operator": False})
    flexible_constraints = models.JSONField(default=dict, blank=True)

    # Optional user-entered current recharge expiry date
    current_recharge_expiry_date = models.DateField(null=True, blank=True)

    onboarding_completed = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Preferences({self.user.email})"


class EmailVerificationToken(models.Model):
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="verification_tokens"
    )
    token = models.UUIDField(default=uuid.uuid4, unique=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)

    def save(self, *args, **kwargs):
        if not self.expires_at:
            self.expires_at = timezone.now() + timedelta(hours=24)
        super().save(*args, **kwargs)

    @property
    def is_valid(self):
        return self.used_at is None and self.expires_at > timezone.now()


class PasswordResetToken(models.Model):
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="password_reset_tokens"
    )
    token = models.UUIDField(default=uuid.uuid4, unique=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)

    def save(self, *args, **kwargs):
        if not self.expires_at:
            self.expires_at = timezone.now() + timedelta(hours=2)
        super().save(*args, **kwargs)

    @property
    def is_valid(self):
        return self.used_at is None and self.expires_at > timezone.now()


class AuditLog(models.Model):
    user = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name="audit_logs"
    )
    action = models.CharField(max_length=120, db_index=True)
    target_type = models.CharField(max_length=80, blank=True)
    target_id = models.CharField(max_length=120, blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.action} ({self.created_at:%Y-%m-%d %H:%M})"
