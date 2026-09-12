import datetime
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from django.core.paginator import Paginator
from .models import StaffProfile, StaffAttendance, LeaveRequest, Designation
from .forms import StaffProfileForm, StaffAttendanceForm, LeaveRequestForm
from accounts.decorators import admin_required


@login_required
def staff_list_view(request):
    """Directory of hospital staff employees."""
    search_query = request.GET.get('q', '').strip()
    dept_filter = request.GET.get('department', '')

    staff_members = StaffProfile.objects.all().select_related('user', 'designation', 'department')

    if search_query:
        staff_members = staff_members.filter(
            Q(employee_id__icontains=search_query) |
            Q(user__first_name__icontains=search_query) |
            Q(user__last_name__icontains=search_query) |
            Q(designation__title__icontains=search_query)
        )

    if dept_filter:
        staff_members = staff_members.filter(department_id=dept_filter)

    paginator = Paginator(staff_members, 15)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'staff/staff_list.html', {'page_obj': page_obj, 'search_query': search_query})


@login_required
def attendance_view(request):
    """Daily staff attendance tracker."""
    today = datetime.date.today()
    attendance_records = StaffAttendance.objects.filter(date=today).select_related('staff__user', 'staff__designation')

    if request.method == 'POST':
        form = StaffAttendanceForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Attendance logged.")
            return redirect('staff:attendance')
    else:
        form = StaffAttendanceForm(initial={'date': today, 'clock_in': datetime.datetime.now().strftime('%H:%M')})

    return render(request, 'staff/attendance_list.html', {
        'attendance_records': attendance_records,
        'form': form,
        'today': today,
    })


@login_required
def leave_requests_view(request):
    """Staff leave applications and approvals."""
    leave_requests = LeaveRequest.objects.all().select_related('staff__user', 'approved_by').order_by('-created_at')

    if request.method == 'POST':
        form = LeaveRequestForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Leave request submitted.")
            return redirect('staff:leave_requests')
    else:
        form = LeaveRequestForm()

    return render(request, 'staff/leave_list.html', {
        'leave_requests': leave_requests,
        'form': form,
    })


@admin_required
def leave_action_view(request, leave_id, action):
    """Approve or reject staff leave request."""
    leave = get_object_or_404(LeaveRequest, id=leave_id)
    if action == 'approve':
        leave.status = 'APPROVED'
        leave.approved_by = request.user
        leave.save()
        messages.success(request, f"Leave request for {leave.staff.user.get_full_name()} approved.")
    elif action == 'reject':
        leave.status = 'REJECTED'
        leave.approved_by = request.user
        leave.save()
        messages.info(request, f"Leave request for {leave.staff.user.get_full_name()} rejected.")

    return redirect('staff:leave_requests')
