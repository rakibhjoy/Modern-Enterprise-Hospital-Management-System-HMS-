from django import forms
from .models import DoctorProfile, DoctorSchedule


class DoctorProfileForm(forms.ModelForm):
    """Doctor professional profile form."""
    class Meta:
        model = DoctorProfile
        fields = [
            'department', 'specialization', 'sub_specialization', 'qualification',
            'license_number', 'experience_years', 'consultation_fee', 'followup_fee',
            'assigned_room', 'biography', 'is_available', 'is_on_duty'
        ]
        widgets = {
            'department': forms.Select(attrs={'class': 'form-select'}),
            'specialization': forms.Select(attrs={'class': 'form-select'}),
            'sub_specialization': forms.TextInput(attrs={'class': 'form-control'}),
            'qualification': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. MBBS, MD, FRCS'}),
            'license_number': forms.TextInput(attrs={'class': 'form-control'}),
            'experience_years': forms.NumberInput(attrs={'class': 'form-control'}),
            'consultation_fee': forms.NumberInput(attrs={'class': 'form-control'}),
            'followup_fee': forms.NumberInput(attrs={'class': 'form-control'}),
            'assigned_room': forms.Select(attrs={'class': 'form-select'}),
            'biography': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'is_available': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'is_on_duty': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class DoctorScheduleForm(forms.ModelForm):
    """Doctor slot schedule form."""
    class Meta:
        model = DoctorSchedule
        fields = ['day_of_week', 'start_time', 'end_time', 'slot_duration_minutes', 'max_patients', 'is_active']
        widgets = {
            'day_of_week': forms.Select(attrs={'class': 'form-select'}),
            'start_time': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'end_time': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'slot_duration_minutes': forms.NumberInput(attrs={'class': 'form-control'}),
            'max_patients': forms.NumberInput(attrs={'class': 'form-control'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
