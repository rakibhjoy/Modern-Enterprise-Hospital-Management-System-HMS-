import datetime
from django.db import models
from django.conf import settings
from core.models import TimeStampedModel
from departments.models import Department


class Designation(TimeStampedModel):
    """Staff job titles and organizational hierarchy."""
    title = models.CharField(max_length=150, unique=True)
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, blank=True, related_name='designations')
    description = models.TextField(blank=True)

    class Meta:
        ordering = ['title']

    def __str__(self):
        return self.title


class StaffProfile(TimeStampedModel):
    """Hospital employee profile and employment details."""
    EMPLOYMENT_TYPES = [
        ('FULL_TIME', 'Full Time Employee'),
        ('PART_TIME', 'Part Time Employee'),
        ('CONTRACT', 'Contractual'),
        ('LOCUM', 'Locum / Visiting'),
        ('INTERN', 'Intern / Trainee'),
    ]

    STATUS_CHOICES = [
        ('ACTIVE', 'Active Duty'),
        ('ON_LEAVE', 'On Leave'),
        ('RESIGNED', 'Resigned'),
        ('TERMINATED', 'Terminated'),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='staff_profile'
    )
    employee_id = models.CharField(max_length=30, unique=True, db_index=True)
    designation = models.ForeignKey(Designation, on_delete=models.SET_NULL, null=True, related_name='staff_members')
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, related_name='staff_members')
    employment_type = models.CharField(max_length=20, choices=EMPLOYMENT_TYPES, default='FULL_TIME')
    date_of_joining = models.DateField(default=datetime.date.today)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='ACTIVE')
    qualification = models.CharField(max_length=200, blank=True)
    emergency_contact_name = models.CharField(max_length=150, blank=True)
    emergency_contact_phone = models.CharField(max_length=30, blank=True)

    class Meta:
        ordering = ['employee_id']

    def __str__(self):
        return f"{self.employee_id} - {self.user.get_full_name()} ({self.designation.title if self.designation else 'Staff'})"


class StaffAttendance(TimeStampedModel):
    """Daily staff attendance and shift clock records."""
    ATTENDANCE_STATUS = [
        ('PRESENT', 'Present / On Duty'),
        ('LATE', 'Late Arrival'),
        ('ABSENT', 'Absent'),
        ('HALF_DAY', 'Half Day'),
        ('ON_LEAVE', 'Approved Leave'),
    ]

    staff = models.ForeignKey(StaffProfile, on_delete=models.CASCADE, related_name='attendance_records')
    date = models.DateField(default=datetime.date.today, db_index=True)
    clock_in = models.TimeField(null=True, blank=True)
    clock_out = models.TimeField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=ATTENDANCE_STATUS, default='PRESENT')
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-date']
        unique_together = ['staff', 'date']

    def __str__(self):
        return f"{self.staff.user.get_full_name()} - {self.date} ({self.status})"


class LeaveRequest(TimeStampedModel):
    """Staff vacation, medical, and personal leave requests."""
    LEAVE_TYPES = [
        ('ANNUAL', 'Annual / Vacation Leave'),
        ('SICK', 'Medical / Sick Leave'),
        ('CASUAL', 'Casual Leave'),
        ('MATERNITY', 'Maternity / Paternity Leave'),
        ('EMERGENCY', 'Emergency Leave'),
        ('UNPAID', 'Unpaid Leave'),
    ]

    STATUS_CHOICES = [
        ('PENDING', 'Pending Approval'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
        ('CANCELLED', 'Cancelled'),
    ]

    staff = models.ForeignKey(StaffProfile, on_delete=models.CASCADE, related_name='leave_requests')
    leave_type = models.CharField(max_length=20, choices=LEAVE_TYPES, default='ANNUAL')
    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_leaves'
    )
    admin_remarks = models.TextField(blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.staff.user.get_full_name()} - {self.leave_type} ({self.start_date} to {self.end_date})"
