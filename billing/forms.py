from django import forms
from .models import Invoice, InvoiceItem, Payment, InsuranceClaim


class InvoiceForm(forms.ModelForm):
    """Hospital master invoice header form."""
    class Meta:
        model = Invoice
        fields = ['patient', 'invoice_date', 'due_date', 'discount_amount', 'tax_percentage', 'insurance_covered_amount', 'notes']
        widgets = {
            'patient': forms.Select(attrs={'class': 'form-select'}),
            'invoice_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'due_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'discount_amount': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'tax_percentage': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'insurance_covered_amount': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Billing notes / Remarks'}),
        }


class PaymentForm(forms.ModelForm):
    """Payment transaction recording form."""
    class Meta:
        model = Payment
        fields = ['amount', 'payment_method', 'transaction_reference', 'notes']
        widgets = {
            'amount': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'required': True}),
            'payment_method': forms.Select(attrs={'class': 'form-select'}),
            'transaction_reference': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Receipt # / Card TXN ID'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }
