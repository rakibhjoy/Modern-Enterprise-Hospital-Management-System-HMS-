import datetime
from django.db import models
from django.conf import settings
from core.models import TimeStampedModel
from patients.models import Patient


class InsuranceProvider(TimeStampedModel):
    """Health insurance companies and HMOs."""
    name = models.CharField(max_length=200, unique=True)
    code = models.CharField(max_length=30, unique=True, help_text="e.g. BCBS, AETNA, CIGNA, UHC")
    contact_person = models.CharField(max_length=150, blank=True)
    phone = models.CharField(max_length=30)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.code})"


class InsurancePolicy(TimeStampedModel):
    """Patient individual or corporate health insurance policy."""
    provider = models.ForeignKey(InsuranceProvider, on_delete=models.CASCADE, related_name='policies')
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='insurance_policies')
    policy_number = models.CharField(max_length=100, help_text="Member / Policy ID")
    group_number = models.CharField(max_length=100, blank=True)
    coverage_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=80.00, help_text="e.g. 80.00 for 80%")
    max_coverage_limit = models.DecimalField(max_digits=12, decimal_places=2, default=50000.00)
    co_pay_amount = models.DecimalField(max_digits=10, decimal_places=2, default=20.00)
    valid_from = models.DateField()
    valid_until = models.DateField()
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['-valid_until']
        unique_together = ['provider', 'policy_number']

    def __str__(self):
        return f"{self.provider.name} - {self.policy_number} ({self.patient.full_name})"


class Invoice(TimeStampedModel):
    """Master patient hospital invoice aggregating clinical charges."""
    class Status(models.TextChoices):
        DRAFT = 'DRAFT', 'Draft'
        ISSUED = 'ISSUED', 'Issued / Unpaid'
        PARTIALLY_PAID = 'PARTIALLY_PAID', 'Partially Paid'
        PAID = 'PAID', 'Fully Paid'
        OVERDUE = 'OVERDUE', 'Overdue'
        CANCELLED = 'CANCELLED', 'Cancelled'
        REFUNDED = 'REFUNDED', 'Refunded'

    invoice_number = models.CharField(max_length=30, unique=True, db_index=True)
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='invoices')
    invoice_date = models.DateField(default=datetime.date.today, db_index=True)
    due_date = models.DateField(default=datetime.date.today)
    
    # Financial breakdown
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    tax_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0.00)
    tax_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    
    # Insurance & Payments
    insurance_covered_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    patient_payable = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    paid_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    balance_due = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ISSUED, db_index=True)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ['-invoice_date', '-created_at']
        indexes = [
            models.Index(fields=['patient', 'status']),
            models.Index(fields=['invoice_date']),
        ]

    def __str__(self):
        return f"{self.invoice_number} - {self.patient.full_name} (${self.total_amount})"

    def save(self, *args, **kwargs):
        if not self.invoice_number:
            year = datetime.datetime.now().year
            last_inv = Invoice.objects.filter(invoice_number__startswith=f"INV-{year}-").order_by('-id').first()
            if last_inv and last_inv.invoice_number:
                try:
                    last_seq = int(last_inv.invoice_number.split('-')[-1])
                    new_seq = last_seq + 1
                except (ValueError, IndexError):
                    new_seq = Invoice.objects.count() + 1
            else:
                new_seq = Invoice.objects.count() + 1
            self.invoice_number = f"INV-{year}-{new_seq:05d}"

        # Calculate patient payable and balance due
        self.patient_payable = max(self.total_amount - self.insurance_covered_amount, 0)
        self.balance_due = max(self.patient_payable - self.paid_amount, 0)
        
        if self.balance_due == 0 and self.paid_amount > 0:
            self.status = self.Status.PAID
        elif self.paid_amount > 0 and self.balance_due > 0:
            self.status = self.Status.PARTIALLY_PAID

        super().save(*args, **kwargs)

    @property
    def badge_class(self):
        mapping = {
            'DRAFT': 'badge-secondary',
            'ISSUED': 'badge-warning',
            'PARTIALLY_PAID': 'badge-info',
            'PAID': 'badge-success',
            'OVERDUE': 'badge-danger',
            'CANCELLED': 'badge-secondary',
            'REFUNDED': 'badge-indigo',
        }
        return mapping.get(self.status, 'badge-light')


class InvoiceItem(TimeStampedModel):
    """Line items on a hospital invoice."""
    ITEM_TYPES = [
        ('CONSULTATION', 'Doctor Consultation Fee'),
        ('BED_STAY', 'Inpatient Ward / Bed Stay'),
        ('LAB_TEST', 'Diagnostic Laboratory Test'),
        ('RADIOLOGY', 'Radiology / Scan Procedure'),
        ('PHARMACY', 'Pharmacy Dispensed Medication'),
        ('PROCEDURE', 'Clinical Procedure / Surgery'),
        ('NURSING', 'Nursing & Care Charges'),
        ('EMERGENCY', 'Emergency Triage & Care'),
        ('OTHER', 'General Hospital Service'),
    ]

    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name='items')
    item_type = models.CharField(max_length=30, choices=ITEM_TYPES, default='CONSULTATION')
    description = models.CharField(max_length=255)
    quantity = models.DecimalField(max_digits=8, decimal_places=2, default=1.00)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    total_price = models.DecimalField(max_digits=12, decimal_places=2)

    def save(self, *args, **kwargs):
        self.total_price = self.quantity * self.unit_price
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.description} (${self.total_price})"


class Payment(TimeStampedModel):
    """Payment transaction against an invoice."""
    PAYMENT_METHODS = [
        ('CASH', 'Cash'),
        ('CREDIT_CARD', 'Credit Card'),
        ('DEBIT_CARD', 'Debit Card'),
        ('BANK_TRANSFER', 'Bank Wire / ACH'),
        ('MOBILE_MONEY', 'Mobile Payment (Apple Pay / Google Pay)'),
        ('INSURANCE_DIRECT', 'Insurance Direct Settlement'),
        ('CHEQUE', 'Cheque'),
    ]

    payment_number = models.CharField(max_length=30, unique=True, db_index=True)
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name='payments')
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='payments')
    payment_date = models.DateTimeField(default=datetime.datetime.now, db_index=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    payment_method = models.CharField(max_length=30, choices=PAYMENT_METHODS, default='CASH')
    transaction_reference = models.CharField(max_length=100, blank=True, help_text="Card transaction ID, Check #, Receipt Ref")
    received_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-payment_date']

    def __str__(self):
        return f"{self.payment_number} - ${self.amount} ({self.get_payment_method_display()})"

    def save(self, *args, **kwargs):
        if not self.payment_number:
            year = datetime.datetime.now().year
            last_pay = Payment.objects.filter(payment_number__startswith=f"PAY-{year}-").order_by('-id').first()
            if last_pay and last_pay.payment_number:
                try:
                    last_seq = int(last_pay.payment_number.split('-')[-1])
                    new_seq = last_seq + 1
                except (ValueError, IndexError):
                    new_seq = Payment.objects.count() + 1
            else:
                new_seq = Payment.objects.count() + 1
            self.payment_number = f"PAY-{year}-{new_seq:05d}"
        super().save(*args, **kwargs)


class InsuranceClaim(TimeStampedModel):
    """Insurance claim filed for hospital invoice reimbursement."""
    class ClaimStatus(models.TextChoices):
        SUBMITTED = 'SUBMITTED', 'Submitted'
        UNDER_REVIEW = 'UNDER_REVIEW', 'Under Review'
        APPROVED = 'APPROVED', 'Approved'
        PARTIALLY_APPROVED = 'PARTIALLY_APPROVED', 'Partially Approved'
        REJECTED = 'REJECTED', 'Rejected'
        SETTLED = 'SETTLED', 'Settled & Paid'

    claim_number = models.CharField(max_length=30, unique=True, db_index=True)
    invoice = models.OneToOneField(Invoice, on_delete=models.CASCADE, related_name='insurance_claim')
    policy = models.ForeignKey(InsurancePolicy, on_delete=models.CASCADE, related_name='claims')
    claimed_amount = models.DecimalField(max_digits=12, decimal_places=2)
    approved_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    rejected_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    status = models.CharField(max_length=25, choices=ClaimStatus.choices, default=ClaimStatus.SUBMITTED)
    submitted_at = models.DateTimeField(default=datetime.datetime.now)
    adjudicated_at = models.DateTimeField(null=True, blank=True)
    remarks = models.TextField(blank=True)

    class Meta:
        ordering = ['-submitted_at']

    def __str__(self):
        return f"{self.claim_number} - {self.policy.provider.name} (${self.claimed_amount})"

    def save(self, *args, **kwargs):
        if not self.claim_number:
            year = datetime.datetime.now().year
            last_clm = InsuranceClaim.objects.filter(claim_number__startswith=f"CLM-{year}-").order_by('-id').first()
            if last_clm and last_clm.claim_number:
                try:
                    last_seq = int(last_clm.claim_number.split('-')[-1])
                    new_seq = last_seq + 1
                except (ValueError, IndexError):
                    new_seq = InsuranceClaim.objects.count() + 1
            else:
                new_seq = InsuranceClaim.objects.count() + 1
            self.claim_number = f"CLM-{year}-{new_seq:05d}"
        super().save(*args, **kwargs)
