import csv
import datetime
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.db.models import Sum, Count, Q
from billing.models import Invoice, Payment
from patients.models import Patient
from appointments.models import Appointment
from clinical.models import OPDConsultation, InpatientAdmission
from laboratory.models import LabOrder
from pharmacy.models import MedicineSale
from accounts.decorators import admin_required, accountant_required


@login_required
def report_overview_view(request):
    """Executive financial and clinical KPI overview report."""
    today = datetime.date.today()
    month_start = today.replace(day=1)
    year_start = today.replace(month=1, day=1)

    # Financial KPIs
    total_revenue = Payment.objects.aggregate(Sum('amount'))['amount__sum'] or 0
    monthly_revenue = Payment.objects.filter(payment_date__date__gte=month_start).aggregate(Sum('amount'))['amount__sum'] or 0
    outstanding_balance = Invoice.objects.filter(status__in=['UNPAID', 'PARTIALLY_PAID']).aggregate(Sum('balance_due'))['balance_due__sum'] or 0

    # Clinical KPIs
    total_patients = Patient.objects.count()
    new_patients_this_month = Patient.objects.filter(created_at__date__gte=month_start).count()
    total_appointments = Appointment.objects.count()
    opd_this_month = OPDConsultation.objects.filter(consultation_date__date__gte=month_start).count()
    active_admissions = InpatientAdmission.objects.filter(status='ADMITTED').count()
    lab_orders_this_month = LabOrder.objects.filter(order_date__date__gte=month_start).count()

    # Monthly revenue chart data (last 6 months)
    monthly_data = []
    for i in range(5, -1, -1):
        d = today - datetime.timedelta(days=30 * i)
        m_start = d.replace(day=1)
        m_end = (m_start.replace(month=m_start.month % 12 + 1, day=1) if m_start.month < 12 else m_start.replace(year=m_start.year + 1, month=1, day=1))
        revenue = Payment.objects.filter(payment_date__date__gte=m_start, payment_date__date__lt=m_end).aggregate(Sum('amount'))['amount__sum'] or 0
        monthly_data.append({'month': m_start.strftime('%b %Y'), 'revenue': float(revenue)})

    context = {
        'total_revenue': total_revenue,
        'monthly_revenue': monthly_revenue,
        'outstanding_balance': outstanding_balance,
        'total_patients': total_patients,
        'new_patients_this_month': new_patients_this_month,
        'total_appointments': total_appointments,
        'opd_this_month': opd_this_month,
        'active_admissions': active_admissions,
        'lab_orders_this_month': lab_orders_this_month,
        'monthly_data': monthly_data,
    }
    return render(request, 'reports/report_overview.html', context)


@login_required
def export_patients_csv_view(request):
    """Export patient registry as downloadable CSV."""
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="patients_{datetime.date.today()}.csv"'

    writer = csv.writer(response)
    writer.writerow(['MRN', 'Full Name', 'Date of Birth', 'Age', 'Gender', 'Blood Group',
                     'Phone', 'Email', 'National ID', 'Known Allergies', 'Emergency Contact', 'Registration Date'])

    patients = Patient.objects.all().order_by('mrn')
    for p in patients:
        writer.writerow([
            p.mrn, p.full_name, p.date_of_birth, p.age,
            p.get_gender_display(), p.get_blood_group_display(),
            p.phone, p.email, p.national_id or '',
            p.known_allergies or 'None', p.emergency_contact_name,
            p.created_at.strftime('%Y-%m-%d'),
        ])

    return response


@login_required
def export_invoices_csv_view(request):
    """Export billing invoices as downloadable CSV."""
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="invoices_{datetime.date.today()}.csv"'

    writer = csv.writer(response)
    writer.writerow(['Invoice #', 'Patient', 'MRN', 'Invoice Date', 'Total Amount',
                     'Paid Amount', 'Balance Due', 'Status'])

    invoices = Invoice.objects.select_related('patient').all().order_by('-invoice_date')
    for inv in invoices:
        writer.writerow([
            inv.invoice_number, inv.patient.full_name, inv.patient.mrn,
            inv.invoice_date, f'{inv.total_amount:.2f}',
            f'{inv.paid_amount:.2f}', f'{inv.balance_due:.2f}',
            inv.get_status_display(),
        ])

    return response
