import datetime
import uuid
from django.db import models
from core.models import TimeStampedModel
from patients.models import Patient
from doctors.models import DoctorProfile
from clinical.models import OPDConsultation


class Prescription(TimeStampedModel):
    """Doctor clinical prescription header."""
    prescription_number = models.CharField(max_length=30, unique=True, db_index=True)
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='prescriptions')
    doctor = models.ForeignKey(DoctorProfile, on_delete=models.CASCADE, related_name='prescriptions')
    consultation = models.ForeignKey(
        OPDConsultation,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='prescriptions'
    )
    prescription_date = models.DateField(default=datetime.date.today, db_index=True)
    diagnosis = models.CharField(max_length=255, blank=True)
    general_advice = models.TextField(blank=True, help_text="Dietary advice, rest, exercise instructions")
    follow_up_advice = models.CharField(max_length=200, blank=True, help_text="e.g. Follow up in 7 days with repeat fasting glucose")
    is_dispensed = models.BooleanField(default=False)
    verification_code = models.CharField(max_length=50, default=uuid.uuid4, editable=False)

    class Meta:
        ordering = ['-prescription_date', '-created_at']
        indexes = [
            models.Index(fields=['patient', 'prescription_date']),
            models.Index(fields=['doctor', 'prescription_date']),
        ]

    def __str__(self):
        return f"{self.prescription_number} - {self.patient.full_name} by Dr. {self.doctor.user.last_name}"

    def save(self, *args, **kwargs):
        if not self.prescription_number:
            year = datetime.datetime.now().year
            last_rx = Prescription.objects.filter(prescription_number__startswith=f"RX-{year}-").order_by('-id').first()
            if last_rx and last_rx.prescription_number:
                try:
                    last_seq = int(last_rx.prescription_number.split('-')[-1])
                    new_seq = last_seq + 1
                except (ValueError, IndexError):
                    new_seq = Prescription.objects.count() + 1
            else:
                new_seq = Prescription.objects.count() + 1
            self.prescription_number = f"RX-{year}-{new_seq:05d}"
        super().save(*args, **kwargs)


class PrescriptionItem(TimeStampedModel):
    """Itemized medication dosage in a prescription."""
    ROUTE_CHOICES = [
        ('ORAL', 'Oral (By mouth)'),
        ('IV', 'Intravenous (IV)'),
        ('IM', 'Intramuscular (IM)'),
        ('SC', 'Subcutaneous (SC)'),
        ('TOPICAL', 'Topical / External Application'),
        ('INHALATION', 'Inhalation / Nebulization'),
        ('EYE_DROPS', 'Ophthalmic / Eye Drops'),
        ('EAR_DROPS', 'Otic / Ear Drops'),
        ('NASAL_SPRAY', 'Nasal Spray'),
        ('SUBLINGUAL', 'Sublingual (Under tongue)'),
        ('RECTAL', 'Rectal Suppository'),
    ]

    FOOD_RELATION_CHOICES = [
        ('AFTER_MEAL', 'After Food / Meals'),
        ('BEFORE_MEAL', 'Before Food (30 mins prior)'),
        ('WITH_MEAL', 'With Meals / Food'),
        ('EMPTY_STOMACH', 'Empty Stomach'),
        ('BEDTIME', 'At Bedtime'),
        ('AS_DIRECTED', 'As Directed'),
    ]

    prescription = models.ForeignKey(Prescription, on_delete=models.CASCADE, related_name='items')
    medicine_name = models.CharField(max_length=200, help_text="e.g. Amoxicillin 500mg, Paracetamol 650mg")
    generic_name = models.CharField(max_length=200, blank=True)
    dosage = models.CharField(max_length=50, help_text="e.g. 500mg, 1 tablet, 10ml")
    frequency = models.CharField(max_length=100, help_text="e.g. 1-0-1 (Twice daily), 1-1-1 (Three times daily), Once daily")
    duration = models.CharField(max_length=50, help_text="e.g. 5 Days, 10 Days, 1 Month")
    route = models.CharField(max_length=20, choices=ROUTE_CHOICES, default='ORAL')
    food_relation = models.CharField(max_length=20, choices=FOOD_RELATION_CHOICES, default='AFTER_MEAL')
    quantity = models.PositiveIntegerField(default=10, help_text="Total units / tablets to dispense")
    instructions = models.CharField(max_length=255, blank=True, help_text="e.g. Drink plenty of water")

    class Meta:
        ordering = ['id']

    def __str__(self):
        return f"{self.medicine_name} - {self.dosage} ({self.frequency})"
