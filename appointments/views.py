import datetime
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from django.core.paginator import Paginator
from .models import Appointment, PatientQueue
from .forms import AppointmentBookingForm
from patients.models import Patient, PatientTimelineEvent
from doctors.models import DoctorProfile
from departments.models import Department
from accounts.decorators import role_required


@login_required
def appointment_list_view(request):
    """List of all hospital appointments with filters and search."""
    date_filter = request.GET.get('date', '')
    status_filter = request.GET.get('status', '')
    doctor_filter = request.GET.get('doctor', '')
    search_query = request.GET.get('q', '').strip()

    appointments = Appointment.objects.all().select_related('patient', 'doctor__user', 'department')

    # If patient, restrict to their own appointments
    if request.user.is_patient and not request.user.is_staff:
        patient = getattr(request.user, 'patient_profile', None) or Patient.objects.filter(user=request.user).first()
        if patient:
            appointments = appointments.filter(patient=patient)
        else:
            appointments = appointments.none()

    if date_filter:
        appointments = appointments.filter(appointment_date=date_filter)
    if status_filter:
        appointments = appointments.filter(status=status_filter)
    if doctor_filter:
        appointments = appointments.filter(doctor_id=doctor_filter)
    if search_query:
        appointments = appointments.filter(
            Q(appointment_number__icontains=search_query) |
            Q(patient__first_name__icontains=search_query) |
            Q(patient__last_name__icontains=search_query) |
            Q(patient__mrn__icontains=search_query)
        )

    paginator = Paginator(appointments, 15)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    doctors = DoctorProfile.objects.filter(user__is_active=True)

    return render(request, 'appointments/appointment_list.html', {
        'page_obj': page_obj,
        'date_filter': date_filter,
        'status_filter': status_filter,
        'doctor_filter': doctor_filter,
        'search_query': search_query,
        'doctors': doctors,
        'statuses': Appointment.Status.choices,
    })


@login_required
def appointment_create_view(request):
    """Book a new doctor appointment."""
    initial_data = {}
    patient_id = request.GET.get('patient_id')
    doctor_id = request.GET.get('doctor_id')

    if patient_id:
        initial_data['patient'] = get_object_or_404(Patient, id=patient_id)
    if doctor_id:
        initial_data['doctor'] = get_object_or_404(DoctorProfile, id=doctor_id)
        if initial_data['doctor'].department:
            initial_data['department'] = initial_data['doctor'].department

    if request.user.is_patient:
        patient = getattr(request.user, 'patient_profile', None) or Patient.objects.filter(user=request.user).first()
        if patient:
            initial_data['patient'] = patient

    if request.method == 'POST':
        form = AppointmentBookingForm(request.POST)
        if form.is_valid():
            try:
                appointment = form.save(commit=False)
                appointment.booked_by = request.user
                appointment.full_clean()
                appointment.save()

                # Automatically create patient queue entry
                PatientQueue.objects.get_or_create(
                    appointment=appointment,
                    defaults={
                        'doctor': appointment.doctor,
                        'department': appointment.department,
                        'token_number': appointment.token_number,
                        'status': 'WAITING',
                    }
                )

                # Record timeline event
                PatientTimelineEvent.objects.create(
                    patient=appointment.patient,
                    event_type='APPOINTMENT',
                    title=f"Appointment Booked (#{appointment.token_number})",
                    description=f"Consultation with {appointment.doctor.full_name} on {appointment.appointment_date} at {appointment.appointment_time.strftime('%H:%M')}.",
                    created_by=request.user,
                )

                messages.success(request, f"Appointment #{appointment.token_number} confirmed for {appointment.patient.full_name} with {appointment.doctor.full_name}.")
                return redirect('appointments:appointment_list')
            except Exception as e:
                messages.error(request, f"Booking Error: {e}")
    else:
        form = AppointmentBookingForm(initial=initial_data)

    return render(request, 'appointments/appointment_form.html', {'form': form})


@login_required
def appointment_checkin_view(request, appointment_id):
    """Mark patient arrived and ready for doctor consultation."""
    appointment = get_object_or_404(Appointment, id=appointment_id)
    appointment.status = Appointment.Status.CHECKED_IN
    appointment.save()

    queue_entry, created = PatientQueue.objects.get_or_create(
        appointment=appointment,
        defaults={
            'doctor': appointment.doctor,
            'department': appointment.department,
            'token_number': appointment.token_number,
            'status': 'WAITING',
        }
    )
    if not created:
        queue_entry.status = 'WAITING'
        queue_entry.save()

    messages.success(request, f"Patient {appointment.patient.full_name} checked in (Token #{appointment.token_number}).")
    return redirect('appointments:live_queue')


@login_required
def appointment_cancel_view(request, appointment_id):
    """Cancel scheduled appointment."""
    appointment = get_object_or_404(Appointment, id=appointment_id)
    appointment.status = Appointment.Status.CANCELLED
    appointment.save()

    PatientQueue.objects.filter(appointment=appointment).update(status='CANCELLED')
    messages.info(request, f"Appointment {appointment.appointment_number} has been cancelled.")
    return redirect('appointments:appointment_list')


@login_required
def live_queue_view(request):
    """Real-time patient queue calling board for reception & clinic displays."""
    doctor_filter = request.GET.get('doctor_id')
    today = datetime.date.today()

    queue_items = PatientQueue.objects.filter(
        appointment__appointment_date=today
    ).select_related('appointment__patient', 'doctor__user', 'department').order_by('token_number')

    if doctor_filter:
        queue_items = queue_items.filter(doctor_id=doctor_filter)

    current_consulting = queue_items.filter(status='IN_CONSULTATION').first()
    called_patient = queue_items.filter(status='CALLED').first()
    waiting_patients = queue_items.filter(status='WAITING')
    completed_patients = queue_items.filter(status='COMPLETED')

    doctors = DoctorProfile.objects.filter(is_on_duty=True)

    return render(request, 'appointments/live_queue.html', {
        'current_consulting': current_consulting,
        'called_patient': called_patient,
        'waiting_patients': waiting_patients,
        'completed_patients': completed_patients,
        'doctors': doctors,
        'doctor_filter': doctor_filter,
    })


@login_required
def queue_call_next_view(request, queue_id, next_status):
    """Advance token status in queue (WAITING -> CALLED -> IN_CONSULTATION -> COMPLETED)."""
    queue_item = get_object_or_404(PatientQueue, id=queue_id)
    valid_statuses = ['WAITING', 'CALLED', 'IN_CONSULTATION', 'COMPLETED', 'CANCELLED']

    if next_status in valid_statuses:
        queue_item.status = next_status
        if next_status == 'CALLED':
            queue_item.called_at = datetime.datetime.now()
        elif next_status == 'IN_CONSULTATION':
            queue_item.appointment.status = Appointment.Status.IN_CONSULTATION
            queue_item.appointment.save()
        elif next_status == 'COMPLETED':
            queue_item.completed_at = datetime.datetime.now()
            queue_item.appointment.status = Appointment.Status.COMPLETED
            queue_item.appointment.save()
        queue_item.save()

        messages.success(request, f"Token #{queue_item.token_number} ({queue_item.appointment.patient.full_name}) updated to {next_status}.")

    return redirect('appointments:live_queue')
