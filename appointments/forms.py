import datetime
from django import forms
from .models import Appointment
from patients.models import Patient
from doctors.models import DoctorProfile
from departments.models import Department


class AppointmentBookingForm(forms.ModelForm):
    """Clinical appointment booking form with slot conflict validation."""
    class Meta:
        model = Appointment
        fields = ['patient', 'doctor', 'department', 'appointment_date', 'appointment_time', 'appointment_type', 'priority', 'reason_for_visit']
        widgets = {
            'patient': forms.Select(attrs={'class': 'form-select'}),
            'doctor': forms.Select(attrs={'class': 'form-select'}),
            'department': forms.Select(attrs={'class': 'form-select'}),
            'appointment_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'appointment_time': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'appointment_type': forms.Select(attrs={'class': 'form-select'}),
            'priority': forms.Select(attrs={'class': 'form-select'}),
            'reason_for_visit': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Reason for consultation / symptoms'}),
        }
