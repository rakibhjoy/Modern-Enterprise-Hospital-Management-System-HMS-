from django.db import models
from django.conf import settings
from core.models import TimeStampedModel, Hospital


class Department(TimeStampedModel):
    """Clinical and administrative departments."""
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE, related_name='departments', null=True, blank=True)
    name = models.CharField(max_length=150, unique=True)
    code = models.CharField(max_length=20, unique=True, help_text="e.g. CARD, NEUR, PEDI, ER, ICU")
    description = models.TextField(blank=True)
    head_of_department = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='headed_departments'
    )
    floor = models.CharField(max_length=50, blank=True, help_text="e.g. 2nd Floor, Wing B")
    phone_extension = models.CharField(max_length=20, blank=True)
    is_clinical = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)
    icon = models.CharField(max_length=50, default='bi-building', help_text="Bootstrap Icon class name")

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.code})"

    @property
    def doctor_count(self):
        return self.doctors.filter(user__is_active=True).count()

    @property
    def bed_count(self):
        return Bed.objects.filter(ward__department=self).count()


class Room(TimeStampedModel):
    """Rooms within a department (Consultation rooms, OTs, Labs)."""
    ROOM_TYPES = [
        ('CONSULTATION', 'Doctor Consultation Room'),
        ('EXAMINATION', 'Clinical Examination Room'),
        ('OPERATION_THEATRE', 'Operation Theatre (OT)'),
        ('ICU', 'Intensive Care Unit'),
        ('RECOVERY', 'Recovery Room'),
        ('LABORATORY', 'Diagnostic Laboratory'),
        ('RADIOLOGY', 'Radiology / Imaging Suite'),
        ('PHARMACY', 'Pharmacy Room'),
        ('WARD_ROOM', 'Inpatient Ward Room'),
    ]

    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name='rooms')
    room_number = models.CharField(max_length=50)
    room_type = models.CharField(max_length=30, choices=ROOM_TYPES, default='CONSULTATION')
    capacity = models.PositiveIntegerField(default=1)
    floor = models.CharField(max_length=50, blank=True)
    is_available = models.BooleanField(default=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['department', 'room_number']
        unique_together = ['department', 'room_number']

    def __str__(self):
        return f"Room {self.room_number} - {self.get_room_type_display()} ({self.department.name})"


class Ward(TimeStampedModel):
    """Inpatient wards grouping beds."""
    WARD_TYPES = [
        ('GENERAL_MALE', 'General Male Ward'),
        ('GENERAL_FEMALE', 'General Female Ward'),
        ('ICU', 'Intensive Care Unit (ICU)'),
        ('CCU', 'Coronary Care Unit (CCU)'),
        ('NICU', 'Neonatal ICU (NICU)'),
        ('PEDIATRIC', 'Pediatric Ward'),
        ('MATERNITY', 'Maternity Ward'),
        ('SURGICAL', 'Post-Surgical Ward'),
        ('EMERGENCY', 'Emergency Observation'),
        ('ISOLATION', 'Isolation Ward'),
        ('PRIVATE', 'Private Suite Ward'),
    ]

    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name='wards')
    name = models.CharField(max_length=100)
    ward_type = models.CharField(max_length=30, choices=WARD_TYPES, default='GENERAL_MALE')
    floor = models.CharField(max_length=50, blank=True)
    capacity = models.PositiveIntegerField(default=10)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f"{self.name} - {self.get_ward_type_display()}"

    @property
    def total_beds(self):
        return self.beds.count()

    @property
    def available_beds_count(self):
        return self.beds.filter(status='AVAILABLE').count()

    @property
    def occupied_beds_count(self):
        return self.beds.filter(status='OCCUPIED').count()


class Bed(TimeStampedModel):
    """Individual hospital bed with live status and visual tracking."""
    class Status(models.TextChoices):
        AVAILABLE = 'AVAILABLE', 'Available'
        OCCUPIED = 'OCCUPIED', 'Occupied'
        RESERVED = 'RESERVED', 'Reserved'
        CLEANING = 'CLEANING', 'Cleaning'
        MAINTENANCE = 'MAINTENANCE', 'Under Maintenance'

    class BedType(models.TextChoices):
        STANDARD = 'STANDARD', 'Standard Manual Bed'
        SEMI_FOWLER = 'SEMI_FOWLER', 'Semi-Fowler Bed'
        ELECTRIC_ICU = 'ELECTRIC_ICU', 'Full Electric ICU Bed'
        PEDIATRIC = 'PEDIATRIC', 'Pediatric Crib'
        BASSINET = 'BASSINET', 'Newborn Bassinet'
        BARIATRIC = 'BARIATRIC', 'Bariatric Bed'

    ward = models.ForeignKey(Ward, on_delete=models.CASCADE, related_name='beds')
    room = models.ForeignKey(Room, on_delete=models.SET_NULL, null=True, blank=True, related_name='beds')
    bed_number = models.CharField(max_length=50, help_text="e.g. BED-101, ICU-04")
    bed_type = models.CharField(max_length=30, choices=BedType.choices, default=BedType.STANDARD)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.AVAILABLE, db_index=True)
    daily_rate = models.DecimalField(max_digits=10, decimal_places=2, default=50.00)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['ward', 'bed_number']
        unique_together = ['ward', 'bed_number']

    def __str__(self):
        return f"{self.bed_number} ({self.ward.name}) - {self.get_status_display()}"

    @property
    def status_badge_class(self):
        mapping = {
            'AVAILABLE': 'badge-success',
            'OCCUPIED': 'badge-danger',
            'RESERVED': 'badge-warning',
            'CLEANING': 'badge-info',
            'MAINTENANCE': 'badge-secondary',
        }
        return mapping.get(self.status, 'badge-light')
