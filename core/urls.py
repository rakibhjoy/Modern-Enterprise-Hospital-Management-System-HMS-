from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    path('', views.dashboard_view, name='dashboard'),
    path('search/', views.global_search_view, name='global_search'),
    path('audit-logs/', views.audit_logs_view, name='audit_logs'),
    path('settings/', views.settings_view, name='settings_view'),
]
