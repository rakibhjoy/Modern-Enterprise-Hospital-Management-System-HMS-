from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Department, Ward, Room, Bed
from accounts.decorators import clinical_required, admin_required


@login_required
def department_list_view(request):
    """List of hospital clinical and specialty departments."""
    departments = Department.objects.filter(is_active=True).prefetch_related('doctors', 'wards__beds')
    return render(request, 'departments/department_list.html', {'departments': departments})


@login_required
def department_detail_view(request, code):
    """Department clinical detail, doctors, and rooms."""
    department = get_object_or_404(
        Department.objects.prefetch_related('doctors__user', 'rooms', 'wards__beds'),
        code=code
    )
    return render(request, 'departments/department_detail.html', {'department': department})


@login_required
def bed_grid_view(request):
    """Interactive visual bed and ward layout with live status badges."""
    ward_filter = request.GET.get('ward')
    status_filter = request.GET.get('status')

    wards = Ward.objects.filter(is_active=True).prefetch_related('beds__room')
    
    beds = Bed.objects.all().select_related('ward', 'room')
    if ward_filter:
        beds = beds.filter(ward_id=ward_filter)
    if status_filter:
        beds = beds.filter(status=status_filter)

    total_beds = Bed.objects.count()
    available_beds = Bed.objects.filter(status=Bed.Status.AVAILABLE).count()
    occupied_beds = Bed.objects.filter(status=Bed.Status.OCCUPIED).count()
    reserved_beds = Bed.objects.filter(status=Bed.Status.RESERVED).count()
    cleaning_beds = Bed.objects.filter(status=Bed.Status.CLEANING).count()
    maintenance_beds = Bed.objects.filter(status=Bed.Status.MAINTENANCE).count()

    context = {
        'wards': wards,
        'beds': beds,
        'ward_filter': ward_filter,
        'status_filter': status_filter,
        'total_beds': total_beds,
        'available_beds': available_beds,
        'occupied_beds': occupied_beds,
        'reserved_beds': reserved_beds,
        'cleaning_beds': cleaning_beds,
        'maintenance_beds': maintenance_beds,
        'bed_statuses': Bed.Status.choices,
    }
    return render(request, 'departments/bed_grid.html', context)


@login_required
def bed_status_update_view(request, bed_id):
    """Update bed occupancy / housekeeping status."""
    bed = get_object_or_404(Bed, id=bed_id)
    if request.method == 'POST':
        new_status = request.POST.get('status')
        if new_status in Bed.Status.values:
            bed.status = new_status
            bed.save()
            messages.success(request, f"Bed {bed.bed_number} status updated to {bed.get_status_display()}.")
    return redirect('departments:bed_grid')
