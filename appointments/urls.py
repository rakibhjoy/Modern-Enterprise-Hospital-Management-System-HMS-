from django.urls import path
from . import views

app_name = 'appointments'

urlpatterns = [
    path('', views.appointment_list_view, name='appointment_list'),
    path('book/', views.appointment_create_view, name='appointment_create'),
    path('<int:appointment_id>/checkin/', views.appointment_checkin_view, name='appointment_checkin'),
    path('<int:appointment_id>/cancel/', views.appointment_cancel_view, name='appointment_cancel'),
    path('queue/', views.live_queue_view, name='live_queue'),
    path('queue/<int:queue_id>/update/<str:next_status>/', views.queue_call_next_view, name='queue_call_next'),
]
