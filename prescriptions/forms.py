from django import forms
from .models import Prescription, PrescriptionItem


class PrescriptionForm(forms.ModelForm):
    """Clinical prescription header form."""
    class Meta:
        model = Prescription
        fields = ['patient', 'doctor', 'consultation', 'prescription_date', 'diagnosis', 'general_advice', 'follow_up_advice']
        widgets = {
            'patient': forms.Select(attrs={'class': 'form-select'}),
            'doctor': forms.Select(attrs={'class': 'form-select'}),
            'consultation': forms.Select(attrs={'class': 'form-select'}),
            'prescription_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'diagnosis': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Clinical diagnosis'}),
            'general_advice': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Dietary precautions, rest, lifestyle'}),
            'follow_up_advice': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Return in 7 days for review'}),
        }


class PrescriptionItemForm(forms.ModelForm):
    """Prescription item form."""
    class Meta:
        model = PrescriptionItem
        fields = ['medicine_name', 'dosage', 'frequency', 'duration', 'route', 'food_relation', 'quantity', 'instructions']
        widgets = {
            'medicine_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Augmentin 625mg'}),
            'dosage': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 1 Tablet'}),
            'frequency': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 1-0-1 (Twice daily)'}),
            'duration': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 5 Days'}),
            'route': forms.Select(attrs={'class': 'form-select'}),
            'food_relation': forms.Select(attrs={'class': 'form-select'}),
            'quantity': forms.NumberInput(attrs={'class': 'form-control'}),
            'instructions': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Drink plenty of water'}),
        }
