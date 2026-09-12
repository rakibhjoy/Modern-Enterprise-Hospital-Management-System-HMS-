import datetime
from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from core.models import TimeStampedModel
from patients.models import Patient
from doctors.models import DoctorProfile
from departments.models import Department


class Appointment(TimeStampedModel):
    """Outpatient and clinic appointment bookings with token numbers."""
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending Confirmation'
        CONFIRMED = 'CONFIRMED', 'Confirmed'
        CHECKED_IN = 'CHECKED_IN', 'Checked In'
        IN_CONSULTATION = 'IN_CONSULTATION', 'In Consultation'
        COMPLETED = 'COMPLETED', 'Completed'
        CANCELLED = 'CANCELLED', 'Cancelled'
        NO_SHOW = 'NO_SHOW', 'No Show'

    class AppointmentType(models.TextChoices):
        FIRST_VISIT = 'FIRST_VISIT', 'First Visit'
        FOLLOW_UP = 'FOLLOW_UP', 'Follow-up'
        ROUTINE = 'ROUTINE', 'Routine Checkup'
        EMERGENCY = 'EMERGENCY', 'Emergency'
        WALK_IN = 'WALK_IN', 'Walk-in'
        TELEHEALTH = 'TELEHEALTH', 'Telehealth / Online'

    class Priority(models.TextChoices):
        NORMAL = 'NORMAL', 'Normal'
        URGENT = 'URGENT', 'Urgent'
        EMERGENCY = 'EMERGENCY', 'Emergency'

    appointment_number = models.CharField(max_length=30, unique=True, db_index=True)
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='appointments')
    doctor = models.ForeignKey(DoctorProfile, on_delete=models.CASCADE, related_name='appointments')
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, related_name='appointments')
    appointment_date = models.DateField(db_index=True)
    appointment_time = models.TimeField()
    token_number = models.PositiveIntegerField(default=1)
    appointment_type = models.CharField(max_length=20, choices=AppointmentType.choices, default=AppointmentType.FIRST_VISIT)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.CONFIRMED, db_index=True)
    priority = models.CharField(max_length=20, choices=Priority.choices, default=Priority.NORMAL)
    reason_for_visit = models.TextField(blank=True)
    clinical_notes = models.TextField(blank=True)
    cancellation_reason = models.TextField(blank=True)
    booked_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ['appointment_date', 'appointment_time']
        indexes = [
            models.Index(fields=['doctor', 'appointment_date']),
            models.Index(fields=['patient', 'appointment_date']),
            models.Index(fields=['status']),
        ]

    def __str__(self):
        return f"{self.appointment_number} - {self.patient.full_name} with {self.doctor} on {self.appointment_date} at {self.appointment_time.strftime('%H:%M')}"

    def clean(self):
        # Prevent double-booking for the same doctor at the same date and time (unless cancelled)
        if self.doctor_id and self.appointment_date and self.appointment_time:
            conflicts = Appointment.objects.filter(
                doctor=self.doctor,
                appointment_date=self.appointment_date,
                appointment_time=self.appointment_time
            ).exclude(status__in=[self.Status.CANCELLED, self.Status.NO_SHOW])
            if self.pk:
                conflicts = conflicts.exclude(pk=self.pk)
            if conflicts.exists():
                raise ValidationError(f"Doctor {self.doctor.full_name} is already booked at {self.appointment_time.strftime('%H:%M')} on {self.appointment_date}.")

    def save(self, *args, **kwargs):
        if not self.appointment_number:
            year = datetime.datetime.now().year
            last_apt = Appointment.objects.filter(appointment_number__startswith=f"APT-{year}-").order_by('-id').first()
            if last_apt and last_apt.appointment_number:
                try:
                    last_seq = int(last_apt.appointment_number.split('-')[-1])
                    new_seq = last_seq + 1
                except (ValueError, IndexError):
                    new_seq = Appointment.objects.count() + 1
            else:
                new_seq = Appointment.objects.count() + 1
            self.appointment_number = f"APT-{year}-{new_seq:05d}"

        if not self.token_number and self.doctor_id and self.appointment_date:
            # Auto-assign sequential token number for this doctor on this day
            last_token = Appointment.objects.filter(
                doctor=self.doctor,
                appointment_date=self.appointment_date
            ).aggregate(models.Max('token_number'))['token_number__max']
            self.token_number = (last_token or 0) + 1

        if not self.department and self.doctor and self.doctor.department:
            self.department = self.doctor.department

        super().save(*args, **kwargs)

    @property
    def status_badge(self):
        mapping = {
            'PENDING': 'badge-warning',
            'CONFIRMED': 'badge-primary',
            'CHECKED_IN': 'badge-info',
            'IN_CONSULTATION': 'badge-indigo',
            'COMPLETED': 'badge-success',
            'CANCELLED': 'badge-danger',
            'NO_SHOW': 'badge-secondary',
        }
        return mapping.get(self.status, 'badge-light')


class PatientQueue(TimeStampedModel):
    """Live daily consultation queue for reception and doctor caller board."""
    appointment = models.OneToOneField(Appointment, on_delete=models.CASCADE, related_name='queue_entry')
    doctor = models.ForeignKey(DoctorProfile, on_delete=models.CASCADE, related_name='active_queue')
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True)
    token_number = models.PositiveIntegerField()
    status = models.CharField(
        max_length=20,
        choices=[
            ('WAITING', 'Waiting'),
            ('CALLED', 'Called'),
            ('IN_CONSULTATION', 'In Consultation'),
            ('COMPLETED', 'Completed'),
            ('CANCELLED', 'Cancelled'),
        ],
        default='WAITING'
    )
    called_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['token_number']

    def __str__(self):
        return f"Token #{self.token_number} - {self.appointment.patient.full_name} ({self.status})"
