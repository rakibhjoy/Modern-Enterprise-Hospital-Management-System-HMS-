import datetime
from django import forms
from .models import VitalSigns, OPDConsultation, InpatientAdmission, EmergencyTriage, MedicalCertificate, NursingNote
from departments.models import Bed


class VitalSignsForm(forms.ModelForm):
    """Vital signs recording form."""
    class Meta:
        model = VitalSigns
        fields = [
            'patient', 'systolic_bp', 'diastolic_bp', 'heart_rate', 'oxygen_saturation',
            'temperature', 'respiratory_rate', 'height_cm', 'weight_kg', 'blood_glucose',
            'pain_scale', 'clinical_notes'
        ]
        widgets = {
            'patient': forms.Select(attrs={'class': 'form-select'}),
            'systolic_bp': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 120'}),
            'diastolic_bp': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 80'}),
            'heart_rate': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 72'}),
            'oxygen_saturation': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.1', 'placeholder': 'e.g. 98.5'}),
            'temperature': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.1', 'placeholder': 'e.g. 37.0'}),
            'respiratory_rate': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 16'}),
            'height_cm': forms.NumberInput(attrs={'class': 'form-control', 'id': 'id_height_cm', 'step': '0.1', 'placeholder': 'cm'}),
            'weight_kg': forms.NumberInput(attrs={'class': 'form-control', 'id': 'id_weight_kg', 'step': '0.1', 'placeholder': 'kg'}),
            'blood_glucose': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.1', 'placeholder': 'mg/dL'}),
            'pain_scale': forms.NumberInput(attrs={'class': 'form-control', 'min': '0', 'max': '10', 'placeholder': '0-10'}),
            'clinical_notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }


class OPDConsultationForm(forms.ModelForm):
    """Doctor Outpatient clinical consultation record."""
    class Meta:
        model = OPDConsultation
        fields = [
            'patient', 'doctor', 'appointment', 'chief_complaint', 'symptoms',
            'medical_history_notes', 'physical_examination', 'diagnosis_primary',
            'icd10_code', 'secondary_diagnosis', 'treatment_plan', 'doctor_notes',
            'follow_up_date'
        ]
        widgets = {
            'patient': forms.Select(attrs={'class': 'form-select'}),
            'doctor': forms.Select(attrs={'class': 'form-select'}),
            'appointment': forms.Select(attrs={'class': 'form-select'}),
            'chief_complaint': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Primary reason for visit', 'required': True}),
            'symptoms': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Reported clinical symptoms'}),
            'medical_history_notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'physical_examination': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Systemic examination findings'}),
            'diagnosis_primary': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Main clinical diagnosis', 'required': True}),
            'icd10_code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. I10 (Hypertension)'}),
            'secondary_diagnosis': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'treatment_plan': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Clinical management, diet, lifestyle, therapy'}),
            'doctor_notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'follow_up_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        }


class InpatientAdmissionForm(forms.ModelForm):
    """Inpatient bed admission form."""
    class Meta:
        model = InpatientAdmission
        fields = ['patient', 'bed', 'doctor', 'admission_type', 'reason_for_admission', 'provisional_diagnosis', 'daily_rounds_notes']
        widgets = {
            'patient': forms.Select(attrs={'class': 'form-select'}),
            'bed': forms.Select(attrs={'class': 'form-select'}),
            'doctor': forms.Select(attrs={'class': 'form-select'}),
            'admission_type': forms.Select(attrs={'class': 'form-select'}),
            'reason_for_admission': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'provisional_diagnosis': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'daily_rounds_notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Show available beds primarily
        self.fields['bed'].queryset = Bed.objects.filter(status=Bed.Status.AVAILABLE)


class DischargeForm(forms.ModelForm):
    """Inpatient formal hospital discharge form."""
    class Meta:
        model = InpatientAdmission
        fields = ['final_diagnosis', 'discharge_summary', 'discharge_condition', 'discharge_instructions']
        widgets = {
            'final_diagnosis': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'required': True}),
            'discharge_summary': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'required': True}),
            'discharge_condition': forms.Select(attrs={'class': 'form-select', 'required': True}),
            'discharge_instructions': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Medications on discharge, home care, follow-up instructions'}),
        }


class EmergencyTriageForm(forms.ModelForm):
    """Emergency department rapid intake form."""
    class Meta:
        model = EmergencyTriage
        fields = ['patient', 'triage_level', 'chief_complaint', 'rapid_vitals_summary', 'assigned_doctor', 'assigned_bed', 'initial_intervention']
        widgets = {
            'patient': forms.Select(attrs={'class': 'form-select'}),
            'triage_level': forms.Select(attrs={'class': 'form-select'}),
            'chief_complaint': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'required': True}),
            'rapid_vitals_summary': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. BP: 150/95, HR: 115, SpO2: 91%'}),
            'assigned_doctor': forms.Select(attrs={'class': 'form-select'}),
            'assigned_bed': forms.Select(attrs={'class': 'form-select'}),
            'initial_intervention': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Oxygen, IV line, ECG, analgesia'}),
        }


class MedicalCertificateForm(forms.ModelForm):
    """Medical certificate issuing form."""
    class Meta:
        model = MedicalCertificate
        fields = ['patient', 'doctor', 'start_date', 'end_date', 'diagnosis', 'recommendations', 'is_fit_for_work']
        widgets = {
            'patient': forms.Select(attrs={'class': 'form-select'}),
            'doctor': forms.Select(attrs={'class': 'form-select'}),
            'start_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'end_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'diagnosis': forms.TextInput(attrs={'class': 'form-control'}),
            'recommendations': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'is_fit_for_work': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
