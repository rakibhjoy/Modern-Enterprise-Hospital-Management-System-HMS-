from django.urls import path
from . import views

app_name = 'notifications'

urlpatterns = [
    path('', views.notification_center_view, name='notification_center'),
    path('<int:notification_id>/read/', views.notification_mark_read_view, name='mark_read'),
    path('count/', views.notification_count_api, name='count_api'),
]
