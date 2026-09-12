from django.urls import path
from . import views

app_name = 'pharmacy'

urlpatterns = [
    path('', views.medicine_list_view, name='medicine_list'),
    path('add/', views.medicine_create_view, name='medicine_create'),
    path('<int:medicine_id>/edit/', views.medicine_edit_view, name='medicine_edit'),
    path('dispense/', views.dispense_view, name='dispense'),
    path('sales/', views.sales_list_view, name='sales_list'),
]
