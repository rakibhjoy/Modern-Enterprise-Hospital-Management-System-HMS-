from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages
from django.core.exceptions import PermissionDenied


def role_required(*allowed_roles):
    """
    Decorator that checks if the authenticated user has one of the allowed roles.
    Superusers always pass.
    """
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('accounts:login')

            if request.user.is_superuser:
                return view_func(request, *args, **kwargs)

            if request.user.role in allowed_roles:
                return view_func(request, *args, **kwargs)

            messages.error(request, "You do not have permission to access that healthcare module.")
            # Redirect to user's dedicated dashboard
            return redirect('core:dashboard')
        return _wrapped_view
    return decorator


def admin_required(view_func):
    """Restricts access to Super Admins and Hospital Admins."""
    return role_required('SUPER_ADMIN', 'HOSPITAL_ADMIN')(view_func)


def doctor_required(view_func):
    """Restricts access to Doctors and Hospital Admins."""
    return role_required('DOCTOR', 'SUPER_ADMIN', 'HOSPITAL_ADMIN')(view_func)


def nurse_required(view_func):
    """Restricts access to Nurses and Admins."""
    return role_required('NURSE', 'SUPER_ADMIN', 'HOSPITAL_ADMIN')(view_func)


def clinical_required(view_func):
    """Restricts access to all Clinical staff (Doctors, Nurses, Lab, Radiologists)."""
    return role_required('DOCTOR', 'NURSE', 'LAB_TECH', 'RADIOLOGIST', 'SUPER_ADMIN', 'HOSPITAL_ADMIN')(view_func)


def pharmacist_required(view_func):
    """Restricts access to Pharmacists and Admins."""
    return role_required('PHARMACIST', 'SUPER_ADMIN', 'HOSPITAL_ADMIN')(view_func)


def lab_required(view_func):
    """Restricts access to Lab technicians and Admins."""
    return role_required('LAB_TECH', 'SUPER_ADMIN', 'HOSPITAL_ADMIN')(view_func)


def accountant_required(view_func):
    """Restricts access to Accountants and Admins."""
    return role_required('ACCOUNTANT', 'SUPER_ADMIN', 'HOSPITAL_ADMIN')(view_func)


def reception_required(view_func):
    """Restricts access to Receptionists and Admins."""
    return role_required('RECEPTIONIST', 'SUPER_ADMIN', 'HOSPITAL_ADMIN')(view_func)
