import logging
from .models import AuditLog

logger = logging.getLogger(__name__)


def get_client_ip(request):
    """Retrieve client IP address from request."""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0].strip()
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


class AuditLogMiddleware:
    """Middleware that logs sensitive state-changing operations."""
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        # Log state mutations (POST, PUT, DELETE, PATCH) by authenticated users
        if request.user.is_authenticated and request.method in ('POST', 'PUT', 'DELETE', 'PATCH'):
            path = request.path
            # Filter out noisy endpoints like notification polls
            if not path.startswith('/static/') and not path.startswith('/media/') and not path.startswith('/notifications/check/'):
                try:
                    action = 'UPDATE'
                    if 'create' in path or 'add' in path or 'register' in path or 'book' in path:
                        action = 'CREATE'
                    elif 'delete' in path or 'remove' in path or 'cancel' in path:
                        action = 'DELETE'
                    elif 'dispense' in path:
                        action = 'DISPENSE'
                    elif 'admit' in path:
                        action = 'ADMIT'
                    elif 'discharge' in path:
                        action = 'DISCHARGE'
                    elif 'pay' in path or 'billing' in path or 'invoice' in path:
                        action = 'BILLING'

                    module = path.strip('/').split('/')[0] if path.strip('/') else 'home'

                    user_hospital = getattr(request.user, 'hospital', None)

                    AuditLog.objects.create(
                        user=request.user,
                        hospital=user_hospital,
                        action=action,
                        module=module.capitalize(),
                        object_repr=f"{request.method} {path}",
                        details=f"Status: {response.status_code}",
                        ip_address=get_client_ip(request),
                        user_agent=request.META.get('HTTP_USER_AGENT', '')[:250],
                    )
                except Exception as e:
                    logger.warning(f"Audit log recording error: {e}")

        return response
