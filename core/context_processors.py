from django.conf import settings
from .models import Hospital


def hospital_context(request):
    """Provides global branding, branch, and role context variables to all templates."""
    hospital = None
    if request.user.is_authenticated:
        hospital = getattr(request.user, 'hospital', None)

    if not hospital:
        # Fallback to main branch or first hospital
        hospital = Hospital.objects.filter(is_main_branch=True, is_active=True).first() or Hospital.objects.filter(is_active=True).first()

    unread_notifications_count = 0
    if request.user.is_authenticated:
        try:
            unread_notifications_count = request.user.notifications.filter(is_read=False).count()
        except Exception:
            unread_notifications_count = 0

    return {
        'HOSPITAL_NAME': getattr(hospital, 'name', getattr(settings, 'HOSPITAL_NAME', 'Apex Medical Center')),
        'HOSPITAL_TAGLINE': getattr(hospital, 'tagline', getattr(settings, 'HOSPITAL_TAGLINE', 'Healthcare Excellence')),
        'HOSPITAL_PHONE': getattr(hospital, 'phone', getattr(settings, 'HOSPITAL_PHONE', '+1-800-555-0199')),
        'HOSPITAL_EMAIL': getattr(hospital, 'email', getattr(settings, 'HOSPITAL_EMAIL', 'info@apexmedical.org')),
        'HOSPITAL_ADDRESS': getattr(hospital, 'address', getattr(settings, 'HOSPITAL_ADDRESS', 'Medical District')),
        'CURRENCY_SYMBOL': getattr(settings, 'CURRENCY_SYMBOL', '$'),
        'CURRENCY_CODE': getattr(settings, 'CURRENCY_CODE', 'USD'),
        'CURRENT_HOSPITAL': hospital,
        'UNREAD_NOTIFICATIONS_COUNT': unread_notifications_count,
        'APP_VERSION': '2.5.0 Enterprise',
    }
