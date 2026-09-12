import datetime
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.db.models import Q
from django.core.paginator import Paginator
from .models import Medicine, MedicineCategory, Supplier, MedicineSale, MedicineSaleItem
from .forms import MedicineForm, MedicineDispenseForm
from prescriptions.models import Prescription
from patients.models import Patient
from accounts.decorators import pharmacist_required


@login_required
def medicine_list_view(request):
    """Searchable pharmaceutical inventory catalog."""
    search_query = request.GET.get('q', '').strip()
    category_filter = request.GET.get('category', '')
    status_filter = request.GET.get('status', '')

    medicines = Medicine.objects.filter(is_active=True).select_related('category', 'supplier')

    if search_query:
        medicines = medicines.filter(
            Q(name__icontains=search_query) |
            Q(generic_name__icontains=search_query) |
            Q(batch_number__icontains=search_query) |
            Q(manufacturer__icontains=search_query)
        )

    if category_filter:
        medicines = medicines.filter(category_id=category_filter)

    today = datetime.date.today()
    if status_filter == 'low_stock':
        medicines = [m for m in medicines if m.is_low_stock]
    elif status_filter == 'expired':
        medicines = [m for m in medicines if m.is_expired]
    elif status_filter == 'expiring_soon':
        medicines = [m for m in medicines if m.is_expiring_soon]

    categories = MedicineCategory.objects.all()

    return render(request, 'pharmacy/medicine_list.html', {
        'medicines': medicines,
        'search_query': search_query,
        'category_filter': category_filter,
        'status_filter': status_filter,
        'categories': categories,
    })


@login_required
def medicine_create_view(request):
    """Add new medication to hospital inventory."""
    if request.method == 'POST':
        form = MedicineForm(request.POST)
        if form.is_valid():
            med = form.save()
            messages.success(request, f"Medicine '{med.name}' added to inventory.")
            return redirect('pharmacy:medicine_list')
    else:
        form = MedicineForm()

    return render(request, 'pharmacy/medicine_form.html', {'form': form, 'title': 'Add New Medication'})


@login_required
def medicine_edit_view(request, medicine_id):
    """Edit medication details and stock count."""
    medicine = get_object_or_404(Medicine, id=medicine_id)
    if request.method == 'POST':
        form = MedicineForm(request.POST, instance=medicine)
        if form.is_valid():
            form.save()
            messages.success(request, f"Medication '{medicine.name}' updated successfully.")
            return redirect('pharmacy:medicine_list')
    else:
        form = MedicineForm(instance=medicine)

    return render(request, 'pharmacy/medicine_form.html', {'form': form, 'medicine': medicine, 'title': f"Edit {medicine.name}"})


@login_required
def dispense_view(request):
    """Point-of-sale and prescription dispensing with stock deduction."""
    initial_data = {}
    rx_id = request.GET.get('prescription_id')
    prescription = None

    if rx_id:
        prescription = get_object_or_404(Prescription.objects.prefetch_related('items'), id=rx_id)
        initial_data['prescription'] = prescription
        initial_data['patient'] = prescription.patient
        initial_data['customer_name'] = prescription.patient.full_name

    available_meds = Medicine.objects.filter(is_active=True, stock_quantity__gt=0)

    if request.method == 'POST':
        form = MedicineDispenseForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    sale = form.save(commit=False)
                    sale.dispensed_by = request.user

                    med_ids = request.POST.getlist('med_id[]')
                    quantities = request.POST.getlist('med_qty[]')

                    total_cost = 0

                    if not med_ids:
                        messages.error(request, "Please select at least one medication to dispense.")
                        return render(request, 'pharmacy/dispense_form.html', {'form': form, 'available_meds': available_meds, 'prescription': prescription})

                    # First pass: check validity
                    for i in range(len(med_ids)):
                        m_id = med_ids[i]
                        qty = int(quantities[i]) if i < len(quantities) and quantities[i].isdigit() else 1
                        med = get_object_or_404(Medicine, id=m_id)

                        if med.is_expired:
                            raise ValueError(f"Cannot dispense expired medicine: {med.name} (Expired on {med.expiry_date})")

                        if med.stock_quantity < qty:
                            raise ValueError(f"Insufficient stock for {med.name}. Available: {med.stock_quantity}, Requested: {qty}")

                    sale.save()

                    # Second pass: dispense & deduct
                    for i in range(len(med_ids)):
                        m_id = med_ids[i]
                        qty = int(quantities[i]) if i < len(quantities) and quantities[i].isdigit() else 1
                        med = Medicine.objects.select_for_update().get(id=m_id)

                        med.stock_quantity -= qty
                        med.save()

                        line_total = med.selling_price * qty
                        total_cost += line_total

                        MedicineSaleItem.objects.create(
                            sale=sale,
                            medicine=med,
                            quantity=qty,
                            unit_price=med.selling_price,
                            total_price=line_total,
                        )

                    sale.total_amount = total_cost
                    sale.net_amount = total_cost
                    sale.save()

                    if sale.prescription:
                        sale.prescription.is_dispensed = True
                        sale.prescription.save()

                    messages.success(request, f"Prescription/Sale {sale.sale_number} dispensed successfully (${total_cost}).")
                    return redirect('pharmacy:sales_list')
            except Exception as e:
                messages.error(request, f"Dispensing Error: {e}")
    else:
        form = MedicineDispenseForm(initial=initial_data)

    return render(request, 'pharmacy/dispense_form.html', {
        'form': form,
        'available_meds': available_meds,
        'prescription': prescription,
    })


@login_required
def sales_list_view(request):
    """List of pharmacy dispensing transactions."""
    sales = MedicineSale.objects.all().select_related('patient', 'dispensed_by').prefetch_related('items__medicine').order_by('-sale_date')
    paginator = Paginator(sales, 15)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'pharmacy/sales_list.html', {'page_obj': page_obj})
