from django import forms
from .models import LabOrder, LabOrderItem, LabResult, RadiologyOrder, LabTest


class LabOrderForm(forms.ModelForm):
    """Diagnostic laboratory requisition order form."""
    class Meta:
        model = LabOrder
        fields = ['patient', 'doctor', 'consultation', 'clinical_notes']
        widgets = {
            'patient': forms.Select(attrs={'class': 'form-select'}),
            'doctor': forms.Select(attrs={'class': 'form-select'}),
            'consultation': forms.Select(attrs={'class': 'form-select'}),
            'clinical_notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Clinical indications / suspect diagnosis'}),
        }


class LabResultForm(forms.ModelForm):
    """Laboratory test result entry form."""
    class Meta:
        model = LabResult
        fields = ['result_value', 'reference_range', 'unit', 'flag', 'remarks']
        widgets = {
            'result_value': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Measured finding value'}),
            'reference_range': forms.TextInput(attrs={'class': 'form-control'}),
            'unit': forms.TextInput(attrs={'class': 'form-control'}),
            'flag': forms.Select(attrs={'class': 'form-select'}),
            'remarks': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Technician or Pathologist interpretation'}),
        }


class RadiologyOrderForm(forms.ModelForm):
    """Medical imaging requisition order form."""
    class Meta:
        model = RadiologyOrder
        fields = ['patient', 'doctor', 'scan_type', 'body_part', 'clinical_indication', 'image_file', 'findings', 'impression', 'status']
        widgets = {
            'patient': forms.Select(attrs={'class': 'form-select'}),
            'doctor': forms.Select(attrs={'class': 'form-select'}),
            'scan_type': forms.Select(attrs={'class': 'form-select'}),
            'body_part': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Chest PA, Brain MRI'}),
            'clinical_indication': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'image_file': forms.FileInput(attrs={'class': 'form-control'}),
            'findings': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'impression': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'status': forms.Select(attrs={'class': 'form-select'}),
        }
