from django import forms
from .models import Medicine, MedicineCategory, Supplier, MedicineSale


class MedicineForm(forms.ModelForm):
    """Pharmaceutical inventory item form."""
    class Meta:
        model = Medicine
        fields = [
            'name', 'generic_name', 'category', 'dosage_form', 'strength',
            'manufacturer', 'supplier', 'batch_number', 'expiry_date',
            'purchase_price', 'selling_price', 'stock_quantity', 'minimum_stock_level',
            'shelf_location', 'requires_prescription', 'is_active'
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Augmentin 625mg', 'required': True}),
            'generic_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Amoxicillin + Clavulanic Acid', 'required': True}),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'dosage_form': forms.Select(attrs={'class': 'form-select'}),
            'strength': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 625mg'}),
            'manufacturer': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Pharma Manufacturer'}),
            'supplier': forms.Select(attrs={'class': 'form-select'}),
            'batch_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Batch Lot #', 'required': True}),
            'expiry_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date', 'required': True}),
            'purchase_price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'selling_price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'stock_quantity': forms.NumberInput(attrs={'class': 'form-control'}),
            'minimum_stock_level': forms.NumberInput(attrs={'class': 'form-control'}),
            'shelf_location': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Rack / Shelf location'}),
            'requires_prescription': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class MedicineDispenseForm(forms.ModelForm):
    """Pharmacy POS prescription dispensing form."""
    class Meta:
        model = MedicineSale
        fields = ['patient', 'prescription', 'customer_name', 'payment_status', 'notes']
        widgets = {
            'patient': forms.Select(attrs={'class': 'form-select'}),
            'prescription': forms.Select(attrs={'class': 'form-select'}),
            'customer_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Customer / Walk-in name'}),
            'payment_status': forms.Select(attrs={'class': 'form-select'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }
