from django.urls import path
from . import views

app_name = 'reports'

urlpatterns = [
    path('', views.report_overview_view, name='report_overview'),
    path('export/patients/', views.export_patients_csv_view, name='export_patients'),
    path('export/invoices/', views.export_invoices_csv_view, name='export_invoices'),
]
