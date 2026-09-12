import datetime
from django.db import models
from django.conf import settings
from core.models import TimeStampedModel
from patients.models import Patient
from doctors.models import DoctorProfile
from clinical.models import OPDConsultation


class LabTestCategory(TimeStampedModel):
    """Laboratory & diagnostic specialty categories."""
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=20, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        verbose_name_plural = 'Lab Test Categories'
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.code})"


class LabTest(TimeStampedModel):
    """Diagnostic laboratory test catalog with standard ranges and units."""
    SAMPLE_TYPES = [
        ('WHOLE_BLOOD', 'Whole Blood (EDTA / Heparin)'),
        ('SERUM', 'Blood Serum'),
        ('PLASMA', 'Blood Plasma'),
        ('URINE', 'Midstream Urine'),
        ('STOOL', 'Stool Sample'),
        ('SPUTUM', 'Sputum'),
        ('SWAB', 'Throat / Nasal Swab'),
        ('CSF', 'Cerebrospinal Fluid (CSF)'),
        ('BIOPSY', 'Tissue Biopsy'),
        ('OTHER', 'Other Specimen'),
    ]

    category = models.ForeignKey(LabTestCategory, on_delete=models.CASCADE, related_name='tests')
    name = models.CharField(max_length=200, help_text="e.g. Complete Blood Count (CBC)")
    code = models.CharField(max_length=30, unique=True, help_text="e.g. LAB-CBC, LAB-LIPID")
    sample_type = models.CharField(max_length=30, choices=SAMPLE_TYPES, default='SERUM')
    reference_range = models.CharField(max_length=150, help_text="e.g. 70 - 99 mg/dL, 4.5 - 11.0 x10^3/uL")
    unit = models.CharField(max_length=50, blank=True, help_text="e.g. mg/dL, g/dL, %")
    price = models.DecimalField(max_digits=10, decimal_places=2, default=25.00)
    processing_time_hours = models.PositiveIntegerField(default=4, help_text="Expected turnaround in hours")
    instructions = models.TextField(blank=True, help_text="e.g. 10-12 hours fasting required")
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f"{self.name} [{self.code}] (${self.price})"


class LabOrder(TimeStampedModel):
    """Clinical laboratory test requisition order."""
    class Status(models.TextChoices):
        REQUESTED = 'REQUESTED', 'Requested / Pending Sample'
        SAMPLE_COLLECTED = 'SAMPLE_COLLECTED', 'Sample Collected'
        IN_PROCESSING = 'IN_PROCESSING', 'In Processing'
        COMPLETED = 'COMPLETED', 'Completed & Verified'
        CANCELLED = 'CANCELLED', 'Cancelled'

    order_number = models.CharField(max_length=30, unique=True, db_index=True)
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='lab_orders')
    doctor = models.ForeignKey(DoctorProfile, on_delete=models.CASCADE, related_name='requested_lab_orders')
    consultation = models.ForeignKey(
        OPDConsultation,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='lab_orders'
    )
    order_date = models.DateTimeField(default=datetime.datetime.now, db_index=True)
    clinical_notes = models.TextField(blank=True, help_text="Relevant clinical indications")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.REQUESTED, db_index=True)
    total_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    is_paid = models.BooleanField(default=False)

    class Meta:
        ordering = ['-order_date']

    def __str__(self):
        return f"{self.order_number} - {self.patient.full_name} ({self.get_status_display()})"

    def save(self, *args, **kwargs):
        if not self.order_number:
            year = datetime.datetime.now().year
            last_order = LabOrder.objects.filter(order_number__startswith=f"LAB-{year}-").order_by('-id').first()
            if last_order and last_order.order_number:
                try:
                    last_seq = int(last_order.order_number.split('-')[-1])
                    new_seq = last_seq + 1
                except (ValueError, IndexError):
                    new_seq = LabOrder.objects.count() + 1
            else:
                new_seq = LabOrder.objects.count() + 1
            self.order_number = f"LAB-{year}-{new_seq:05d}"
        super().save(*args, **kwargs)

    @property
    def badge_class(self):
        mapping = {
            'REQUESTED': 'badge-warning',
            'SAMPLE_COLLECTED': 'badge-info',
            'IN_PROCESSING': 'badge-primary',
            'COMPLETED': 'badge-success',
            'CANCELLED': 'badge-danger',
        }
        return mapping.get(self.status, 'badge-light')


class LabOrderItem(TimeStampedModel):
    """Specific test item within a lab order."""
    order = models.ForeignKey(LabOrder, on_delete=models.CASCADE, related_name='items')
    test = models.ForeignKey(LabTest, on_delete=models.CASCADE)
    price = models.DecimalField(max_digits=10, decimal_places=2)

    def save(self, *args, **kwargs):
        if not self.price and self.test:
            self.price = self.test.price
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.order.order_number} - {self.test.name}"


class LabResult(TimeStampedModel):
    """Laboratory test findings with reference range verification."""
    class Flag(models.TextChoices):
        NORMAL = 'NORMAL', 'Normal'
        LOW = 'LOW', 'Low'
        HIGH = 'HIGH', 'High'
        CRITICAL = 'CRITICAL', 'Critical Alert'
        POSITIVE = 'POSITIVE', 'Positive'
        NEGATIVE = 'NEGATIVE', 'Negative'
        ABNORMAL = 'ABNORMAL', 'Abnormal'

    order_item = models.OneToOneField(LabOrderItem, on_delete=models.CASCADE, related_name='result')
    result_value = models.CharField(max_length=200, help_text="Measured finding")
    reference_range = models.CharField(max_length=150, blank=True)
    unit = models.CharField(max_length=50, blank=True)
    flag = models.CharField(max_length=20, choices=Flag.choices, default=Flag.NORMAL)
    remarks = models.TextField(blank=True, help_text="Pathologist / Technician interpretation")
    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='performed_lab_results'
    )
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='verified_lab_results'
    )
    completed_at = models.DateTimeField(default=datetime.datetime.now)

    class Meta:
        ordering = ['-completed_at']

    def __str__(self):
        return f"Result: {self.order_item.test.name} = {self.result_value} {self.unit} ({self.flag})"

    @property
    def flag_badge(self):
        mapping = {
            'NORMAL': 'badge-success',
            'LOW': 'badge-info',
            'HIGH': 'badge-warning',
            'CRITICAL': 'badge-danger',
            'POSITIVE': 'badge-danger',
            'NEGATIVE': 'badge-success',
            'ABNORMAL': 'badge-warning',
        }
        return mapping.get(self.flag, 'badge-light')


class RadiologyOrder(TimeStampedModel):
    """Medical imaging & radiology examination order."""
    SCAN_TYPES = [
        ('X_RAY', 'Digital X-Ray'),
        ('CT_SCAN', 'Computed Tomography (CT Scan)'),
        ('MRI', 'Magnetic Resonance Imaging (MRI)'),
        ('ULTRASOUND', 'Ultrasound / Sonogram'),
        ('ECG', 'Electrocardiogram (ECG)'),
        ('ECHO', 'Echocardiogram (2D Echo)'),
        ('MAMMOGRAPHY', 'Mammography'),
        ('DEXA', 'Bone Mineral Density (DEXA)'),
    ]

    order_number = models.CharField(max_length=30, unique=True, db_index=True)
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='radiology_orders')
    doctor = models.ForeignKey(DoctorProfile, on_delete=models.CASCADE, related_name='requested_radiology_orders')
    scan_type = models.CharField(max_length=30, choices=SCAN_TYPES, default='X_RAY')
    body_part = models.CharField(max_length=150, help_text="e.g. Chest PA, Brain, Lumbar Spine, Abdomen")
    clinical_indication = models.TextField()
    order_date = models.DateTimeField(default=datetime.datetime.now)
    image_file = models.FileField(upload_to='radiology_scans/', null=True, blank=True)
    findings = models.TextField(blank=True, help_text="Radiologist descriptive observations")
    impression = models.TextField(blank=True, help_text="Diagnostic summary / Conclusion")
    radiologist = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reported_scans'
    )
    status = models.CharField(
        max_length=20,
        choices=[
            ('REQUESTED', 'Requested'),
            ('PERFORMED', 'Scan Performed'),
            ('VERIFIED', 'Report Verified'),
            ('CANCELLED', 'Cancelled'),
        ],
        default='REQUESTED'
    )
    cost = models.DecimalField(max_digits=10, decimal_places=2, default=50.00)

    class Meta:
        ordering = ['-order_date']

    def __str__(self):
        return f"{self.order_number} - {self.get_scan_type_display()} ({self.patient.full_name})"

    def save(self, *args, **kwargs):
        if not self.order_number:
            year = datetime.datetime.now().year
            last_rad = RadiologyOrder.objects.filter(order_number__startswith=f"RAD-{year}-").order_by('-id').first()
            if last_rad and last_rad.order_number:
                try:
                    last_seq = int(last_rad.order_number.split('-')[-1])
                    new_seq = last_seq + 1
                except (ValueError, IndexError):
                    new_seq = RadiologyOrder.objects.count() + 1
            else:
                new_seq = RadiologyOrder.objects.count() + 1
            self.order_number = f"RAD-{year}-{new_seq:05d}"
        super().save(*args, **kwargs)
