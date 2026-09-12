from django.urls import path
from . import views

app_name = 'clinical'

urlpatterns = [
    path('opd/', views.opd_list_view, name='opd_list'),
    path('opd/create/', views.opd_create_view, name='opd_create'),
    path('vitals/create/', views.vital_signs_create_view, name='vital_signs_create'),
    path('admissions/', views.admission_list_view, name='admission_list'),
    path('admissions/create/', views.admission_create_view, name='admission_create'),
    path('admissions/<str:admission_number>/discharge/', views.admission_discharge_view, name='admission_discharge'),
    path('emergency/', views.emergency_list_view, name='emergency_list'),
    path('emergency/create/', views.emergency_create_view, name='emergency_create'),
    path('certificates/create/', views.medical_certificate_create_view, name='medical_certificate_create'),
]
