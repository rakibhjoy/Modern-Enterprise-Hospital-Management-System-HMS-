from django.urls import path
from . import views

app_name = 'departments'

urlpatterns = [
    path('', views.department_list_view, name='department_list'),
    path('beds/', views.bed_grid_view, name='bed_grid'),
    path('beds/<int:bed_id>/status/', views.bed_status_update_view, name='bed_status_update'),
    path('<str:code>/', views.department_detail_view, name='department_detail'),
]
