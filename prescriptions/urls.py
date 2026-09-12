from django.urls import path
from . import views

app_name = 'prescriptions'

urlpatterns = [
    path('', views.prescription_list_view, name='prescription_list'),
    path('create/', views.prescription_create_view, name='prescription_create'),
    path('<str:prescription_number>/', views.prescription_detail_view, name='prescription_detail'),
]
