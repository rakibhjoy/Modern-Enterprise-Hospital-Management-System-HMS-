import datetime
from django.db import models
from django.conf import settings
from core.models import TimeStampedModel
from patients.models import Patient
from prescriptions.models import Prescription


class MedicineCategory(TimeStampedModel):
    """Classification categories for pharmacy medicines."""
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        verbose_name_plural = 'Medicine Categories'
        ordering = ['name']

    def __str__(self):
        return self.name


class Supplier(TimeStampedModel):
    """Pharmaceutical suppliers and vendors."""
    name = models.CharField(max_length=200, unique=True)
    contact_person = models.CharField(max_length=150, blank=True)
    phone = models.CharField(max_length=30)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    tax_number = models.CharField(max_length=50, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class Medicine(TimeStampedModel):
    """Pharmaceutical inventory item with batch and expiry tracking."""
    DOSAGE_FORMS = [
        ('TABLET', 'Tablet'),
        ('CAPSULE', 'Capsule'),
        ('SYRUP', 'Syrup / Suspension'),
        ('INJECTION', 'Injection (Vial / Ampoule)'),
        ('OINTMENT', 'Ointment / Gel / Cream'),
        ('DROPS', 'Drops (Eye / Ear / Nasal)'),
        ('INHALER', 'Inhaler / Respules'),
        ('IV_INFUSION', 'IV Infusion / Fluid Bag'),
        ('POWDER', 'Oral Powder / Sachet'),
        ('SUPPOSITORY', 'Suppository'),
    ]

    name = models.CharField(max_length=200, help_text="Brand / Trade Name, e.g. Augmentin 625mg")
    generic_name = models.CharField(max_length=200, help_text="Generic composition, e.g. Amoxicillin + Clavulanic Acid")
    category = models.ForeignKey(MedicineCategory, on_delete=models.SET_NULL, null=True, related_name='medicines')
    dosage_form = models.CharField(max_length=30, choices=DOSAGE_FORMS, default='TABLET')
    strength = models.CharField(max_length=100, help_text="e.g. 500mg, 10mg/5ml")
    manufacturer = models.CharField(max_length=150, blank=True)
    supplier = models.ForeignKey(Supplier, on_delete=models.SET_NULL, null=True, blank=True, related_name='medicines')
    batch_number = models.CharField(max_length=50, help_text="Manufacturing batch lot number")
    expiry_date = models.DateField(db_index=True)
    
    # Financials & Stock
    purchase_price = models.DecimalField(max_digits=10, decimal_places=2, help_text="Cost price per unit")
    selling_price = models.DecimalField(max_digits=10, decimal_places=2, help_text="Retail dispensing price per unit")
    stock_quantity = models.IntegerField(default=0, help_text="Current available unit count")
    minimum_stock_level = models.PositiveIntegerField(default=20, help_text="Threshold for low-stock warning")
    
    # Storage & Dispensing
    shelf_location = models.CharField(max_length=50, blank=True, help_text="e.g. Rack B, Shelf 3")
    requires_prescription = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['name']
        indexes = [
            models.Index(fields=['name']),
            models.Index(fields=['generic_name']),
            models.Index(fields=['expiry_date']),
        ]

    def __str__(self):
        return f"{self.name} ({self.strength}) - Stock: {self.stock_quantity}"

    @property
    def is_expired(self):
        return self.expiry_date < datetime.date.today()

    @property
    def is_expiring_soon(self):
        today = datetime.date.today()
        # Expiring in next 60 days
        return not self.is_expired and self.expiry_date <= today + datetime.timedelta(days=60)

    @property
    def is_low_stock(self):
        return self.stock_quantity <= self.minimum_stock_level

    @property
    def stock_status_badge(self):
        if self.is_expired:
            return 'badge-danger', 'EXPIRED'
        if self.is_low_stock:
            return 'badge-warning', 'LOW STOCK'
        if self.is_expiring_soon:
            return 'badge-amber', 'EXPIRING SOON'
        return 'badge-success', 'IN STOCK'


class MedicineSale(TimeStampedModel):
    """Pharmacy point-of-sale and prescription dispensing header."""
    sale_number = models.CharField(max_length=30, unique=True, db_index=True)
    patient = models.ForeignKey(Patient, on_delete=models.SET_NULL, null=True, blank=True, related_name='pharmacy_purchases')
    prescription = models.ForeignKey(Prescription, on_delete=models.SET_NULL, null=True, blank=True, related_name='pharmacy_sales')
    customer_name = models.CharField(max_length=150, blank=True, help_text="Patient or walk-in customer name")
    sale_date = models.DateTimeField(default=datetime.datetime.now)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    net_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    payment_status = models.CharField(
        max_length=20,
        choices=[('PAID', 'Paid'), ('UNPAID', 'Unpaid / Pending Billing'), ('CANCELLED', 'Cancelled')],
        default='PAID'
    )
    dispensed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-sale_date']

    def __str__(self):
        return f"{self.sale_number} - {self.customer_name or 'Walk-in'} (${self.net_amount})"

    def save(self, *args, **kwargs):
        if not self.sale_number:
            year = datetime.datetime.now().year
            last_sale = MedicineSale.objects.filter(sale_number__startswith=f"PHARM-{year}-").order_by('-id').first()
            if last_sale and last_sale.sale_number:
                try:
                    last_seq = int(last_sale.sale_number.split('-')[-1])
                    new_seq = last_seq + 1
                except (ValueError, IndexError):
                    new_seq = MedicineSale.objects.count() + 1
            else:
                new_seq = MedicineSale.objects.count() + 1
            self.sale_number = f"PHARM-{year}-{new_seq:05d}"
        super().save(*args, **kwargs)


class MedicineSaleItem(TimeStampedModel):
    """Itemized medicine sale line."""
    sale = models.ForeignKey(MedicineSale, on_delete=models.CASCADE, related_name='items')
    medicine = models.ForeignKey(Medicine, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    total_price = models.DecimalField(max_digits=10, decimal_places=2)

    def save(self, *args, **kwargs):
        self.total_price = self.quantity * self.unit_price
        super().save(*args, **kwargs)
