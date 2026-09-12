from rest_framework import serializers
from accounts.models import User
from patients.models import Patient
from doctors.models import DoctorProfile
from appointments.models import Appointment
from billing.models import Invoice, Payment
from laboratory.models import LabOrder
from pharmacy.models import Medicine


class UserSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(source='get_full_name', read_only=True)

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'full_name', 'role', 'is_active']


class PatientSerializer(serializers.ModelSerializer):
    age = serializers.IntegerField(read_only=True)
    full_name = serializers.CharField(read_only=True)

    class Meta:
        model = Patient
        fields = [
            'id', 'mrn', 'full_name', 'first_name', 'last_name', 'date_of_birth', 'age',
            'gender', 'blood_group', 'phone', 'email', 'known_allergies', 'chronic_conditions',
            'emergency_contact_name', 'emergency_contact_phone', 'created_at',
        ]
        read_only_fields = ['mrn', 'created_at']


class DoctorSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)
    department_name = serializers.CharField(source='department.name', read_only=True)

    class Meta:
        model = DoctorProfile
        fields = ['id', 'full_name', 'specialization', 'qualification', 'license_number',
                  'experience_years', 'consultation_fee', 'department_name', 'is_available']


class AppointmentSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source='patient.full_name', read_only=True)
    patient_mrn = serializers.CharField(source='patient.mrn', read_only=True)
    doctor_name = serializers.CharField(source='doctor.full_name', read_only=True)

    class Meta:
        model = Appointment
        fields = [
            'id', 'appointment_number', 'token_number',
            'patient_name', 'patient_mrn', 'doctor_name',
            'appointment_date', 'appointment_time', 'status', 'priority',
            'appointment_type', 'reason_for_visit',
        ]


class InvoiceSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source='patient.full_name', read_only=True)
    patient_mrn = serializers.CharField(source='patient.mrn', read_only=True)

    class Meta:
        model = Invoice
        fields = [
            'id', 'invoice_number', 'patient_name', 'patient_mrn',
            'invoice_date', 'total_amount', 'paid_amount', 'balance_due', 'status',
        ]


class MedicineSerializer(serializers.ModelSerializer):
    is_low_stock = serializers.BooleanField(read_only=True)
    is_expired = serializers.BooleanField(read_only=True)

    class Meta:
        model = Medicine
        fields = [
            'id', 'name', 'generic_name', 'strength', 'dosage_form',
            'stock_quantity', 'minimum_stock_level', 'selling_price',
            'expiry_date', 'is_low_stock', 'is_expired',
        ]


class LabOrderSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source='patient.full_name', read_only=True)
    doctor_name = serializers.CharField(source='doctor.full_name', read_only=True)

    class Meta:
        model = LabOrder
        fields = [
            'id', 'order_number', 'patient_name', 'doctor_name',
            'order_date', 'status', 'total_cost',
        ]
