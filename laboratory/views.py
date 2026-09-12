import datetime
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.db.models import Q
from django.core.paginator import Paginator
from .models import LabOrder, LabOrderItem, LabResult, RadiologyOrder, LabTest, LabTestCategory
from .forms import LabOrderForm, LabResultForm, RadiologyOrderForm
from patients.models import Patient, PatientTimelineEvent
from doctors.models import DoctorProfile
from accounts.decorators import lab_required, clinical_required


@login_required
def lab_order_list_view(request):
    """Searchable list of diagnostic laboratory orders."""
    search_query = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', '')

    orders = LabOrder.objects.all().select_related('patient', 'doctor__user').prefetch_related('items__test').order_by('-order_date')

    if request.user.is_patient and not request.user.is_staff:
        patient = getattr(request.user, 'patient_profile', None) or Patient.objects.filter(user=request.user).first()
        if patient:
            orders = orders.filter(patient=patient)
        else:
            orders = orders.none()

    if search_query:
        orders = orders.filter(
            Q(order_number__icontains=search_query) |
            Q(patient__first_name__icontains=search_query) |
            Q(patient__last_name__icontains=search_query) |
            Q(patient__mrn__icontains=search_query)
        )

    if status_filter:
        orders = orders.filter(status=status_filter)

    paginator = Paginator(orders, 15)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'laboratory/lab_order_list.html', {
        'page_obj': page_obj,
        'search_query': search_query,
        'status_filter': status_filter,
        'statuses': LabOrder.Status.choices,
    })


@login_required
def lab_order_create_view(request):
    """Order diagnostic tests for a patient."""
    initial_data = {}
    patient_id = request.GET.get('patient_id')
    if patient_id:
        initial_data['patient'] = get_object_or_404(Patient, id=patient_id)
    if request.user.is_doctor and hasattr(request.user, 'doctor_profile'):
        initial_data['doctor'] = request.user.doctor_profile

    all_tests = LabTest.objects.filter(is_active=True).select_related('category')

    if request.method == 'POST':
        form = LabOrderForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    order = form.save()
                    selected_test_ids = request.POST.getlist('test_ids')

                    if not selected_test_ids:
                        messages.error(request, "Please select at least one test to order.")
                        return render(request, 'laboratory/lab_order_form.html', {'form': form, 'all_tests': all_tests})

                    total_price = 0
                    for t_id in selected_test_ids:
                        test = get_object_or_404(LabTest, id=t_id)
                        item = LabOrderItem.objects.create(
                            order=order,
                            test=test,
                            price=test.price,
                        )
                        total_price += test.price

                    order.total_cost = total_price
                    order.save()

                    PatientTimelineEvent.objects.create(
                        patient=order.patient,
                        event_type='LAB_TEST',
                        title=f"Lab Order Created ({order.order_number})",
                        description=f"{len(selected_test_ids)} tests ordered by {order.doctor.full_name}.",
                        created_by=request.user,
                    )

                    messages.success(request, f"Lab Order {order.order_number} created successfully (${total_price}).")
                    return redirect('laboratory:lab_order_detail', order_number=order.order_number)
            except Exception as e:
                messages.error(request, f"Lab order creation error: {e}")
    else:
        form = LabOrderForm(initial=initial_data)

    return render(request, 'laboratory/lab_order_form.html', {'form': form, 'all_tests': all_tests})


@login_required
def lab_order_detail_view(request, order_number):
    """View order items and enter results."""
    order = get_object_or_404(
        LabOrder.objects.select_related('patient', 'doctor__user').prefetch_related('items__test', 'items__result'),
        order_number=order_number
    )
    return render(request, 'laboratory/lab_order_detail.html', {'order': order})


@login_required
def lab_result_save_view(request, item_id):
    """Save test finding and flag for a test item."""
    order_item = get_object_or_404(LabOrderItem, id=item_id)

    if request.method == 'POST':
        result_value = request.POST.get('result_value', '').strip()
        ref_range = request.POST.get('reference_range', order_item.test.reference_range)
        unit = request.POST.get('unit', order_item.test.unit)
        flag = request.POST.get('flag', 'NORMAL')
        remarks = request.POST.get('remarks', '')

        if result_value:
            result, created = LabResult.objects.get_or_create(
                order_item=order_item,
                defaults={
                    'result_value': result_value,
                    'reference_range': ref_range,
                    'unit': unit,
                    'flag': flag,
                    'remarks': remarks,
                    'performed_by': request.user,
                    'verified_by': request.user,
                    'completed_at': datetime.datetime.now(),
                }
            )
            if not created:
                result.result_value = result_value
                result.reference_range = ref_range
                result.unit = unit
                result.flag = flag
                result.remarks = remarks
                result.verified_by = request.user
                result.save()

            # Check if all items in order have results
            order = order_item.order
            all_done = all(hasattr(it, 'result') for it in order.items.all())
            if all_done:
                order.status = LabOrder.Status.COMPLETED
            else:
                order.status = LabOrder.Status.IN_PROCESSING
            order.save()

            messages.success(request, f"Result recorded for {order_item.test.name}.")

    return redirect('laboratory:lab_order_detail', order_number=order_item.order.order_number)


@login_required
def lab_report_print_view(request, order_number):
    """Printable diagnostic laboratory report."""
    order = get_object_or_404(
        LabOrder.objects.select_related('patient', 'doctor__user').prefetch_related('items__test', 'items__result'),
        order_number=order_number
    )
    return render(request, 'laboratory/lab_report_print.html', {'order': order})


@login_required
def radiology_list_view(request):
    """List of radiology and medical imaging orders."""
    radiology_orders = RadiologyOrder.objects.all().select_related('patient', 'doctor__user').order_by('-order_date')
    return render(request, 'laboratory/radiology_list.html', {'radiology_orders': radiology_orders})


@login_required
def radiology_create_view(request):
    """Order radiology scan."""
    initial_data = {}
    patient_id = request.GET.get('patient_id')
    if patient_id:
        initial_data['patient'] = get_object_or_404(Patient, id=patient_id)
    if request.user.is_doctor and hasattr(request.user, 'doctor_profile'):
        initial_data['doctor'] = request.user.doctor_profile

    if request.method == 'POST':
        form = RadiologyOrderForm(request.POST, request.FILES)
        if form.is_valid():
            rad = form.save()
            messages.success(request, f"Radiology order {rad.order_number} created.")
            return redirect('laboratory:radiology_list')
    else:
        form = RadiologyOrderForm(initial=initial_data)

    return render(request, 'laboratory/radiology_form.html', {'form': form})
