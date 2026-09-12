from django import forms
from .models import StaffProfile, StaffAttendance, LeaveRequest, Designation


class StaffProfileForm(forms.ModelForm):
    """Staff employee profile form."""
    class Meta:
        model = StaffProfile
        fields = ['user', 'employee_id', 'designation', 'department', 'employment_type', 'date_of_joining', 'qualification', 'status', 'emergency_contact_name', 'emergency_contact_phone']
        widgets = {
            'user': forms.Select(attrs={'class': 'form-select'}),
            'employee_id': forms.TextInput(attrs={'class': 'form-control'}),
            'designation': forms.Select(attrs={'class': 'form-select'}),
            'department': forms.Select(attrs={'class': 'form-select'}),
            'employment_type': forms.Select(attrs={'class': 'form-select'}),
            'date_of_joining': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'qualification': forms.TextInput(attrs={'class': 'form-control'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'emergency_contact_name': forms.TextInput(attrs={'class': 'form-control'}),
            'emergency_contact_phone': forms.TextInput(attrs={'class': 'form-control'}),
        }


class StaffAttendanceForm(forms.ModelForm):
    """Daily staff attendance logging."""
    class Meta:
        model = StaffAttendance
        fields = ['staff', 'date', 'clock_in', 'clock_out', 'status', 'notes']
        widgets = {
            'staff': forms.Select(attrs={'class': 'form-select'}),
            'date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'clock_in': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'clock_out': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'notes': forms.TextInput(attrs={'class': 'form-control'}),
        }


class LeaveRequestForm(forms.ModelForm):
    """Staff leave application form."""
    class Meta:
        model = LeaveRequest
        fields = ['staff', 'leave_type', 'start_date', 'end_date', 'reason']
        widgets = {
            'staff': forms.Select(attrs={'class': 'form-select'}),
            'leave_type': forms.Select(attrs={'class': 'form-select'}),
            'start_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'end_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'reason': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }
