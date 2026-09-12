from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from django.core.paginator import Paginator
from .models import Patient, PatientDocument, PatientTimelineEvent
from .forms import PatientForm, PatientDocumentForm
from accounts.decorators import role_required, clinical_required


@login_required
def patient_list_view(request):
    """Searchable, filterable directory of hospital patients."""
    search_query = request.GET.get('q', '').strip()
    blood_group_filter = request.GET.get('blood_group', '').strip()
    gender_filter = request.GET.get('gender', '').strip()

    patients = Patient.objects.filter(is_active=True).select_related('hospital')

    if search_query:
        patients = patients.filter(
            Q(mrn__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(phone__icontains=search_query) |
            Q(national_id__icontains=search_query)
        )

    if blood_group_filter:
        patients = patients.filter(blood_group=blood_group_filter)

    if gender_filter:
        patients = patients.filter(gender=gender_filter)

    paginator = Paginator(patients, 15)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'patients/patient_list.html', {
        'page_obj': page_obj,
        'search_query': search_query,
        'blood_group_filter': blood_group_filter,
        'gender_filter': gender_filter,
        'blood_groups': Patient.BLOOD_GROUPS,
        'total_count': patients.count(),
    })


@login_required
def patient_create_view(request):
    """Register a new patient into the hospital system."""
    if request.method == 'POST':
        form = PatientForm(request.POST, request.FILES)
        if form.is_valid():
            patient = form.save()
            
            # Log registration in timeline
            PatientTimelineEvent.objects.create(
                patient=patient,
                event_type='REGISTRATION',
                title='Patient Registered',
                description=f"Patient registered with Medical Record Number {patient.mrn}.",
                created_by=request.user,
            )
            messages.success(request, f"Patient {patient.full_name} registered successfully with MRN {patient.mrn}.")
            return redirect('patients:patient_detail', mrn=patient.mrn)
    else:
        form = PatientForm()

    return render(request, 'patients/patient_form.html', {'form': form, 'title': 'Register New Patient'})


@login_required
def patient_detail_view(request, mrn):
    """Comprehensive Multi-Tab Patient Profile and EMR."""
    patient = get_object_or_404(
        Patient.objects.prefetch_related(
            'vital_signs_records',
            'opd_consultations__doctor__user',
            'inpatient_admissions__bed__ward',
            'prescriptions__items',
            'lab_orders__items__test',
            'invoices__items',
            'documents',
            'timeline_events',
            'emergency_cases'
        ),
        mrn=mrn
    )

    doc_form = PatientDocumentForm()

    # If patient role, ensure they can only view their own MRN
    if request.user.is_patient and not request.user.is_staff:
        user_patient = getattr(request.user, 'patient_profile', None) or Patient.objects.filter(user=request.user).first()
        if not user_patient or user_patient.mrn != mrn:
            messages.error(request, "You can only access your own clinical record.")
            return redirect('core:dashboard')

    return render(request, 'patients/patient_detail.html', {
        'patient': patient,
        'doc_form': doc_form,
    })


@login_required
def patient_edit_view(request, mrn):
    """Update patient demographic and medical background."""
    patient = get_object_or_404(Patient, mrn=mrn)
    if request.method == 'POST':
        form = PatientForm(request.POST, request.FILES, instance=patient)
        if form.is_valid():
            form.save()
            messages.success(request, f"Patient record for {patient.mrn} updated successfully.")
            return redirect('patients:patient_detail', mrn=patient.mrn)
    else:
        form = PatientForm(instance=patient)

    return render(request, 'patients/patient_form.html', {'form': form, 'patient': patient, 'title': f"Edit Patient - {patient.mrn}"})


@login_required
def patient_document_upload_view(request, mrn):
    """Attach clinical document or scan to patient record."""
    patient = get_object_or_404(Patient, mrn=mrn)
    if request.method == 'POST':
        form = PatientDocumentForm(request.POST, request.FILES)
        if form.is_valid():
            doc = form.save(commit=False)
            doc.patient = patient
            doc.uploaded_by = request.user
            doc.save()

            PatientTimelineEvent.objects.create(
                patient=patient,
                event_type='LAB_TEST',
                title=f"Document Attached: {doc.title}",
                description=f"Type: {doc.get_document_type_display()}",
                created_by=request.user,
            )
            messages.success(request, f"Document '{doc.title}' uploaded successfully.")
    return redirect('patients:patient_detail', mrn=patient.mrn)


@login_required
def patient_print_profile_view(request, mrn):
    """Printable formal patient summary sheet."""
    patient = get_object_or_404(Patient, mrn=mrn)
    return render(request, 'patients/patient_print.html', {'patient': patient})


@login_required
def my_profile_view(request):
    """Patient self-profile redirect."""
    patient = getattr(request.user, 'patient_profile', None) or Patient.objects.filter(user=request.user).first()
    if patient:
        return redirect('patients:patient_detail', mrn=patient.mrn)
    messages.warning(request, "Patient record not found. Please contact administration.")
    return redirect('core:dashboard')
