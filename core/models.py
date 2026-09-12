from django.db import models
from django.conf import settings


class TimeStampedModel(models.Model):
    """Abstract base model with auto-timestamping."""
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Hospital(TimeStampedModel):
    """Hospital / Branch model for multi-branch architecture."""
    name = models.CharField(max_length=200, unique=True)
    code = models.CharField(max_length=20, unique=True, help_text="e.g. HOSP-MAIN, HOSP-WEST")
    tagline = models.CharField(max_length=255, blank=True)
    address = models.TextField()
    phone = models.CharField(max_length=50)
    email = models.EmailField()
    website = models.URLField(blank=True)
    license_number = models.CharField(max_length=100, blank=True)
    is_main_branch = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    logo = models.ImageField(upload_to='hospital_logos/', null=True, blank=True)

    class Meta:
        ordering = ['-is_main_branch', 'name']

    def __str__(self):
        return f"{self.name} ({self.code})"


class AuditLog(models.Model):
    """Immutable audit trail for tracking critical hospital actions."""
    ACTION_CHOICES = [
        ('CREATE', 'Create Record'),
        ('UPDATE', 'Update Record'),
        ('DELETE', 'Delete Record'),
        ('LOGIN', 'User Login'),
        ('LOGOUT', 'User Logout'),
        ('VIEW', 'View Sensitive Record'),
        ('DISPENSE', 'Dispense Medication'),
        ('ADMIT', 'Patient Admission'),
        ('DISCHARGE', 'Patient Discharge'),
        ('BILLING', 'Process Payment / Billing'),
        ('EXPORT', 'Data Export'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='audit_logs'
    )
    hospital = models.ForeignKey(
        Hospital,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='audit_logs'
    )
    action = models.CharField(max_length=20, choices=ACTION_CHOICES, db_index=True)
    module = models.CharField(max_length=100, db_index=True)
    object_id = models.CharField(max_length=100, blank=True, null=True)
    object_repr = models.CharField(max_length=255, blank=True)
    details = models.TextField(blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=255, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['action', 'module']),
            models.Index(fields=['timestamp']),
        ]

    def __str__(self):
        user_display = self.user.get_full_name() if self.user else "System/Anonymous"
        return f"[{self.timestamp:%Y-%m-%d %H:%M}] {user_display} - {self.action} ({self.module})"
