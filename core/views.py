import datetime
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum, Count, Q, F
from .models import Hospital, AuditLog
from accounts.models import User
from patients.models import Patient
from doctors.models import DoctorProfile
from appointments.models import Appointment, PatientQueue
from clinical.models import VitalSigns, OPDConsultation, InpatientAdmission, EmergencyTriage
from prescriptions.models import Prescription
from pharmacy.models import Medicine, MedicineSale
from laboratory.models import LabOrder, LabTest, RadiologyOrder
from billing.models import Invoice, Payment
from departments.models import Bed, Department, Ward
from accounts.decorators import admin_required


@login_required
def dashboard_view(request):
    """Role-aware landing dashboard with real-time analytics."""
    user = request.user
    today = datetime.date.today()

    # Route based on role
    if user.is_doctor and hasattr(user, 'doctor_profile'):
        return doctor_dashboard(request)
    elif user.is_nurse:
        return nurse_dashboard(request)
    elif user.is_receptionist:
        return receptionist_dashboard(request)
    elif user.is_pharmacist:
        return pharmacist_dashboard(request)
    elif user.is_lab_tech or user.is_radiologist:
        return laboratory_dashboard(request)
    elif user.is_accountant:
        return accountant_dashboard(request)
    elif user.is_patient:
        return patient_dashboard(request)

    # Default / Admin / Hospital Operations Dashboard
    total_patients = Patient.objects.filter(is_active=True).count()
    today_appointments = Appointment.objects.filter(appointment_date=today).count()
    today_admissions = InpatientAdmission.objects.filter(admission_date__date=today).count()
    
    total_beds = Bed.objects.count()
    occupied_beds = Bed.objects.filter(status=Bed.Status.OCCUPIED).count()
    available_beds = Bed.objects.filter(status=Bed.Status.AVAILABLE).count()
    bed_occupancy_rate = round((occupied_beds / total_beds * 100) if total_beds > 0 else 0, 1)

    doctors_on_duty = DoctorProfile.objects.filter(is_on_duty=True).count()
    pending_labs = LabOrder.objects.filter(status__in=['REQUESTED', 'SAMPLE_COLLECTED', 'IN_PROCESSING']).count()
    
    # Financial KPI
    today_revenue = Payment.objects.filter(payment_date__date=today).aggregate(Sum('amount'))['amount__sum'] or 0
    monthly_revenue = Payment.objects.filter(payment_date__month=today.month, payment_date__year=today.year).aggregate(Sum('amount'))['amount__sum'] or 0

    # Low Stock & Expiring Medicines
    low_stock_medicines = Medicine.objects.filter(stock_quantity__lte=F('minimum_stock_level'), is_active=True)[:5]
    expiring_medicines = Medicine.objects.filter(expiry_date__lte=today + datetime.timedelta(days=60), is_active=True)[:5]

    # Recent Records
    recent_appointments = Appointment.objects.select_related('patient', 'doctor__user', 'department').order_by('-created_at')[:6]
    recent_admissions = InpatientAdmission.objects.select_related('patient', 'bed__ward', 'doctor__user').filter(status__in=['ADMITTED', 'CRITICAL', 'STABLE'])[:5]
    recent_emergency = EmergencyTriage.objects.select_related('patient', 'assigned_doctor__user').filter(status__in=['TRIAGED', 'IN_TREATMENT'])[:5]

    context = {
        'total_patients': total_patients,
        'today_appointments': today_appointments,
        'today_admissions': today_admissions,
        'total_beds': total_beds,
        'occupied_beds': occupied_beds,
        'available_beds': available_beds,
        'bed_occupancy_rate': bed_occupancy_rate,
        'doctors_on_duty': doctors_on_duty,
        'pending_labs': pending_labs,
        'today_revenue': today_revenue,
        'monthly_revenue': monthly_revenue,
        'low_stock_medicines': low_stock_medicines,
        'expiring_medicines': expiring_medicines,
        'recent_appointments': recent_appointments,
        'recent_admissions': recent_admissions,
        'recent_emergency': recent_emergency,
    }
    return render(request, 'core/dashboard_admin.html', context)


@login_required
def doctor_dashboard(request):
    """Doctor Clinical Workbench."""
    doctor = getattr(request.user, 'doctor_profile', None)
    today = datetime.date.today()

    if not doctor:
        messages.warning(request, "Doctor profile not configured. Contact admin.")
        return redirect('accounts:profile')

    today_appointments = Appointment.objects.filter(
        doctor=doctor,
        appointment_date=today
    ).select_related('patient').order_by('appointment_time')

    active_queue = PatientQueue.objects.filter(
        doctor=doctor,
        status__in=['WAITING', 'CALLED', 'IN_CONSULTATION']
    ).select_related('appointment__patient').order_by('token_number')

    recent_consultations = OPDConsultation.objects.filter(doctor=doctor).select_related('patient').order_by('-consultation_date')[:6]
    my_inpatient_cases = InpatientAdmission.objects.filter(doctor=doctor, status__in=['ADMITTED', 'CRITICAL', 'STABLE']).select_related('patient', 'bed__ward')

    context = {
        'doctor': doctor,
        'today_appointments': today_appointments,
        'active_queue': active_queue,
        'recent_consultations': recent_consultations,
        'my_inpatient_cases': my_inpatient_cases,
        'today_total': today_appointments.count(),
        'pending_count': today_appointments.filter(status__in=['CONFIRMED', 'CHECKED_IN']).count(),
        'completed_count': today_appointments.filter(status='COMPLETED').count(),
    }
    return render(request, 'core/dashboard_doctor.html', context)


@login_required
def nurse_dashboard(request):
    """Nurse Ward Station Dashboard."""
    occupied_beds = Bed.objects.filter(status=Bed.Status.OCCUPIED).select_related('ward', 'room')
    admitted_patients = InpatientAdmission.objects.filter(status__in=['ADMITTED', 'CRITICAL', 'STABLE']).select_related('patient', 'bed__ward', 'doctor__user')
    recent_vitals = VitalSigns.objects.select_related('patient', 'recorded_by').order_by('-recorded_at')[:8]
    emergency_cases = EmergencyTriage.objects.filter(status__in=['TRIAGED', 'IN_TREATMENT']).select_related('patient')

    context = {
        'occupied_beds': occupied_beds,
        'admitted_patients': admitted_patients,
        'recent_vitals': recent_vitals,
        'emergency_cases': emergency_cases,
    }
    return render(request, 'core/dashboard_nurse.html', context)


@login_required
def receptionist_dashboard(request):
    """Reception & Front Desk Token Board."""
    today = datetime.date.today()
    today_appointments = Appointment.objects.filter(appointment_date=today).select_related('patient', 'doctor__user', 'department').order_by('appointment_time')
    waiting_queue = PatientQueue.objects.filter(status='WAITING').select_related('appointment__patient', 'doctor__user')
    available_beds = Bed.objects.filter(status=Bed.Status.AVAILABLE).count()

    context = {
        'today_appointments': today_appointments,
        'waiting_queue': waiting_queue,
        'available_beds': available_beds,
    }
    return render(request, 'core/dashboard_reception.html', context)


@login_required
def pharmacist_dashboard(request):
    """Pharmacy POS & Stock Dashboard."""
    today = datetime.date.today()
    low_stock = Medicine.objects.filter(stock_quantity__lte=F('minimum_stock_level'), is_active=True)
    expiring_soon = Medicine.objects.filter(expiry_date__lte=today + datetime.timedelta(days=60), is_active=True)
    today_sales = MedicineSale.objects.filter(sale_date__date=today).select_related('patient', 'dispensed_by')
    total_sales_amount = today_sales.aggregate(Sum('net_amount'))['net_amount__sum'] or 0

    context = {
        'low_stock': low_stock,
        'expiring_soon': expiring_soon,
        'today_sales': today_sales,
        'total_sales_amount': total_sales_amount,
    }
    return render(request, 'core/dashboard_pharmacist.html', context)


@login_required
def laboratory_dashboard(request):
    """Diagnostic Lab Workbench."""
    pending_orders = LabOrder.objects.filter(status__in=['REQUESTED', 'SAMPLE_COLLECTED', 'IN_PROCESSING']).select_related('patient', 'doctor__user')
    recent_radiology = RadiologyOrder.objects.filter(status__in=['REQUESTED', 'PERFORMED']).select_related('patient', 'doctor__user')

    context = {
        'pending_orders': pending_orders,
        'recent_radiology': recent_radiology,
    }
    return render(request, 'core/dashboard_lab.html', context)


@login_required
def accountant_dashboard(request):
    """Billing & Accounting Dashboard."""
    today = datetime.date.today()
    unpaid_invoices = Invoice.objects.filter(status__in=['ISSUED', 'PARTIALLY_PAID', 'OVERDUE']).select_related('patient')
    recent_payments = Payment.objects.filter(payment_date__date=today).select_related('patient', 'invoice')
    today_revenue = recent_payments.aggregate(Sum('amount'))['amount__sum'] or 0

    context = {
        'unpaid_invoices': unpaid_invoices,
        'recent_payments': recent_payments,
        'today_revenue': today_revenue,
    }
    return render(request, 'core/dashboard_accountant.html', context)


@login_required
def patient_dashboard(request):
    """Patient Portal Dashboard."""
    patient = getattr(request.user, 'patient_profile', None)
    if not patient:
        patient = Patient.objects.filter(user=request.user).first()

    if not patient:
        messages.info(request, "Patient profile record not linked. Please register your details.")
        return redirect('patients:patient_create')

    upcoming_appointments = Appointment.objects.filter(
        patient=patient,
        appointment_date__gte=datetime.date.today()
    ).exclude(status='CANCELLED').select_related('doctor__user', 'department')

    my_prescriptions = Prescription.objects.filter(patient=patient).select_related('doctor__user')[:5]
    my_lab_orders = LabOrder.objects.filter(patient=patient).select_related('doctor__user')[:5]
    my_invoices = Invoice.objects.filter(patient=patient)[:5]
    my_timeline = patient.timeline_events.all()[:6]

    context = {
        'patient': patient,
        'upcoming_appointments': upcoming_appointments,
        'my_prescriptions': my_prescriptions,
        'my_lab_orders': my_lab_orders,
        'my_invoices': my_invoices,
        'my_timeline': my_timeline,
    }
    return render(request, 'core/dashboard_patient.html', context)


@login_required
def global_search_view(request):
    """Unified search across clinical and operational records."""
    q = request.GET.get('q', '').strip()
    patients = []
    doctors = []
    medicines = []
    tests = []
    invoices = []

    if q:
        patients = Patient.objects.filter(
            Q(mrn__icontains=q) | Q(first_name__icontains=q) | Q(last_name__icontains=q) | Q(phone__icontains=q)
        )[:10]

        doctors = DoctorProfile.objects.filter(
            Q(user__first_name__icontains=q) | Q(user__last_name__icontains=q) | Q(specialization__icontains=q)
        )[:10]

        medicines = Medicine.objects.filter(
            Q(name__icontains=q) | Q(generic_name__icontains=q)
        )[:10]

        tests = LabTest.objects.filter(
            Q(name__icontains=q) | Q(code__icontains=q)
        )[:10]

        invoices = Invoice.objects.filter(
            Q(invoice_number__icontains=q) | Q(patient__first_name__icontains=q) | Q(patient__last_name__icontains=q)
        )[:10]

    context = {
        'q': q,
        'patients': patients,
        'doctors': doctors,
        'medicines': medicines,
        'tests': tests,
        'invoices': invoices,
    }
    return render(request, 'core/search_results.html', context)


@admin_required
def audit_logs_view(request):
    """System Audit Log Trail."""
    action_filter = request.GET.get('action', '')
    module_filter = request.GET.get('module', '')

    logs = AuditLog.objects.all().select_related('user', 'hospital')
    if action_filter:
        logs = logs.filter(action=action_filter)
    if module_filter:
        logs = logs.filter(module__icontains=module_filter)

    logs = logs[:100]  # Paginated limit

    return render(request, 'core/audit_logs.html', {
        'logs': logs,
        'action_filter': action_filter,
        'module_filter': module_filter,
        'action_choices': AuditLog.ACTION_CHOICES,
    })


@admin_required
def settings_view(request):
    """Hospital settings and branch configuration."""
    hospital = Hospital.objects.filter(is_main_branch=True).first() or Hospital.objects.first()
    if request.method == 'POST':
        if hospital:
            hospital.name = request.POST.get('name', hospital.name)
            hospital.tagline = request.POST.get('tagline', hospital.tagline)
            hospital.phone = request.POST.get('phone', hospital.phone)
            hospital.email = request.POST.get('email', hospital.email)
            hospital.address = request.POST.get('address', hospital.address)
            hospital.license_number = request.POST.get('license_number', hospital.license_number)
            hospital.save()
            messages.success(request, "Hospital settings updated successfully.")
        return redirect('core:settings_view')

    all_branches = Hospital.objects.all()
    return render(request, 'core/settings.html', {'hospital': hospital, 'all_branches': all_branches})


# ─── Custom HTTP Error Handlers ─────────────────────────────────────────────

def error_400(request, exception=None):
    return render(request, 'errors/400.html', status=400)


def error_403(request, exception=None):
    return render(request, 'errors/403.html', status=403)


def error_404(request, exception=None):
    return render(request, 'errors/404.html', status=404)


def error_500(request):
    return render(request, 'errors/500.html', status=500)

