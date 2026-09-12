from django.db import models
from django.conf import settings
from core.models import TimeStampedModel
from departments.models import Department, Room


class DoctorProfile(TimeStampedModel):
    """Doctor professional profile, credentials, and consultation details."""
    SPECIALIZATIONS = [
        ('CARDIOLOGY', 'Cardiologist'),
        ('NEUROLOGY', 'Neurologist'),
        ('ORTHOPEDICS', 'Orthopedic Surgeon'),
        ('PEDIATRICS', 'Pediatrician'),
        ('GENERAL_MEDICINE', 'General Physician / Internist'),
        ('GENERAL_SURGERY', 'General Surgeon'),
        ('GYNECOLOGY', 'Obstetrician & Gynecologist'),
        ('DERMATOLOGY', 'Dermatologist'),
        ('OPHTHALMOLOGY', 'Ophthalmologist'),
        ('ENT', 'ENT Specialist (Otolaryngologist)'),
        ('EMERGENCY', 'Emergency Medicine Physician'),
        ('ICU_INTENSIVIST', 'Critical Care / Intensivist'),
        ('RADIOLOGY', 'Radiologist'),
        ('PATHOLOGY', 'Pathologist'),
        ('PSYCHIATRY', 'Psychiatrist'),
        ('UROLOGY', 'Urologist'),
        ('NEPHROLOGY', 'Nephrologist'),
        ('ONCOLOGY', 'Oncologist'),
        ('DENTISTRY', 'Dental Surgeon'),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='doctor_profile'
    )
    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        related_name='doctors'
    )
    specialization = models.CharField(max_length=50, choices=SPECIALIZATIONS, default='GENERAL_MEDICINE')
    sub_specialization = models.CharField(max_length=150, blank=True)
    qualification = models.CharField(max_length=200, help_text="e.g. MBBS, MD (Cardiology), MRCP, FRCS")
    license_number = models.CharField(max_length=100, unique=True, help_text="Medical Council License Number")
    experience_years = models.PositiveIntegerField(default=1)
    consultation_fee = models.DecimalField(max_digits=10, decimal_places=2, default=50.00)
    followup_fee = models.DecimalField(max_digits=10, decimal_places=2, default=25.00)
    assigned_room = models.ForeignKey(Room, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_doctors')
    biography = models.TextField(blank=True)
    is_available = models.BooleanField(default=True)
    is_on_duty = models.BooleanField(default=True)

    class Meta:
        ordering = ['user__first_name', 'user__last_name']

    def __str__(self):
        return f"Dr. {self.user.get_full_name() or self.user.username} ({self.get_specialization_display()})"

    @property
    def full_name(self):
        return f"Dr. {self.user.get_full_name() or self.user.username}"


class DoctorSchedule(TimeStampedModel):
    """Weekly working schedule and slot capacity per doctor."""
    DAYS_OF_WEEK = [
        (0, 'Monday'),
        (1, 'Tuesday'),
        (2, 'Wednesday'),
        (3, 'Thursday'),
        (4, 'Friday'),
        (5, 'Saturday'),
        (6, 'Sunday'),
    ]

    doctor = models.ForeignKey(DoctorProfile, on_delete=models.CASCADE, related_name='schedules')
    day_of_week = models.IntegerField(choices=DAYS_OF_WEEK)
    start_time = models.TimeField()
    end_time = models.TimeField()
    slot_duration_minutes = models.PositiveIntegerField(default=15)
    max_patients = models.PositiveIntegerField(default=25)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['day_of_week', 'start_time']
        unique_together = ['doctor', 'day_of_week', 'start_time']

    def __str__(self):
        return f"{self.doctor} - {self.get_day_of_week_display()}: {self.start_time.strftime('%H:%M')} to {self.end_time.strftime('%H:%M')}"
