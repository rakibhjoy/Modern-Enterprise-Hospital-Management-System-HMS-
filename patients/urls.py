from django.urls import path
from . import views

app_name = 'patients'

urlpatterns = [
    path('', views.patient_list_view, name='patient_list'),
    path('register/', views.patient_create_view, name='patient_create'),
    path('my-profile/', views.my_profile_view, name='my_profile'),
    path('<str:mrn>/', views.patient_detail_view, name='patient_detail'),
    path('<str:mrn>/edit/', views.patient_edit_view, name='patient_edit'),
    path('<str:mrn>/upload-document/', views.patient_document_upload_view, name='patient_document_upload'),
    path('<str:mrn>/print/', views.patient_print_profile_view, name='patient_print'),
]
