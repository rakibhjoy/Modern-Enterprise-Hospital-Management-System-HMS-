from django.db import models
from django.conf import settings
from core.models import TimeStampedModel


class Notification(TimeStampedModel):
    """In-app notifications for clinical and operational hospital events."""
    class NotificationType(models.TextChoices):
        APPOINTMENT = 'APPOINTMENT', 'Appointment'
        LAB_RESULT = 'LAB_RESULT', 'Lab Result Ready'
        PRESCRIPTION = 'PRESCRIPTION', 'New Prescription'
        BILLING = 'BILLING', 'Billing / Payment'
        ADMISSION = 'ADMISSION', 'Patient Admission'
        DISCHARGE = 'DISCHARGE', 'Patient Discharge'
        LOW_STOCK = 'LOW_STOCK', 'Pharmacy Low Stock'
        CRITICAL_ALERT = 'CRITICAL_ALERT', 'Critical Clinical Alert'
        SYSTEM = 'SYSTEM', 'System Announcement'

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notifications'
    )
    title = models.CharField(max_length=200)
    message = models.TextField()
    notification_type = models.CharField(
        max_length=30,
        choices=NotificationType.choices,
        default=NotificationType.SYSTEM
    )
    link_url = models.CharField(max_length=255, blank=True, help_text="Internal destination URL")
    is_read = models.BooleanField(default=False, db_index=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['recipient', 'is_read']),
        ]

    def __str__(self):
        return f"To {self.recipient.username}: {self.title} ({'Read' if self.is_read else 'Unread'})"

    @property
    def icon_class(self):
        mapping = {
            'APPOINTMENT': 'bi-calendar-event text-primary',
            'LAB_RESULT': 'bi-clipboard2-pulse text-success',
            'PRESCRIPTION': 'bi-capsule text-indigo',
            'BILLING': 'bi-receipt text-warning',
            'ADMISSION': 'bi-hospital text-info',
            'DISCHARGE': 'bi-door-open text-secondary',
            'LOW_STOCK': 'bi-exclamation-triangle text-amber',
            'CRITICAL_ALERT': 'bi-shield-fill-exclamation text-danger',
            'SYSTEM': 'bi-info-circle text-info',
        }
        return mapping.get(self.notification_type, 'bi-bell text-primary')
