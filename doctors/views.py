from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from .models import DoctorProfile, DoctorSchedule
from .forms import DoctorProfileForm, DoctorScheduleForm
from departments.models import Department
from accounts.decorators import admin_required


@login_required
def doctor_list_view(request):
    """Directory of all consultant physicians and specialists."""
    spec_filter = request.GET.get('specialization', '')
    dept_filter = request.GET.get('department', '')
    search_query = request.GET.get('q', '').strip()

    doctors = DoctorProfile.objects.filter(user__is_active=True).select_related('user', 'department', 'assigned_room')

    if spec_filter:
        doctors = doctors.filter(specialization=spec_filter)
    if dept_filter:
        doctors = doctors.filter(department_id=dept_filter)
    if search_query:
        doctors = doctors.filter(
            Q(user__first_name__icontains=search_query) |
            Q(user__last_name__icontains=search_query) |
            Q(qualification__icontains=search_query) |
            Q(license_number__icontains=search_query)
        )

    departments = Department.objects.filter(is_active=True)

    return render(request, 'doctors/doctor_list.html', {
        'doctors': doctors,
        'spec_filter': spec_filter,
        'dept_filter': dept_filter,
        'search_query': search_query,
        'specializations': DoctorProfile.SPECIALIZATIONS,
        'departments': departments,
    })


@login_required
def doctor_detail_view(request, doctor_id):
    """Doctor professional profile, credentials, and weekly schedules."""
    doctor = get_object_or_404(
        DoctorProfile.objects.select_related('user', 'department', 'assigned_room').prefetch_related('schedules'),
        id=doctor_id
    )
    schedules = doctor.schedules.filter(is_active=True)
    return render(request, 'doctors/doctor_detail.html', {'doctor': doctor, 'schedules': schedules})
