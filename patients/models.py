import datetime
from django.db import models
from django.conf import settings
from core.models import TimeStampedModel, Hospital


class Patient(TimeStampedModel):
    """Core Patient Model with automated unique Medical Record Number (MRN)."""
    BLOOD_GROUPS = [
        ('A+', 'A Positive (A+)'),
        ('A-', 'A Negative (A-)'),
        ('B+', 'B Positive (B+)'),
        ('B-', 'B Negative (B-)'),
        ('AB+', 'AB Positive (AB+)'),
        ('AB-', 'AB Negative (AB-)'),
        ('O+', 'O Positive (O+)'),
        ('O-', 'O Negative (O-)'),
        ('UNKNOWN', 'Unknown'),
    ]

    GENDER_CHOICES = [
        ('M', 'Male'),
        ('F', 'Female'),
        ('O', 'Other'),
    ]

    MARITAL_STATUS = [
        ('SINGLE', 'Single'),
        ('MARRIED', 'Married'),
        ('DIVORCED', 'Divorced'),
        ('WIDOWED', 'Widowed'),
    ]

    mrn = models.CharField(max_length=30, unique=True, db_index=True, help_text="Medical Record Number")
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='patient_profile'
    )
    hospital = models.ForeignKey(Hospital, on_delete=models.SET_NULL, null=True, blank=True, related_name='patients')
    
    # Personal Info
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    gender = models.CharField(max_length=2, choices=GENDER_CHOICES)
    date_of_birth = models.DateField()
    marital_status = models.CharField(max_length=20, choices=MARITAL_STATUS, default='SINGLE')
    blood_group = models.CharField(max_length=10, choices=BLOOD_GROUPS, default='UNKNOWN')
    photo = models.ImageField(upload_to='patient_photos/', null=True, blank=True)
    
    # Contact Details
    phone = models.CharField(max_length=30, db_index=True)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    city = models.CharField(max_length=100, blank=True)
    national_id = models.CharField(max_length=50, blank=True, help_text="SSN, National ID, or Passport")
    
    # Emergency Contact
    emergency_contact_name = models.CharField(max_length=150, blank=True)
    emergency_contact_relation = models.CharField(max_length=50, blank=True)
    emergency_contact_phone = models.CharField(max_length=30, blank=True)
    
    # Insurance Information
    insurance_provider = models.CharField(max_length=150, blank=True)
    insurance_policy_number = models.CharField(max_length=100, blank=True)
    
    # Medical Background
    known_allergies = models.TextField(blank=True, help_text="Penicillin, Peanuts, Latex, etc.")
    chronic_conditions = models.TextField(blank=True, help_text="Hypertension, Diabetes, Asthma, etc.")
    surgical_history = models.TextField(blank=True)
    family_medical_history = models.TextField(blank=True)
    
    # Status
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['mrn']),
            models.Index(fields=['first_name', 'last_name']),
            models.Index(fields=['phone']),
        ]

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.mrn})"

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"

    @property
    def age(self):
        if not self.date_of_birth:
            return 0
        today = datetime.date.today()
        return today.year - self.date_of_birth.year - (
            (today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day)
        )

    def save(self, *args, **kwargs):
        if not self.mrn:
            # Generate automated unique MRN: MRN-YYYY-XXXXX
            year = datetime.datetime.now().year
            last_patient = Patient.objects.filter(mrn__startswith=f"MRN-{year}-").order_by('-id').first()
            if last_patient and last_patient.mrn:
                try:
                    last_seq = int(last_patient.mrn.split('-')[-1])
                    new_seq = last_seq + 1
                except (ValueError, IndexError):
                    new_seq = Patient.objects.count() + 1
            else:
                new_seq = Patient.objects.count() + 1
            self.mrn = f"MRN-{year}-{new_seq:05d}"
        super().save(*args, **kwargs)


class Guardian(TimeStampedModel):
    """Authorized family members or legal guardians."""
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='guardians')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='guarded_patients')
    name = models.CharField(max_length=150)
    relationship = models.CharField(max_length=50, help_text="Parent, Spouse, Sibling, Child, Legal Guardian")
    phone = models.CharField(max_length=30)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    is_primary = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.name} ({self.relationship} of {self.patient.full_name})"


class PatientDocument(TimeStampedModel):
    """Clinical attachments, previous records, and scans."""
    DOC_TYPES = [
        ('LAB_REPORT', 'Diagnostic Lab Report'),
        ('IMAGING', 'Radiology / X-Ray / CT Scan'),
        ('PRESCRIPTION', 'External Prescription'),
        ('DISCHARGE_SUMMARY', 'Hospital Discharge Summary'),
        ('INSURANCE_DOC', 'Insurance / ID Document'),
        ('REFERRAL', 'Doctor Referral Letter'),
        ('OTHER', 'General Clinical Document'),
    ]

    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='documents')
    title = models.CharField(max_length=200)
    document_type = models.CharField(max_length=30, choices=DOC_TYPES, default='OTHER')
    file = models.FileField(upload_to='patient_documents/')
    notes = models.TextField(blank=True)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} - {self.patient.mrn}"


class PatientTimelineEvent(TimeStampedModel):
    """Chronological clinical timeline for the patient's EMR record."""
    EVENT_TYPES = [
        ('REGISTRATION', 'Patient Registered'),
        ('APPOINTMENT', 'Appointment Scheduled'),
        ('CONSULTATION', 'Doctor Consultation'),
        ('ADMISSION', 'Admitted to Hospital'),
        ('VITAL_SIGNS', 'Vital Signs Logged'),
        ('LAB_TEST', 'Diagnostic Lab Test'),
        ('IMAGING', 'Radiology / Scan Procedure'),
        ('PRESCRIPTION', 'Prescription Issued'),
        ('MEDICATION', 'Medication Dispensed'),
        ('PROCEDURE', 'Clinical Procedure / Surgery'),
        ('DISCHARGE', 'Discharged from Hospital'),
        ('INVOICE', 'Invoice Generated'),
        ('PAYMENT', 'Payment Received'),
    ]

    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='timeline_events')
    event_type = models.CharField(max_length=30, choices=EVENT_TYPES)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    event_date = models.DateTimeField(default=datetime.datetime.now)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ['-event_date']

    def __str__(self):
        return f"[{self.event_date:%Y-%m-%d}] {self.patient.mrn} - {self.title}"
