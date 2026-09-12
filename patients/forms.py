from django import forms
from .models import Patient, PatientDocument, Guardian


class PatientForm(forms.ModelForm):
    """Clinical patient registration and record editing form."""
    class Meta:
        model = Patient
        fields = [
            'first_name', 'last_name', 'gender', 'date_of_birth', 'marital_status',
            'blood_group', 'phone', 'email', 'address', 'city', 'national_id',
            'emergency_contact_name', 'emergency_contact_relation', 'emergency_contact_phone',
            'insurance_provider', 'insurance_policy_number',
            'known_allergies', 'chronic_conditions', 'surgical_history', 'family_medical_history',
            'photo', 'hospital',
        ]
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'First name', 'required': True}),
            'last_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Last name', 'required': True}),
            'gender': forms.Select(attrs={'class': 'form-select', 'required': True}),
            'date_of_birth': forms.DateInput(attrs={'class': 'form-control', 'type': 'date', 'required': True}),
            'marital_status': forms.Select(attrs={'class': 'form-select'}),
            'blood_group': forms.Select(attrs={'class': 'form-select'}),
            'phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Phone number', 'required': True}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Email address'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Street address'}),
            'city': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'City'}),
            'national_id': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'SSN or National ID'}),
            'emergency_contact_name': forms.TextInput(attrs={'class': 'form-control'}),
            'emergency_contact_relation': forms.TextInput(attrs={'class': 'form-control'}),
            'emergency_contact_phone': forms.TextInput(attrs={'class': 'form-control'}),
            'insurance_provider': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. BlueCross'}),
            'insurance_policy_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Policy ID'}),
            'known_allergies': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'e.g. Penicillin, Peanuts'}),
            'chronic_conditions': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'e.g. Hypertension, Type 2 Diabetes'}),
            'surgical_history': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'family_medical_history': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'photo': forms.FileInput(attrs={'class': 'form-control'}),
            'hospital': forms.Select(attrs={'class': 'form-select'}),
        }


class PatientDocumentForm(forms.ModelForm):
    """Clinical attachment upload form."""
    class Meta:
        model = PatientDocument
        fields = ['title', 'document_type', 'file', 'notes']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Document title'}),
            'document_type': forms.Select(attrs={'class': 'form-select'}),
            'file': forms.FileInput(attrs={'class': 'form-control'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Optional notes'}),
        }
