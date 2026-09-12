from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

app_name = 'api'

router = DefaultRouter()
router.register(r'patients', views.PatientViewSet, basename='patient')
router.register(r'doctors', views.DoctorViewSet, basename='doctor')
router.register(r'appointments', views.AppointmentViewSet, basename='appointment')
router.register(r'invoices', views.InvoiceViewSet, basename='invoice')
router.register(r'medicines', views.MedicineViewSet, basename='medicine')
router.register(r'lab-orders', views.LabOrderViewSet, basename='laborder')

urlpatterns = [
    path('', include(router.urls)),
    path('dashboard-stats/', views.dashboard_stats_api, name='dashboard_stats'),
    path('auth/', include('rest_framework.urls', namespace='rest_framework')),
]
