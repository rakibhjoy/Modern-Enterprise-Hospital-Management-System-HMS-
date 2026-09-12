import datetime
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.db.models import Q
from django.core.paginator import Paginator
from .models import Invoice, InvoiceItem, Payment, InsuranceProvider, InsurancePolicy, InsuranceClaim
from .forms import InvoiceForm, PaymentForm
from patients.models import Patient, PatientTimelineEvent
from accounts.decorators import accountant_required


@login_required
def invoice_list_view(request):
    """Searchable directory of hospital invoices."""
    search_query = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', '')

    invoices = Invoice.objects.all().select_related('patient', 'created_by').order_by('-invoice_date')

    if request.user.is_patient and not request.user.is_staff:
        patient = getattr(request.user, 'patient_profile', None) or Patient.objects.filter(user=request.user).first()
        if patient:
            invoices = invoices.filter(patient=patient)
        else:
            invoices = invoices.none()

    if search_query:
        invoices = invoices.filter(
            Q(invoice_number__icontains=search_query) |
            Q(patient__first_name__icontains=search_query) |
            Q(patient__last_name__icontains=search_query) |
            Q(patient__mrn__icontains=search_query)
        )

    if status_filter:
        invoices = invoices.filter(status=status_filter)

    paginator = Paginator(invoices, 15)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'billing/invoice_list.html', {
        'page_obj': page_obj,
        'search_query': search_query,
        'status_filter': status_filter,
        'statuses': Invoice.Status.choices,
    })


@login_required
def invoice_create_view(request):
    """Dynamic multi-item invoice generator."""
    initial_data = {}
    patient_id = request.GET.get('patient_id')
    if patient_id:
        initial_data['patient'] = get_object_or_404(Patient, id=patient_id)

    if request.method == 'POST':
        form = InvoiceForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    invoice = form.save(commit=False)
                    invoice.created_by = request.user

                    # Dynamic items from POST
                    descriptions = request.POST.getlist('item_desc[]')
                    item_types = request.POST.getlist('item_type[]')
                    quantities = request.POST.getlist('item_qty[]')
                    unit_prices = request.POST.getlist('item_price[]')

                    if not descriptions:
                        messages.error(request, "Please add at least one line item charge.")
                        return render(request, 'billing/invoice_form.html', {'form': form})

                    subtotal = 0
                    invoice.save()

                    for i in range(len(descriptions)):
                        desc = descriptions[i].strip()
                        if desc:
                            qty = float(quantities[i]) if i < len(quantities) and quantities[i] else 1.0
                            price = float(unit_prices[i]) if i < len(unit_prices) and unit_prices[i] else 0.0
                            t_type = item_types[i] if i < len(item_types) else 'CONSULTATION'
                            line_total = qty * price
                            subtotal += line_total

                            InvoiceItem.objects.create(
                                invoice=invoice,
                                item_type=t_type,
                                description=desc,
                                quantity=qty,
                                unit_price=price,
                                total_price=line_total,
                            )

                    invoice.subtotal = subtotal
                    discount = float(invoice.discount_amount or 0)
                    tax_pct = float(invoice.tax_percentage or 0)
                    tax_amount = (subtotal - discount) * (tax_pct / 100.0) if tax_pct > 0 else 0
                    invoice.tax_amount = tax_amount
                    invoice.total_amount = max(subtotal - discount + tax_amount, 0)
                    invoice.save()

                    PatientTimelineEvent.objects.create(
                        patient=invoice.patient,
                        event_type='INVOICE',
                        title=f"Invoice Generated ({invoice.invoice_number})",
                        description=f"Total: ${invoice.total_amount:.2f}",
                        created_by=request.user,
                    )

                    messages.success(request, f"Invoice {invoice.invoice_number} created successfully (${invoice.total_amount:.2f}).")
                    return redirect('billing:invoice_detail', invoice_number=invoice.invoice_number)
            except Exception as e:
                messages.error(request, f"Invoice Creation Error: {e}")
    else:
        form = InvoiceForm(initial=initial_data)

    return render(request, 'billing/invoice_form.html', {'form': form})


@login_required
def invoice_detail_view(request, invoice_number):
    """Detailed invoice breakdown with payment history."""
    invoice = get_object_or_404(
        Invoice.objects.select_related('patient', 'created_by').prefetch_related('items', 'payments__received_by'),
        invoice_number=invoice_number
    )
    return render(request, 'billing/invoice_detail.html', {'invoice': invoice})


@login_required
def payment_create_view(request, invoice_number):
    """Record payment receipt against an invoice."""
    invoice = get_object_or_404(Invoice, invoice_number=invoice_number)

    if request.method == 'POST':
        form = PaymentForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    payment = form.save(commit=False)
                    payment.invoice = invoice
                    payment.patient = invoice.patient
                    payment.received_by = request.user
                    payment.save()

                    # Update invoice paid amount
                    invoice.paid_amount += payment.amount
                    invoice.save()

                    PatientTimelineEvent.objects.create(
                        patient=invoice.patient,
                        event_type='PAYMENT',
                        title=f"Payment Received (${payment.amount:.2f})",
                        description=f"Method: {payment.get_payment_method_display()} (Receipt #{payment.payment_number})",
                        created_by=request.user,
                    )

                    messages.success(request, f"Payment of ${payment.amount:.2f} recorded for Invoice {invoice.invoice_number}.")
                    return redirect('billing:invoice_detail', invoice_number=invoice.invoice_number)
            except Exception as e:
                messages.error(request, f"Payment Processing Error: {e}")
    else:
        form = PaymentForm(initial={'amount': invoice.balance_due})

    return render(request, 'billing/payment_form.html', {'form': form, 'invoice': invoice})


@login_required
def invoice_print_view(request, invoice_number):
    """Printable patient invoice / official receipt."""
    invoice = get_object_or_404(
        Invoice.objects.select_related('patient', 'created_by').prefetch_related('items', 'payments'),
        invoice_number=invoice_number
    )
    return render(request, 'billing/invoice_print.html', {'invoice': invoice})
