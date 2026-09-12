from django.db import models
from django.contrib.auth.models import AbstractUser
from core.models import TimeStampedModel, Hospital


class User(AbstractUser):
    """Custom User model with granular RBAC roles for HMS."""

    class Role(models.TextChoices):
        SUPER_ADMIN = 'SUPER_ADMIN', 'Super Admin'
        HOSPITAL_ADMIN = 'HOSPITAL_ADMIN', 'Hospital Admin'
        DOCTOR = 'DOCTOR', 'Doctor'
        NURSE = 'NURSE', 'Nurse'
        RECEPTIONIST = 'RECEPTIONIST', 'Receptionist'
        PHARMACIST = 'PHARMACIST', 'Pharmacist'
        LAB_TECH = 'LAB_TECH', 'Laboratory Staff'
        RADIOLOGIST = 'RADIOLOGIST', 'Radiologist'
        ACCOUNTANT = 'ACCOUNTANT', 'Accountant'
        HR_STAFF = 'HR_STAFF', 'HR / Admin Staff'
        PATIENT = 'PATIENT', 'Patient'
        GUARDIAN = 'GUARDIAN', 'Guardian'

    class Gender(models.TextChoices):
        MALE = 'M', 'Male'
        FEMALE = 'F', 'Female'
        OTHER = 'O', 'Other'

    role = models.CharField(
        max_length=25,
        choices=Role.choices,
        default=Role.PATIENT,
        db_index=True,
        help_text="Primary system role controlling access and dashboard"
    )
    hospital = models.ForeignKey(
        Hospital,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='users',
        help_text="Hospital branch this user belongs to"
    )
    phone_number = models.CharField(max_length=20, blank=True)
    gender = models.CharField(max_length=2, choices=Gender.choices, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    profile_picture = models.ImageField(upload_to='avatars/', null=True, blank=True)
    address = models.TextField(blank=True)
    city = models.CharField(max_length=100, blank=True)
    national_id = models.CharField(max_length=50, blank=True, help_text="SSN / National ID / Passport")
    is_verified = models.BooleanField(default=True)

    class Meta:
        ordering = ['-date_joined']
        indexes = [
            models.Index(fields=['role', 'is_active']),
        ]

    def __str__(self):
        full_name = self.get_full_name()
        return f"{full_name if full_name else self.username} ({self.get_role_display()})"

    @property
    def is_super_admin(self):
        return self.is_superuser or self.role == self.Role.SUPER_ADMIN

    @property
    def is_hospital_admin(self):
        return self.is_super_admin or self.role == self.Role.HOSPITAL_ADMIN

    @property
    def is_doctor(self):
        return self.role == self.Role.DOCTOR

    @property
    def is_nurse(self):
        return self.role == self.Role.NURSE

    @property
    def is_clinical_staff(self):
        return self.role in (self.Role.DOCTOR, self.Role.NURSE, self.Role.LAB_TECH, self.Role.RADIOLOGIST)

    @property
    def is_receptionist(self):
        return self.role == self.Role.RECEPTIONIST

    @property
    def is_pharmacist(self):
        return self.role == self.Role.PHARMACIST

    @property
    def is_lab_tech(self):
        return self.role == self.Role.LAB_TECH

    @property
    def is_radiologist(self):
        return self.role == self.Role.RADIOLOGIST

    @property
    def is_accountant(self):
        return self.role == self.Role.ACCOUNTANT

    @property
    def is_hr_staff(self):
        return self.role == self.Role.HR_STAFF

    @property
    def is_patient(self):
        return self.role == self.Role.PATIENT

    @property
    def is_guardian(self):
        return self.role == self.Role.GUARDIAN

    @property
    def avatar_url(self):
        if self.profile_picture:
            return self.profile_picture.url
        return f"https://ui-avatars.com/api/?name={self.get_full_name() or self.username}&background=0ea5e9&color=fff&bold=true"


class UserActivity(TimeStampedModel):
    """Track user login sessions and device metadata."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='activities')
    login_time = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=255, blank=True)
    session_key = models.CharField(max_length=100, blank=True)

    class Meta:
        ordering = ['-login_time']
