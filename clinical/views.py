import datetime
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from django.core.paginator import Paginator
from .models import VitalSigns, OPDConsultation, InpatientAdmission, EmergencyTriage, MedicalCertificate, NursingNote
from .forms import VitalSignsForm, OPDConsultationForm, InpatientAdmissionForm, DischargeForm, EmergencyTriageForm, MedicalCertificateForm
from patients.models import Patient, PatientTimelineEvent
from doctors.models import DoctorProfile
from departments.models import Bed
from appointments.models import Appointment
from accounts.decorators import clinical_required


@login_required
def opd_list_view(request):
    """Searchable directory of outpatient consultations."""
    search_query = request.GET.get('q', '').strip()
    consultations = OPDConsultation.objects.all().select_related('patient', 'doctor__user').order_by('-consultation_date')

    if request.user.is_doctor and hasattr(request.user, 'doctor_profile'):
        consultations = consultations.filter(doctor=request.user.doctor_profile)

    if search_query:
        consultations = consultations.filter(
            Q(consultation_number__icontains=search_query) |
            Q(patient__first_name__icontains=search_query) |
            Q(patient__last_name__icontains=search_query) |
            Q(diagnosis_primary__icontains=search_query) |
            Q(icd10_code__icontains=search_query)
        )

    paginator = Paginator(consultations, 15)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'clinical/opd_list.html', {'page_obj': page_obj, 'search_query': search_query})


@login_required
def opd_create_view(request):
    """Record an OPD Consultation with diagnosis, vitals, and treatment plan."""
    initial_data = {}
    patient_id = request.GET.get('patient_id')
    appointment_id = request.GET.get('appointment_id')

    if patient_id:
        initial_data['patient'] = get_object_or_404(Patient, id=patient_id)
    if appointment_id:
        appointment = get_object_or_404(Appointment, id=appointment_id)
        initial_data['appointment'] = appointment
        initial_data['patient'] = appointment.patient
        initial_data['doctor'] = appointment.doctor
        initial_data['chief_complaint'] = appointment.reason_for_visit

    if request.user.is_doctor and hasattr(request.user, 'doctor_profile'):
        initial_data['doctor'] = request.user.doctor_profile

    if request.method == 'POST':
        form = OPDConsultationForm(request.POST)
        if form.is_valid():
            consultation = form.save()

            # Mark associated appointment completed
            if consultation.appointment:
                consultation.appointment.status = Appointment.Status.COMPLETED
                consultation.appointment.save()

            # Record timeline event
            PatientTimelineEvent.objects.create(
                patient=consultation.patient,
                event_type='CONSULTATION',
                title=f"OPD Consultation: {consultation.diagnosis_primary}",
                description=f"Consulted with {consultation.doctor.full_name}. Plan: {consultation.treatment_plan[:100]}",
                created_by=request.user,
            )

            messages.success(request, f"Consultation note {consultation.consultation_number} saved successfully.")
            return redirect('patients:patient_detail', mrn=consultation.patient.mrn)
    else:
        form = OPDConsultationForm(initial=initial_data)

    return render(request, 'clinical/opd_form.html', {'form': form})


@login_required
def vital_signs_create_view(request):
    """Log vital signs for a patient."""
    initial_data = {}
    patient_id = request.GET.get('patient_id')
    if patient_id:
        initial_data['patient'] = get_object_or_404(Patient, id=patient_id)

    if request.method == 'POST':
        form = VitalSignsForm(request.POST)
        if form.is_valid():
            vitals = form.save(commit=False)
            vitals.recorded_by = request.user
            vitals.save()

            PatientTimelineEvent.objects.create(
                patient=vitals.patient,
                event_type='VITAL_SIGNS',
                title="Vital Signs Logged",
                description=f"BP: {vitals.bp_display}, HR: {vitals.heart_rate} bpm, SpO2: {vitals.oxygen_saturation}%, Temp: {vitals.temperature}°C",
                created_by=request.user,
            )

            messages.success(request, f"Vital signs logged for {vitals.patient.full_name}.")
            return redirect('patients:patient_detail', mrn=vitals.patient.mrn)
    else:
        form = VitalSignsForm(initial=initial_data)

    return render(request, 'clinical/vital_signs_form.html', {'form': form})


@login_required
def admission_list_view(request):
    """List of all inpatient admissions."""
    status_filter = request.GET.get('status', '')
    admissions = InpatientAdmission.objects.all().select_related('patient', 'bed__ward', 'doctor__user').order_by('-admission_date')

    if status_filter:
        admissions = admissions.filter(status=status_filter)

    paginator = Paginator(admissions, 15)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'clinical/admission_list.html', {
        'page_obj': page_obj,
        'status_filter': status_filter,
        'statuses': InpatientAdmission.Status.choices,
    })


@login_required
def admission_create_view(request):
    """Admit patient to an inpatient hospital bed."""
    initial_data = {}
    patient_id = request.GET.get('patient_id')
    if patient_id:
        initial_data['patient'] = get_object_or_404(Patient, id=patient_id)

    if request.method == 'POST':
        form = InpatientAdmissionForm(request.POST)
        if form.is_valid():
            admission = form.save(commit=False)
            admission.admitted_by = request.user
            admission.status = InpatientAdmission.Status.ADMITTED
            admission.save()

            # Mark bed as occupied
            bed = admission.bed
            bed.status = Bed.Status.OCCUPIED
            bed.save()

            PatientTimelineEvent.objects.create(
                patient=admission.patient,
                event_type='ADMISSION',
                title=f"Admitted to {bed.bed_number} ({bed.ward.name})",
                description=f"Admitted under {admission.doctor.full_name}. Reason: {admission.reason_for_admission}",
                created_by=request.user,
            )

            messages.success(request, f"Patient {admission.patient.full_name} admitted to Bed {bed.bed_number}.")
            return redirect('departments:bed_grid')
    else:
        form = InpatientAdmissionForm(initial=initial_data)

    return render(request, 'clinical/admission_form.html', {'form': form})


@login_required
def admission_discharge_view(request, admission_number):
    """Formal discharge of inpatient with discharge summary."""
    admission = get_object_or_404(InpatientAdmission, admission_number=admission_number)

    if request.method == 'POST':
        form = DischargeForm(request.POST, instance=admission)
        if form.is_valid():
            adm = form.save(commit=False)
            adm.status = InpatientAdmission.Status.DISCHARGED
            adm.discharge_date = datetime.datetime.now()
            adm.save()

            # Free bed & mark for housekeeping cleaning
            bed = adm.bed
            bed.status = Bed.Status.CLEANING
            bed.save()

            PatientTimelineEvent.objects.create(
                patient=adm.patient,
                event_type='DISCHARGE',
                title="Hospital Discharge",
                description=f"Discharged in {adm.get_discharge_condition_display()} condition. Summary: {adm.discharge_summary[:100]}",
                created_by=request.user,
            )

            messages.success(request, f"Patient {adm.patient.full_name} successfully discharged. Bed {bed.bed_number} set to Cleaning.")
            return redirect('clinical:admission_list')
    else:
        form = DischargeForm(instance=admission)

    return render(request, 'clinical/discharge_form.html', {'form': form, 'admission': admission})


@login_required
def emergency_list_view(request):
    """Emergency department live triage queue."""
    emergency_cases = EmergencyTriage.objects.all().select_related('patient', 'assigned_doctor__user', 'assigned_bed').order_by('-arrival_time')
    return render(request, 'clinical/emergency_list.html', {'emergency_cases': emergency_cases})


@login_required
def emergency_create_view(request):
    """Fast emergency triage intake."""
    if request.method == 'POST':
        form = EmergencyTriageForm(request.POST)
        if form.is_valid():
            er_case = form.save(commit=False)
            er_case.triage_officer = request.user
            er_case.save()

            PatientTimelineEvent.objects.create(
                patient=er_case.patient,
                event_type='PROCEDURE',
                title=f"Emergency Triage: {er_case.get_triage_level_display()}",
                description=f"Chief complaint: {er_case.chief_complaint}",
                created_by=request.user,
            )

            messages.success(request, f"Emergency intake logged for {er_case.patient.full_name} ({er_case.triage_level}).")
            return redirect('clinical:emergency_list')
    else:
        form = EmergencyTriageForm()

    return render(request, 'clinical/emergency_form.html', {'form': form})


@login_required
def medical_certificate_create_view(request):
    """Issue formal medical certificate."""
    initial_data = {}
    patient_id = request.GET.get('patient_id')
    if patient_id:
        initial_data['patient'] = get_object_or_404(Patient, id=patient_id)
    if request.user.is_doctor and hasattr(request.user, 'doctor_profile'):
        initial_data['doctor'] = request.user.doctor_profile

    if request.method == 'POST':
        form = MedicalCertificateForm(request.POST)
        if form.is_valid():
            cert = form.save()
            messages.success(request, f"Medical Certificate {cert.certificate_number} created.")
            return render(request, 'clinical/medical_certificate_print.html', {'cert': cert})
    else:
        form = MedicalCertificateForm(initial=initial_data)

    return render(request, 'clinical/medical_certificate_form.html', {'form': form})
