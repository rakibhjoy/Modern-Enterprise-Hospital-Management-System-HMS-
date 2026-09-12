import datetime
from rest_framework import viewsets, permissions, filters
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from django.db.models import Sum, Count, Q
from django.db.models.functions import TruncDate
from patients.models import Patient
from doctors.models import DoctorProfile
from appointments.models import Appointment
from billing.models import Invoice, Payment
from laboratory.models import LabOrder
from pharmacy.models import Medicine
from departments.models import Bed
from .serializers import (
    PatientSerializer, DoctorSerializer, AppointmentSerializer,
    InvoiceSerializer, MedicineSerializer, LabOrderSerializer,
)


class PatientViewSet(viewsets.ReadOnlyModelViewSet):
    """Read-only API endpoint for patients."""
    queryset = Patient.objects.all().order_by('-created_at')
    serializer_class = PatientSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['mrn', 'first_name', 'last_name', 'phone']
    ordering_fields = ['created_at', 'first_name']


class DoctorViewSet(viewsets.ReadOnlyModelViewSet):
    """Read-only API endpoint for doctors."""
    queryset = DoctorProfile.objects.filter(user__is_active=True)
    serializer_class = DoctorSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [filters.SearchFilter]
    search_fields = ['user__first_name', 'user__last_name', 'specialization', 'license_number']


class AppointmentViewSet(viewsets.ReadOnlyModelViewSet):
    """Read-only API endpoint for appointments."""
    queryset = Appointment.objects.all().order_by('-appointment_date')
    serializer_class = AppointmentSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['appointment_number', 'patient__mrn', 'patient__first_name']
    ordering_fields = ['appointment_date']


class InvoiceViewSet(viewsets.ReadOnlyModelViewSet):
    """Read-only API endpoint for invoices."""
    queryset = Invoice.objects.all().order_by('-invoice_date')
    serializer_class = InvoiceSerializer
    permission_classes = [permissions.IsAuthenticated]


class MedicineViewSet(viewsets.ReadOnlyModelViewSet):
    """Read-only API endpoint for pharmaceutical inventory."""
    queryset = Medicine.objects.filter(is_active=True).order_by('name')
    serializer_class = MedicineSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [filters.SearchFilter]
    search_fields = ['name', 'generic_name', 'batch_number']


class LabOrderViewSet(viewsets.ReadOnlyModelViewSet):
    """Read-only API endpoint for lab orders."""
    queryset = LabOrder.objects.all().order_by('-order_date')
    serializer_class = LabOrderSerializer
    permission_classes = [permissions.IsAuthenticated]


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def dashboard_stats_api(request):
    """JSON API for live dashboard KPI metrics used by Chart.js."""
    today = datetime.date.today()
    month_start = today.replace(day=1)

    bed_stats = {
        'available': Bed.objects.filter(status='AVAILABLE').count(),
        'occupied': Bed.objects.filter(status='OCCUPIED').count(),
        'reserved': Bed.objects.filter(status='RESERVED').count(),
        'total': Bed.objects.count(),
    }

    daily_appts = []
    for i in range(6, -1, -1):
        d = today - datetime.timedelta(days=i)
        count = Appointment.objects.filter(appointment_date=d).count()
        daily_appts.append({'date': d.strftime('%a %d'), 'count': count})

    monthly_revenue = Payment.objects.filter(
        payment_date__date__gte=month_start
    ).aggregate(Sum('amount'))['amount__sum'] or 0

    return Response({
        'today': today.isoformat(),
        'total_patients': Patient.objects.count(),
        'today_appointments': Appointment.objects.filter(appointment_date=today).count(),
        'active_admissions': 0,  # InpatientAdmission.objects.filter(status='ADMITTED').count()
        'monthly_revenue': float(monthly_revenue),
        'bed_stats': bed_stats,
        'daily_appointments': daily_appts,
    })
