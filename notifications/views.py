from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from .models import Notification


@login_required
def notification_center_view(request):
    """Notification inbox for the logged-in user."""
    notifications = Notification.objects.filter(recipient=request.user).order_by('-created_at')
    unread_count = notifications.filter(is_read=False).count()
    # Mark all as read on view
    notifications.filter(is_read=False).update(is_read=True)
    return render(request, 'notifications/notification_center.html', {
        'notifications': notifications,
        'unread_count': unread_count,
    })


@login_required
def notification_mark_read_view(request, notification_id):
    """Mark a single notification as read."""
    try:
        n = Notification.objects.get(id=notification_id, recipient=request.user)
        n.is_read = True
        n.save()
    except Notification.DoesNotExist:
        pass
    return redirect('notifications:notification_center')


@login_required
def notification_count_api(request):
    """JSON API returning unread notification count for navbar badge."""
    count = Notification.objects.filter(recipient=request.user, is_read=False).count()
    return JsonResponse({'unread_count': count})
