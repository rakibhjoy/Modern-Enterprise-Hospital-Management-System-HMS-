import datetime
from django.db import models
from django.conf import settings
from core.models import TimeStampedModel
from patients.models import Patient
from doctors.models import DoctorProfile
from departments.models import Bed
from appointments.models import Appointment


class VitalSigns(TimeStampedModel):
    """Clinical patient vital signs and biometric readings."""
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='vital_signs_records')
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    recorded_at = models.DateTimeField(default=datetime.datetime.now, db_index=True)
    
    # Blood Pressure
    systolic_bp = models.PositiveIntegerField(null=True, blank=True, help_text="Systolic (mmHg), e.g. 120")
    diastolic_bp = models.PositiveIntegerField(null=True, blank=True, help_text="Diastolic (mmHg), e.g. 80")
    
    # Pulse & Oxygen
    heart_rate = models.PositiveIntegerField(null=True, blank=True, help_text="Heart Rate (BPM), e.g. 72")
    oxygen_saturation = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, help_text="SpO2 (%), e.g. 98.5")
    
    # Temperature & Respiration
    temperature = models.DecimalField(max_digits=4, decimal_places=1, null=True, blank=True, help_text="Temperature (°C), e.g. 37.0")
    respiratory_rate = models.PositiveIntegerField(null=True, blank=True, help_text="Breaths per minute, e.g. 16")
    
    # Anthropometrics
    height_cm = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, help_text="Height (cm)")
    weight_kg = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, help_text="Weight (kg)")
    bmi = models.DecimalField(max_digits=4, decimal_places=1, null=True, blank=True, help_text="Body Mass Index")
    
    # Additional Clinical Markers
    blood_glucose = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True, help_text="Blood Glucose (mg/dL)")
    pain_scale = models.PositiveIntegerField(null=True, blank=True, help_text="Pain Scale (0-10)")
    clinical_notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-recorded_at']
        indexes = [
            models.Index(fields=['patient', 'recorded_at']),
        ]

    def __str__(self):
        return f"{self.patient.mrn} Vitals on {self.recorded_at:%Y-%m-%d %H:%M}"

    def save(self, *args, **kwargs):
        # Auto-compute BMI if height and weight are provided
        if self.height_cm and self.weight_kg and float(self.height_cm) > 0:
            height_m = float(self.height_cm) / 100.0
            self.bmi = round(float(self.weight_kg) / (height_m * height_m), 1)
        super().save(*args, **kwargs)

    @property
    def bp_display(self):
        if self.systolic_bp and self.diastolic_bp:
            return f"{self.systolic_bp}/{self.diastolic_bp} mmHg"
        return "N/A"

    @property
    def bp_status(self):
        if not self.systolic_bp or not self.diastolic_bp:
            return 'NORMAL'
        if self.systolic_bp >= 140 or self.diastolic_bp >= 90:
            return 'HIGH'
        if self.systolic_bp <= 90 or self.diastolic_bp <= 60:
            return 'LOW'
        return 'NORMAL'


class OPDConsultation(TimeStampedModel):
    """Doctor Outpatient (OPD) consultation record."""
    STATUS_CHOICES = [
        ('IN_PROGRESS', 'In Progress'),
        ('COMPLETED', 'Completed / Finalized'),
    ]

    consultation_number = models.CharField(max_length=30, unique=True, db_index=True)
    appointment = models.OneToOneField(
        Appointment,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='opd_consultation'
    )
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='opd_consultations')
    doctor = models.ForeignKey(DoctorProfile, on_delete=models.CASCADE, related_name='opd_consultations')
    vitals = models.ForeignKey(VitalSigns, on_delete=models.SET_NULL, null=True, blank=True)
    consultation_date = models.DateTimeField(default=datetime.datetime.now)
    
    # Clinical Documentation
    chief_complaint = models.TextField(help_text="Primary reason for seeking care")
    symptoms = models.TextField(blank=True, help_text="Detailed symptoms & onset")
    medical_history_notes = models.TextField(blank=True)
    physical_examination = models.TextField(blank=True, help_text="Systemic & physical findings")
    diagnosis_primary = models.CharField(max_length=255, help_text="Main diagnosis")
    icd10_code = models.CharField(max_length=20, blank=True, help_text="e.g. I10, E11.9, J06.9")
    secondary_diagnosis = models.TextField(blank=True)
    treatment_plan = models.TextField(blank=True, help_text="Clinical advice and management plan")
    doctor_notes = models.TextField(blank=True)
    follow_up_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='COMPLETED')

    class Meta:
        ordering = ['-consultation_date']
        indexes = [
            models.Index(fields=['patient', 'consultation_date']),
            models.Index(fields=['doctor', 'consultation_date']),
        ]

    def __str__(self):
        return f"{self.consultation_number} - {self.patient.full_name} ({self.consultation_date:%Y-%m-%d})"

    def save(self, *args, **kwargs):
        if not self.consultation_number:
            year = datetime.datetime.now().year
            last_c = OPDConsultation.objects.filter(consultation_number__startswith=f"OPD-{year}-").order_by('-id').first()
            if last_c and last_c.consultation_number:
                try:
                    last_seq = int(last_c.consultation_number.split('-')[-1])
                    new_seq = last_seq + 1
                except (ValueError, IndexError):
                    new_seq = OPDConsultation.objects.count() + 1
            else:
                new_seq = OPDConsultation.objects.count() + 1
            self.consultation_number = f"OPD-{year}-{new_seq:05d}"
        super().save(*args, **kwargs)


class InpatientAdmission(TimeStampedModel):
    """Inpatient (IPD) hospital admission, bed assignment, and clinical stay."""
    class AdmissionType(models.TextChoices):
        EMERGENCY = 'EMERGENCY', 'Emergency Admission'
        ELECTIVE = 'ELECTIVE', 'Elective / Planned Admission'
        SURGICAL = 'SURGICAL', 'Surgical / Operative'
        ICU = 'ICU', 'ICU / Critical Care'
        MATERNITY = 'MATERNITY', 'Labor & Delivery / Maternity'
        TRANSFER = 'TRANSFER', 'Inter-Hospital Transfer'

    class Status(models.TextChoices):
        ADMITTED = 'ADMITTED', 'Currently Admitted'
        STABLE = 'STABLE', 'Stable Inpatient'
        CRITICAL = 'CRITICAL', 'Critical Condition'
        RECOVERY = 'RECOVERY', 'Post-Op Recovery'
        TRANSFERRED = 'TRANSFERRED', 'Transferred to Other Facility'
        DISCHARGED = 'DISCHARGED', 'Discharged'

    class DischargeCondition(models.TextChoices):
        IMPROVED = 'IMPROVED', 'Improved / Satisfactory'
        CURED = 'CURED', 'Cured'
        STABLE = 'STABLE', 'Stable'
        AGAINST_ADVICE = 'AGAINST_ADVICE', 'Left Against Medical Advice (LAMA)'
        REFERRED = 'REFERRED', 'Referred to Specialty Center'
        DECEASED = 'DECEASED', 'Deceased'

    admission_number = models.CharField(max_length=30, unique=True, db_index=True)
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='inpatient_admissions')
    bed = models.ForeignKey(Bed, on_delete=models.CASCADE, related_name='admissions')
    doctor = models.ForeignKey(DoctorProfile, on_delete=models.CASCADE, related_name='inpatient_cases')
    admission_date = models.DateTimeField(default=datetime.datetime.now, db_index=True)
    discharge_date = models.DateTimeField(null=True, blank=True)
    admission_type = models.CharField(max_length=25, choices=AdmissionType.choices, default=AdmissionType.ELECTIVE)
    reason_for_admission = models.TextField()
    provisional_diagnosis = models.TextField(blank=True)
    final_diagnosis = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ADMITTED, db_index=True)
    daily_rounds_notes = models.TextField(blank=True)
    discharge_summary = models.TextField(blank=True)
    discharge_condition = models.CharField(max_length=25, choices=DischargeCondition.choices, blank=True)
    discharge_instructions = models.TextField(blank=True)
    admitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ['-admission_date']
        indexes = [
            models.Index(fields=['patient', 'status']),
            models.Index(fields=['admission_date']),
        ]

    def __str__(self):
        return f"{self.admission_number} - {self.patient.full_name} ({self.bed.bed_number}) - {self.get_status_display()}"

    def save(self, *args, **kwargs):
        if not self.admission_number:
            year = datetime.datetime.now().year
            last_adm = InpatientAdmission.objects.filter(admission_number__startswith=f"IPD-{year}-").order_by('-id').first()
            if last_adm and last_adm.admission_number:
                try:
                    last_seq = int(last_adm.admission_number.split('-')[-1])
                    new_seq = last_seq + 1
                except (ValueError, IndexError):
                    new_seq = InpatientAdmission.objects.count() + 1
            else:
                new_seq = InpatientAdmission.objects.count() + 1
            self.admission_number = f"IPD-{year}-{new_seq:05d}"
        super().save(*args, **kwargs)

    @property
    def badge_class(self):
        mapping = {
            'ADMITTED': 'badge-primary',
            'STABLE': 'badge-info',
            'CRITICAL': 'badge-danger',
            'RECOVERY': 'badge-warning',
            'TRANSFERRED': 'badge-secondary',
            'DISCHARGED': 'badge-success',
        }
        return mapping.get(self.status, 'badge-light')


class NursingNote(TimeStampedModel):
    """Daily nursing observation notes and patient monitoring updates."""
    admission = models.ForeignKey(InpatientAdmission, on_delete=models.CASCADE, related_name='nursing_notes')
    nurse = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    note_time = models.DateTimeField(default=datetime.datetime.now)
    patient_condition = models.CharField(
        max_length=30,
        choices=[
            ('STABLE', 'Stable'),
            ('OBSERVATION', 'Close Observation Needed'),
            ('IMPROVING', 'Improving'),
            ('CRITICAL', 'Critical / Unstable'),
        ],
        default='STABLE'
    )
    nursing_care_provided = models.TextField(help_text="Wound dressing, IV fluid change, catheter care, repositioning")
    general_notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-note_time']

    def __str__(self):
        return f"Nurse Note: {self.admission.patient.full_name} at {self.note_time:%Y-%m-%d %H:%M}"


class EmergencyTriage(TimeStampedModel):
    """Emergency department triage management with visual triage color coding."""
    class TriageLevel(models.TextChoices):
        RED = 'RED', 'Level 1: Red (Immediate / Resuscitation)'
        ORANGE = 'ORANGE', 'Level 2: Orange (Emergency < 15 mins)'
        YELLOW = 'YELLOW', 'Level 3: Yellow (Urgent < 30 mins)'
        GREEN = 'GREEN', 'Level 4: Green (Semi-Urgent < 60 mins)'
        BLUE = 'BLUE', 'Level 5: Blue (Non-Urgent < 120 mins)'

    class Status(models.TextChoices):
        TRIAGED = 'TRIAGED', 'Triaged'
        IN_TREATMENT = 'IN_TREATMENT', 'In Treatment'
        ADMITTED = 'ADMITTED', 'Admitted to Inpatient Ward'
        TRANSFERRED = 'TRANSFERRED', 'Transferred to Higher Center'
        DISCHARGED = 'DISCHARGED', 'Discharged'
        DECEASED = 'DECEASED', 'Deceased'

    triage_number = models.CharField(max_length=30, unique=True, db_index=True)
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='emergency_cases')
    triage_level = models.CharField(max_length=15, choices=TriageLevel.choices, default=TriageLevel.YELLOW)
    arrival_time = models.DateTimeField(default=datetime.datetime.now)
    chief_complaint = models.TextField()
    rapid_vitals_summary = models.CharField(max_length=255, blank=True, help_text="e.g. BP: 140/90, Pulse: 110, SpO2: 92%")
    triage_officer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    assigned_doctor = models.ForeignKey(DoctorProfile, on_delete=models.SET_NULL, null=True, blank=True, related_name='emergency_patients')
    assigned_bed = models.ForeignKey(Bed, on_delete=models.SET_NULL, null=True, blank=True)
    initial_intervention = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.TRIAGED)
    disposition_notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-arrival_time']

    def __str__(self):
        return f"{self.triage_number} - [{self.get_triage_level_display()}] {self.patient.full_name}"

    def save(self, *args, **kwargs):
        if not self.triage_number:
            year = datetime.datetime.now().year
            last_er = EmergencyTriage.objects.filter(triage_number__startswith=f"ER-{year}-").order_by('-id').first()
            if last_er and last_er.triage_number:
                try:
                    last_seq = int(last_er.triage_number.split('-')[-1])
                    new_seq = last_seq + 1
                except (ValueError, IndexError):
                    new_seq = EmergencyTriage.objects.count() + 1
            else:
                new_seq = EmergencyTriage.objects.count() + 1
            self.triage_number = f"ER-{year}-{new_seq:05d}"
        super().save(*args, **kwargs)

    @property
    def badge_class(self):
        mapping = {
            'RED': 'triage-red',
            'ORANGE': 'triage-orange',
            'YELLOW': 'triage-yellow',
            'GREEN': 'triage-green',
            'BLUE': 'triage-blue',
        }
        return mapping.get(self.triage_level, 'triage-yellow')


class MedicalCertificate(TimeStampedModel):
    """Formal medical leave and fitness certificates."""
    certificate_number = models.CharField(max_length=30, unique=True)
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='medical_certificates')
    doctor = models.ForeignKey(DoctorProfile, on_delete=models.CASCADE)
    issue_date = models.DateField(default=datetime.date.today)
    start_date = models.DateField()
    end_date = models.DateField()
    diagnosis = models.CharField(max_length=255)
    recommendations = models.TextField(help_text="e.g. Recommended complete bed rest for 7 days.")
    is_fit_for_work = models.BooleanField(default=False)

    class Meta:
        ordering = ['-issue_date']

    def __str__(self):
        return f"{self.certificate_number} - {self.patient.full_name}"

    def save(self, *args, **kwargs):
        if not self.certificate_number:
            year = datetime.datetime.now().year
            last_mc = MedicalCertificate.objects.filter(certificate_number__startswith=f"MC-{year}-").order_by('-id').first()
            if last_mc and last_mc.certificate_number:
                try:
                    last_seq = int(last_mc.certificate_number.split('-')[-1])
                    new_seq = last_seq + 1
                except (ValueError, IndexError):
                    new_seq = MedicalCertificate.objects.count() + 1
            else:
                new_seq = MedicalCertificate.objects.count() + 1
            self.certificate_number = f"MC-{year}-{new_seq:05d}"
        super().save(*args, **kwargs)
