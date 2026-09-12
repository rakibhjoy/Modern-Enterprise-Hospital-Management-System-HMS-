from django.urls import path
from . import views

app_name = 'billing'

urlpatterns = [
    path('', views.invoice_list_view, name='invoice_list'),
    path('create/', views.invoice_create_view, name='invoice_create'),
    path('<str:invoice_number>/', views.invoice_detail_view, name='invoice_detail'),
    path('<str:invoice_number>/pay/', views.payment_create_view, name='payment_create'),
    path('<str:invoice_number>/print/', views.invoice_print_view, name='invoice_print'),
]
