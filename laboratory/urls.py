from django.urls import path
from . import views

app_name = 'laboratory'

urlpatterns = [
    path('', views.lab_order_list_view, name='lab_order_list'),
    path('order/', views.lab_order_create_view, name='lab_order_create'),
    path('orders/<str:order_number>/', views.lab_order_detail_view, name='lab_order_detail'),
    path('orders/<str:order_number>/print/', views.lab_report_print_view, name='lab_report_print'),
    path('items/<int:item_id>/save-result/', views.lab_result_save_view, name='lab_result_save'),
    path('radiology/', views.radiology_list_view, name='radiology_list'),
    path('radiology/order/', views.radiology_create_view, name='radiology_create'),
]
