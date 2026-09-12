from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.db.models import Q
from django.core.paginator import Paginator
from .models import Prescription, PrescriptionItem
from .forms import PrescriptionForm
from patients.models import Patient, PatientTimelineEvent
from doctors.models import DoctorProfile
from pharmacy.models import Medicine


@login_required
def prescription_list_view(request):
    """List of all hospital prescriptions."""
    search_query = request.GET.get('q', '').strip()
    prescriptions = Prescription.objects.all().select_related('patient', 'doctor__user').prefetch_related('items').order_by('-prescription_date')

    if request.user.is_patient and not request.user.is_staff:
        patient = getattr(request.user, 'patient_profile', None) or Patient.objects.filter(user=request.user).first()
        if patient:
            prescriptions = prescriptions.filter(patient=patient)
        else:
            prescriptions = prescriptions.none()

    if search_query:
        prescriptions = prescriptions.filter(
            Q(prescription_number__icontains=search_query) |
            Q(patient__first_name__icontains=search_query) |
            Q(patient__last_name__icontains=search_query) |
            Q(patient__mrn__icontains=search_query) |
            Q(diagnosis__icontains=search_query)
        )

    paginator = Paginator(prescriptions, 15)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'prescriptions/prescription_list.html', {'page_obj': page_obj, 'search_query': search_query})


@login_required
def prescription_create_view(request):
    """Dynamic multi-medication prescription builder."""
    initial_data = {}
    patient_id = request.GET.get('patient_id')
    if patient_id:
        initial_data['patient'] = get_object_or_404(Patient, id=patient_id)
    if request.user.is_doctor and hasattr(request.user, 'doctor_profile'):
        initial_data['doctor'] = request.user.doctor_profile

    available_medicines = Medicine.objects.filter(is_active=True).values('name', 'strength', 'generic_name')

    if request.method == 'POST':
        form = PrescriptionForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    prescription = form.save()

                    # Extract medication arrays from POST
                    med_names = request.POST.getlist('med_name[]')
                    dosages = request.POST.getlist('med_dosage[]')
                    frequencies = request.POST.getlist('med_freq[]')
                    durations = request.POST.getlist('med_duration[]')
                    routes = request.POST.getlist('med_route[]')
                    food_relations = request.POST.getlist('med_food[]')
                    quantities = request.POST.getlist('med_qty[]')
                    instructions = request.POST.getlist('med_inst[]')

                    for i in range(len(med_names)):
                        name = med_names[i].strip()
                        if name:
                            qty = int(quantities[i]) if i < len(quantities) and quantities[i].isdigit() else 10
                            PrescriptionItem.objects.create(
                                prescription=prescription,
                                medicine_name=name,
                                dosage=dosages[i] if i < len(dosages) else '1 Tablet',
                                frequency=frequencies[i] if i < len(frequencies) else '1-0-1',
                                duration=durations[i] if i < len(durations) else '5 Days',
                                route=routes[i] if i < len(routes) else 'ORAL',
                                food_relation=food_relations[i] if i < len(food_relations) else 'AFTER_MEAL',
                                quantity=qty,
                                instructions=instructions[i] if i < len(instructions) else '',
                            )

                    # Record timeline event
                    PatientTimelineEvent.objects.create(
                        patient=prescription.patient,
                        event_type='PRESCRIPTION',
                        title=f"Prescription Issued ({prescription.prescription_number})",
                        description=f"Prescribed by {prescription.doctor.full_name}. Diagnosis: {prescription.diagnosis}",
                        created_by=request.user,
                    )

                    messages.success(request, f"Prescription {prescription.prescription_number} issued successfully.")
                    return redirect('prescriptions:prescription_detail', prescription_number=prescription.prescription_number)
            except Exception as e:
                messages.error(request, f"Prescription creation error: {e}")
    else:
        form = PrescriptionForm(initial=initial_data)

    return render(request, 'prescriptions/prescription_form.html', {
        'form': form,
        'available_medicines': available_medicines,
    })


@login_required
def prescription_detail_view(request, prescription_number):
    """Printable formal clinical prescription sheet with verification code."""
    prescription = get_object_or_404(
        Prescription.objects.select_related('patient', 'doctor__user', 'doctor__department').prefetch_related('items'),
        prescription_number=prescription_number
    )
    return render(request, 'prescriptions/prescription_detail.html', {'prescription': prescription})
