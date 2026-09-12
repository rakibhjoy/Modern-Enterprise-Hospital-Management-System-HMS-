from django.urls import path
from . import views

app_name = 'staff'

urlpatterns = [
    path('', views.staff_list_view, name='staff_list'),
    path('attendance/', views.attendance_view, name='attendance'),
    path('leaves/', views.leave_requests_view, name='leave_requests'),
    path('leaves/<int:leave_id>/<str:action>/', views.leave_action_view, name='leave_action'),
]
