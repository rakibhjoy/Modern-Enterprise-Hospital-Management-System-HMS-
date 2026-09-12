"""
URL configuration for the Hospital Management System.
Includes all 15 modular apps + DRF API + media/static file handling.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    # Django admin
    path('admin/', admin.site.urls),

    # Core: Dashboard, search, audit logs, settings
    path('', include('core.urls', namespace='core')),

    # Accounts: Login, logout, profile, user management
    path('accounts/', include('accounts.urls', namespace='accounts')),

    # Departments: Department list, detail, bed grid
    path('departments/', include('departments.urls', namespace='departments')),

    # Doctors: Directory, profiles, schedules
    path('doctors/', include('doctors.urls', namespace='doctors')),

    # Patients: Registration, detail, documents, print
    path('patients/', include('patients.urls', namespace='patients')),

    # Appointments: Booking, live queue, check-in
    path('appointments/', include('appointments.urls', namespace='appointments')),

    # Clinical: OPD, vitals, IPD admissions, emergency triage
    path('clinical/', include('clinical.urls', namespace='clinical')),

    # Prescriptions: Rx builder, detail, print
    path('prescriptions/', include('prescriptions.urls', namespace='prescriptions')),

    # Pharmacy: Inventory, dispensing POS, sales log
    path('pharmacy/', include('pharmacy.urls', namespace='pharmacy')),

    # Laboratory: Lab orders, result entry, radiology
    path('laboratory/', include('laboratory.urls', namespace='laboratory')),

    # Billing: Invoices, payments, print receipts
    path('billing/', include('billing.urls', namespace='billing')),

    # Staff HR: Directory, attendance, leave management
    path('staff/', include('staff.urls', namespace='staff')),

    # Notifications: Inbox, mark-read
    path('notifications/', include('notifications.urls', namespace='notifications')),

    # Reports: KPI overview, CSV exports
    path('reports/', include('reports.urls', namespace='reports')),

    # REST Framework API v1
    path('api/v1/', include('api.urls', namespace='api')),
]

# Media files (uploaded patient documents, scan images, etc.)
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

# Custom error handlers
handler400 = 'core.views.error_400'
handler403 = 'core.views.error_403'
handler404 = 'core.views.error_404'
handler500 = 'core.views.error_500'
