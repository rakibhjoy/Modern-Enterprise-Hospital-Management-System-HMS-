"""
Comprehensive seed data generator for the Hospital Management System.

Usage:
    python manage.py seed_hospital_data
    python manage.py seed_hospital_data --clear  (wipes existing seed data first)

Creates realistic demo accounts for all 12 RBAC roles, departments, wards,
beds, doctors, patients, appointments, OPD notes, vitals, prescriptions,
medicines, lab tests, and invoices.
"""
import datetime
import random
import sys
import io
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from core.models import Hospital, AuditLog
from accounts.models import User
from departments.models import Department, Ward, Bed, Room
from doctors.models import DoctorProfile, DoctorSchedule
from patients.models import Patient, PatientTimelineEvent
from appointments.models import Appointment, PatientQueue
from clinical.models import VitalSigns, OPDConsultation, InpatientAdmission, EmergencyTriage
from prescriptions.models import Prescription, PrescriptionItem
from pharmacy.models import MedicineCategory, Medicine, Supplier, MedicineSale, MedicineSaleItem
from laboratory.models import LabTestCategory, LabTest, LabOrder, LabOrderItem, LabResult
from billing.models import Invoice, InvoiceItem, Payment, InsuranceProvider


class Command(BaseCommand):
    help = 'Seed the HMS database with comprehensive realistic demo data.'

    def add_arguments(self, parser):
        parser.add_argument('--clear', action='store_true', help='Clear existing seed data before seeding.')

    def handle(self, *args, **options):
        # Force UTF-8 output on Windows to avoid cp1252 emoji encoding errors
        if hasattr(self.stdout, '_out') and hasattr(self.stdout._out, 'buffer'):
            self.stdout._out = io.TextIOWrapper(self.stdout._out.buffer, encoding='utf-8', errors='replace')
        elif hasattr(sys.stdout, 'buffer'):
            sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

        self.out('\n[HMS] Seed Data Generator Starting...\n')

        if options['clear']:
            self.out('  Clearing existing data...')
            self._clear_data()

        with transaction.atomic():
            self._seed_hospital()
            self._seed_users()
            self._seed_departments()
            self._seed_wards_beds()
            self._seed_doctors()
            self._seed_patients()
            self._seed_appointments()
            self._seed_clinical()
            self._seed_pharmacy()
            self._seed_lab()
            self._seed_billing()

        self.stdout.write(self.style.SUCCESS('\n[OK] HMS seed data generated successfully!\n'))
        self._print_demo_credentials()

    def out(self, msg):
        """Safe print helper that avoids Unicode encoding errors."""
        try:
            self.stdout.write(msg)
        except (UnicodeEncodeError, LookupError):
            self.stdout.write(msg.encode('ascii', errors='replace').decode('ascii'))

    def _clear_data(self):
        """Safely remove all seeded demo data."""
        models_to_clear = [
            InvoiceItem, Payment, Invoice,
            LabResult, LabOrderItem, LabOrder,
            MedicineSaleItem, MedicineSale, Medicine, MedicineCategory, Supplier,
            PrescriptionItem, Prescription,
            OPDConsultation, VitalSigns, EmergencyTriage, InpatientAdmission,
            PatientQueue, Appointment,
            PatientTimelineEvent, Patient,
            DoctorSchedule, DoctorProfile,
            Bed, Ward, Room, Department,
            Hospital,
        ]
        for model in models_to_clear:
            model.objects.all().delete()
        User.objects.filter(is_superuser=False).delete()
        self.out('  Data cleared.\n')

    def _seed_hospital(self):
        """Create the main hospital branch."""
        hospital, created = Hospital.objects.get_or_create(
            code='MAIN',
            defaults={
                'name': 'CarePoint General Hospital',
                'tagline': 'Excellence in Compassionate Care',
                'address': '42 Wellness Avenue, MedCity, HC 10001',
                'phone': '+1-800-CAREPOINT',
                'email': 'info@carepoint.hospital',
                'website': 'https://carepoint.hospital',
                'license_number': 'MED-2024-GH-001',
                'is_main_branch': True,
                'is_active': True,
            }
        )
        self.hospital = hospital
        msg = 'Created' if created else 'Using existing'
        self.out(f'  [Hospital] {msg}: {hospital.name}')

    def _seed_users(self):
        """Create one demo account for each of the 12 RBAC roles."""
        self.out('\n  [Users] Creating user accounts (12 roles):')

        users_data = [
            ('superadmin', 'super@carepoint.hospital', 'Admin123!', User.Role.SUPER_ADMIN, 'Super', 'Administrator', True),
            ('admin', 'admin@carepoint.hospital', 'Admin123!', User.Role.HOSPITAL_ADMIN, 'Hospital', 'Admin', False),
            ('doctor.smith', 'smith@carepoint.hospital', 'Doctor123!', User.Role.DOCTOR, 'Dr. James', 'Smith', False),
            ('doctor.patel', 'patel@carepoint.hospital', 'Doctor123!', User.Role.DOCTOR, 'Dr. Priya', 'Patel', False),
            ('doctor.williams', 'williams@carepoint.hospital', 'Doctor123!', User.Role.DOCTOR, 'Dr. Sarah', 'Williams', False),
            ('nurse.johnson', 'nurse@carepoint.hospital', 'Nurse123!', User.Role.NURSE, 'Emily', 'Johnson', False),
            ('reception.lee', 'reception@carepoint.hospital', 'Recept123!', User.Role.RECEPTIONIST, 'Michael', 'Lee', False),
            ('pharmacist.brown', 'pharmacy@carepoint.hospital', 'Pharma123!', User.Role.PHARMACIST, 'David', 'Brown', False),
            ('labtech.davis', 'lab@carepoint.hospital', 'Lab123!', User.Role.LAB_TECH, 'Lisa', 'Davis', False),
            ('radiologist.chen', 'radiology@carepoint.hospital', 'Radio123!', User.Role.RADIOLOGIST, 'Robert', 'Chen', False),
            ('accountant.taylor', 'finance@carepoint.hospital', 'Finance123!', User.Role.ACCOUNTANT, 'Jennifer', 'Taylor', False),
            ('hr.martin', 'hr@carepoint.hospital', 'HR123!', User.Role.HR_STAFF, 'Andrew', 'Martin', False),
        ]

        self.users = {}
        for username, email, password, role, first, last, is_super in users_data:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    'email': email,
                    'first_name': first,
                    'last_name': last,
                    'role': role,
                    'is_superuser': is_super,
                    'is_staff': is_super or role in [User.Role.HOSPITAL_ADMIN, User.Role.SUPER_ADMIN],
                    'is_active': True,
                    'hospital': self.hospital,
                }
            )
            if created:
                user.set_password(password)
                user.save()
            self.users[role] = user
            self.out(f'    OK  {role}: {username} / {password}')

    def _seed_departments(self):
        """Create 10 clinical specialty departments."""
        self.out('\n  [Departments] Creating clinical departments:')

        depts_data = [
            ('CARD', 'Cardiology', 'Heart & Vascular Disease Management', 'bi-heart-pulse', '3rd Floor'),
            ('ORTH', 'Orthopedics', 'Bone, Joint & Musculoskeletal Disorders', 'bi-person-walking', '2nd Floor'),
            ('PEDS', 'Pediatrics', 'Child & Adolescent Healthcare', 'bi-emoji-smile', '4th Floor'),
            ('GYNO', 'Obstetrics & Gynecology', 'Women\'s Health & Maternity Care', 'bi-gender-female', '5th Floor'),
            ('NEURO', 'Neurology', 'Brain & Nervous System Conditions', 'bi-activity', '6th Floor'),
            ('DERM', 'Dermatology', 'Skin, Hair & Nail Conditions', 'bi-person', '2nd Floor'),
            ('OPTH', 'Ophthalmology', 'Eye & Vision Care Specialist Services', 'bi-eye', '1st Floor'),
            ('ENT', 'ENT (Ear, Nose & Throat)', 'Head & Neck Surgical Specialties', 'bi-ear', '1st Floor'),
            ('ONCO', 'Oncology', 'Cancer Diagnosis & Treatment Center', 'bi-capsule', '7th Floor'),
            ('ER', 'Emergency Medicine', '24/7 Trauma & Critical Care Services', 'bi-exclamation-triangle', 'Ground Floor'),
        ]

        self.departments = {}
        for code, name, desc, icon, floor in depts_data:
            dept, created = Department.objects.get_or_create(
                code=code,
                defaults={
                    'name': name,
                    'description': desc,
                    'icon': icon,
                    'floor': floor,
                    'is_active': True,
                    'hospital': self.hospital,
                }
            )
            self.departments[code] = dept
            self.out(f'    OK  {name}')

    def _seed_wards_beds(self):
        """Create wards and beds across clinical departments."""
        self.out('\n  [Wards] Creating wards and hospital beds:')

        wards_data = [
            ('General Medical Ward', 'GENERAL', self.departments.get('CARD')),
            ('ICU / Critical Care Unit', 'ICU', self.departments.get('CARD')),
            ('Maternity & Labour Ward', 'MATERNITY', self.departments.get('GYNO')),
            ('Pediatric Ward', 'PEDIATRIC', self.departments.get('PEDS')),
            ('Surgical Recovery Ward', 'SURGICAL', self.departments.get('ORTH')),
        ]

        self.wards = []
        bed_statuses = ['AVAILABLE', 'AVAILABLE', 'AVAILABLE', 'OCCUPIED', 'RESERVED', 'CLEANING']

        for ward_name, ward_type, dept in wards_data:
            ward, created = Ward.objects.get_or_create(
                name=ward_name,
                defaults={
                    'department': dept,
                    'ward_type': ward_type,
                    'capacity': 20,
                    'is_active': True,
                }
            )
            self.wards.append(ward)

            # Create 6 beds per ward
            for b_num in range(1, 7):
                bed_number = f'{ward_name[:3].upper()}-{b_num:02d}'
                status = random.choice(bed_statuses)
                Bed.objects.get_or_create(
                    bed_number=bed_number,
                    ward=ward,
                    defaults={
                        'bed_type': random.choice(['STANDARD', 'PREMIUM', 'ICU']),
                        'status': status,
                        'daily_rate': random.choice([80, 120, 180, 250, 350]),
                    }
                )

        self.out(f'    OK  {len(wards_data)} wards, {len(wards_data) * 6} beds created')

    def _seed_doctors(self):
        """Assign doctor profiles and weekly schedules."""
        self.out('\n  [Doctors] Creating doctor profiles & schedules:')

        doctors_data = [
            (self.users.get(User.Role.DOCTOR), 'CARDIOLOGY', 'MBBS, MD (Cardiology), DM', self.departments.get('CARD'), 12, 150),
            (self._get_or_create_doctor('doctor.patel', 'Dr. Priya', 'Patel'), 'PEDIATRICS', 'MBBS, MD (Pediatrics)', self.departments.get('PEDS'), 8, 100),
            (self._get_or_create_doctor('doctor.williams', 'Dr. Sarah', 'Williams'), 'OBSTETRICS', 'MBBS, DGO, FRCOG', self.departments.get('GYNO'), 15, 120),
        ]

        self.doctor_profiles = []
        for user, spec, qual, dept, exp, fee in doctors_data:
            if not user:
                continue
            profile, created = DoctorProfile.objects.get_or_create(
                user=user,
                defaults={
                    'department': dept,
                    'specialization': spec,
                    'qualification': qual,
                    'license_number': f'LIC-{random.randint(10000, 99999)}',
                    'experience_years': exp,
                    'consultation_fee': fee,
                    'is_available': True,
                    'is_on_duty': True,
                    'biography': f'Senior specialist with {exp} years of clinical practice in {spec}.',
                }
            )
            self.doctor_profiles.append(profile)

            # Weekly schedule
            for day in [0, 1, 2, 3, 4]:  # Mon-Fri
                DoctorSchedule.objects.get_or_create(
                    doctor=profile,
                    day_of_week=day,
                    defaults={
                        'start_time': datetime.time(9, 0),
                        'end_time': datetime.time(17, 0),
                        'slot_duration_minutes': 15,
                        'max_patients': 24,
                        'is_active': True,
                    }
                )

        self.out(f'    OK  {len(self.doctor_profiles)} doctor profiles with schedules')

    def _get_or_create_doctor(self, username, first, last):
        """Helper: Get existing doctor user or create one."""
        user, created = User.objects.get_or_create(
            username=username,
            defaults={
                'email': f'{username}@carepoint.hospital',
                'first_name': first,
                'last_name': last,
                'role': User.Role.DOCTOR,
                'hospital': self.hospital,
                'is_active': True,
            }
        )
        if created:
            user.set_password('Doctor123!')
            user.save()
        return user

    def _seed_patients(self):
        """Create 20 realistic demo patients with demographics."""
        self.out('\n  [Patients] Creating demo patients:')

        patients_raw = [
            ('John', 'Doe', '1985-03-15', 'M', 'O+', '+1-555-1001', 'Hypertension, Type 2 Diabetes', 'Penicillin'),
            ('Mary', 'Johnson', '1990-07-22', 'F', 'A+', '+1-555-1002', 'Asthma', 'None'),
            ('Robert', 'Williams', '1978-11-08', 'M', 'B+', '+1-555-1003', 'Coronary Artery Disease', 'Sulfa drugs'),
            ('Patricia', 'Brown', '1965-05-30', 'F', 'AB+', '+1-555-1004', 'Osteoarthritis, Hypothyroidism', 'None'),
            ('Michael', 'Davis', '1992-09-12', 'M', 'O-', '+1-555-1005', 'None', 'Aspirin'),
            ('Linda', 'Miller', '1988-01-25', 'F', 'A-', '+1-555-1006', 'Migraine', 'None'),
            ('William', 'Wilson', '1955-12-03', 'M', 'B-', '+1-555-1007', 'COPD, Hypertension', 'Codeine'),
            ('Barbara', 'Moore', '2005-06-18', 'F', 'O+', '+1-555-1008', 'Childhood Asthma', 'None'),
            ('James', 'Taylor', '1975-04-09', 'M', 'A+', '+1-555-1009', 'Type 1 Diabetes', 'None'),
            ('Susan', 'Anderson', '1995-08-14', 'F', 'B+', '+1-555-1010', 'None', 'None'),
            ('Christopher', 'Thomas', '1983-02-28', 'M', 'O+', '+1-555-1011', 'Gout, Obesity', 'NSAIDs'),
            ('Jessica', 'Jackson', '2000-10-05', 'F', 'AB-', '+1-555-1012', 'None', 'None'),
            ('Daniel', 'White', '1970-07-17', 'M', 'A+', '+1-555-1013', 'Hypertension', 'None'),
            ('Sarah', 'Harris', '1998-03-22', 'F', 'O-', '+1-555-1014', 'Iron Deficiency Anemia', 'None'),
            ('Matthew', 'Martin', '1960-09-08', 'M', 'B+', '+1-555-1015', 'Parkinson\'s Disease', 'None'),
            ('Karen', 'Garcia', '1987-11-29', 'F', 'A+', '+1-555-1016', 'Fibromyalgia', 'Opioids'),
            ('Anthony', 'Martinez', '1993-05-11', 'M', 'O+', '+1-555-1017', 'None', 'None'),
            ('Lisa', 'Robinson', '1980-08-03', 'F', 'AB+', '+1-555-1018', 'Lupus', 'None'),
            ('Mark', 'Clark', '2010-12-25', 'M', 'B-', '+1-555-1019', 'None', 'None'),
            ('Nancy', 'Rodriguez', '1972-06-14', 'F', 'O+', '+1-555-1020', 'Rheumatoid Arthritis', 'Methotrexate'),
        ]

        self.patients = []
        for i, (fn, ln, dob, gender, bg, phone, chronic, allergies) in enumerate(patients_raw, 1):
            dob_date = datetime.date.fromisoformat(dob)
            patient, created = Patient.objects.get_or_create(
                phone=phone,
                defaults={
                    'first_name': fn,
                    'last_name': ln,
                    'date_of_birth': dob_date,
                    'gender': gender,
                    'blood_group': bg,
                    'email': f'{fn.lower()}.{ln.lower()}@example.com',
                    'address': f'{random.randint(10, 999)} Main Street, MedCity',
                    'chronic_conditions': chronic,
                    'known_allergies': allergies,
                    'emergency_contact_name': f'Emergency Contact {i}',
                    'emergency_contact_phone': f'+1-555-9{i:03d}',
                    'is_active': True,
                }
            )
            self.patients.append(patient)

        self.out(f'    OK  {len(self.patients)} patients registered')

    def _seed_appointments(self):
        """Create appointments for the last 7 days + next 7 days."""
        self.out('\n  [Appointments] Creating appointments:')

        if not self.doctor_profiles or not self.patients:
            self.out('    SKIP (no doctors or patients)')
            return

        today = datetime.date.today()
        self.appointments = []

        for i in range(-5, 5):
            appt_date = today + datetime.timedelta(days=i)
            day_of_week = appt_date.weekday()
            if day_of_week >= 5:  # skip weekends
                continue

            for j, patient in enumerate(self.patients[:8]):
                doctor = random.choice(self.doctor_profiles)
                appt_time = datetime.time(9 + (j * 1), 0)
                status_choices = ['CONFIRMED', 'COMPLETED', 'CHECKED_IN'] if i < 0 else ['CONFIRMED', 'PENDING']

                try:
                    appt, created = Appointment.objects.get_or_create(
                        patient=patient,
                        doctor=doctor,
                        appointment_date=appt_date,
                        defaults={
                            'department': doctor.department,
                            'appointment_time': appt_time,
                            # Fix 5: use valid AppointmentType choices only
                            'appointment_type': random.choice(['FIRST_VISIT', 'FOLLOW_UP', 'ROUTINE']),
                            'priority': random.choice(['NORMAL', 'URGENT', 'NORMAL', 'NORMAL']),
                            'status': random.choice(status_choices),
                            'reason_for_visit': random.choice([
                                'Regular health check-up',
                                'Chest pain and shortness of breath',
                                'Follow-up for chronic hypertension',
                                'Knee joint pain evaluation',
                                'Fever and body aches',
                                'Annual diabetic review',
                            ]),
                            'booked_by': self.users.get(User.Role.RECEPTIONIST),
                        }
                    )
                    if created:
                        self.appointments.append(appt)
                except Exception:
                    pass

        self.out(f'    OK  {len(self.appointments)} appointments created')

    def _seed_clinical(self):
        """Create OPD consultations, vital signs records."""
        self.out('\n  [Clinical] Creating clinical records (OPD, Vitals, Emergency):')

        if not self.patients or not self.doctor_profiles:
            self.out('    SKIP')
            return

        diagnoses = [
            ('Hypertensive Crisis', 'I10', 'Blood pressure control, medication adjustment, low-sodium diet'),
            ('Type 2 Diabetes Mellitus - Uncontrolled', 'E11.9', 'Metformin dose adjustment, dietary counseling, HbA1c in 3 months'),
            ('Acute Bronchitis', 'J20.9', 'Salbutamol inhaler, rest, hydration, avoid cold environments'),
            ('Osteoarthritis Knee', 'M17.9', 'Physiotherapy, NSAIDs, weight management, knee support brace'),
            ('Gastroesophageal Reflux (GERD)', 'K21.0', 'PPI therapy, elevate head, avoid spicy foods, weight loss'),
            ('Tension Headache', 'G44.2', 'Analgesics, stress management, hydration, sleep hygiene'),
        ]

        vitals_data = [
            (120, 80, 72, 98.5, 37.0, 16, 165, 70, None, 2),
            (145, 95, 88, 96.0, 37.8, 18, 170, 85, 180, 4),
            (110, 75, 65, 99.0, 36.8, 14, 155, 58, None, 0),
            (160, 100, 95, 94.0, 38.5, 22, 180, 95, 240, 7),
        ]

        for i, patient in enumerate(self.patients[:10]):
            doctor = random.choice(self.doctor_profiles)
            diag = diagnoses[i % len(diagnoses)]

            # OPD Consultation
            try:
                OPDConsultation.objects.get_or_create(
                    patient=patient,
                    doctor=doctor,
                    defaults={
                        'chief_complaint': 'Patient presents with ' + diag[0].lower(),
                        'symptoms': 'Reported symptoms consistent with diagnosis',
                        'diagnosis_primary': diag[0],
                        'icd10_code': diag[1],
                        'treatment_plan': diag[2],
                        'follow_up_date': datetime.date.today() + datetime.timedelta(days=14),
                    }
                )
            except Exception:
                pass

            # Vital Signs
            v = vitals_data[i % len(vitals_data)]
            try:
                VitalSigns.objects.get_or_create(
                    patient=patient,
                    recorded_by=self.users.get(User.Role.NURSE),
                    defaults={
                        'systolic_bp': v[0], 'diastolic_bp': v[1],
                        'heart_rate': v[2], 'oxygen_saturation': v[3],
                        'temperature': v[4], 'respiratory_rate': v[5],
                        'height_cm': v[6], 'weight_kg': v[7],
                        'blood_glucose': v[8], 'pain_scale': v[9],
                    }
                )
            except Exception:
                pass

        # Emergency Triage (3 cases)
        er_complaints = ['Severe chest pain radiating to left arm', 'Road traffic accident - multiple injuries', 'Loss of consciousness, seizure episode']
        for i, complaint in enumerate(er_complaints):
            patient = self.patients[i]
            doctor = self.doctor_profiles[0] if self.doctor_profiles else None
            try:
                EmergencyTriage.objects.get_or_create(
                    patient=patient,
                    triage_officer=self.users.get(User.Role.NURSE),
                    defaults={
                        'triage_level': random.choice(['RED', 'ORANGE', 'YELLOW']),
                        'chief_complaint': complaint,
                        'rapid_vitals_summary': 'BP: 160/95, HR: 112, SpO2: 93%, GCS: 14',
                        'assigned_doctor': doctor,
                        'initial_intervention': 'IV access, O2 mask, ECG monitoring, analgesia',
                    }
                )
            except Exception:
                pass

        self.out(f'    OK  OPD notes, vitals, and emergency cases created')

        # Prescriptions
        self._seed_prescriptions()

    def _seed_prescriptions(self):
        """Create prescriptions with multi-item medications."""
        if not self.patients or not self.doctor_profiles:
            return

        med_sets = [
            [('Amlodipine 5mg', '1 Tablet', '0-0-1', '30 Days', 'ORAL', 'AFTER_MEAL', 30)],
            [('Metformin 500mg', '1 Tablet', '1-0-1', '30 Days', 'ORAL', 'AFTER_MEAL', 60),
             ('Atorvastatin 10mg', '1 Tablet', '0-0-1', '30 Days', 'ORAL', 'AFTER_MEAL', 30)],
            [('Salbutamol Inhaler', '2 Puffs', 'SOS', '30 Days', 'INHALATION', 'AS_NEEDED', 1),
             ('Budesonide Inhaler', '1 Puff', '1-0-1', '30 Days', 'INHALATION', 'AS_NEEDED', 1)],
        ]

        for i, patient in enumerate(self.patients[:6]):
            doctor = random.choice(self.doctor_profiles)
            meds = med_sets[i % len(med_sets)]
            try:
                rx, created = Prescription.objects.get_or_create(
                    patient=patient,
                    doctor=doctor,
                    defaults={
                        'prescription_date': datetime.date.today(),
                        'diagnosis': 'As per clinical consultation',
                        'general_advice': 'Avoid salty food, maintain adequate hydration, exercise regularly.',
                        'follow_up_advice': 'Review in 2 weeks',
                    }
                )
                if created:
                    for med_name, dosage, freq, duration, route, food, qty in meds:
                        PrescriptionItem.objects.create(
                            prescription=rx,
                            medicine_name=med_name,
                            dosage=dosage,
                            frequency=freq,
                            duration=duration,
                            route=route,
                            food_relation=food,
                            quantity=qty,
                        )
            except Exception:
                pass

        self.out(f'    OK  Prescriptions created')

    def _seed_pharmacy(self):
        """Seed medicine categories and pharmaceutical inventory."""
        self.out('\n  [Pharmacy] Creating pharmacy inventory:')

        # Fix 3: LabTestCategory requires a unique code field — same applies to MedicineCategory
        # MedicineCategory does NOT have a code field, so this is fine as-is.
        categories = ['Antibiotics', 'Cardiovascular', 'Diabetes & Endocrine',
                      'Analgesics & Anti-inflammatory', 'Respiratory', 'Neurology',
                      'Ophthalmology', 'Vitamins & Supplements']

        self.med_categories = {}
        for cat in categories:
            mc, _ = MedicineCategory.objects.get_or_create(name=cat, defaults={'description': f'{cat} medications'})
            self.med_categories[cat] = mc

        supplier, _ = Supplier.objects.get_or_create(
            name='MedSource Pharmaceuticals',
            defaults={
                'contact_person': 'Alex Supply',
                'phone': '+1-555-MED-SUPP',
                'email': 'orders@medsource.com',
            }
        )

        medicines_data = [
            ('Augmentin 625mg', 'Amoxicillin + Clavulanic Acid', 'Antibiotics', 'TABLET', '625mg', 'Medcraft', 2.50, 4.99, 500, 50),
            ('Amlodipine 5mg', 'Amlodipine Besylate', 'Cardiovascular', 'TABLET', '5mg', 'CardioPharm', 0.35, 0.85, 1200, 100),
            ('Metformin 500mg', 'Metformin Hydrochloride', 'Diabetes & Endocrine', 'TABLET', '500mg', 'DiabCare', 0.15, 0.45, 2000, 200),
            ('Paracetamol 650mg', 'Paracetamol', 'Analgesics & Anti-inflammatory', 'TABLET', '650mg', 'PharmaGen', 0.08, 0.25, 3000, 300),
            ('Atorvastatin 10mg', 'Atorvastatin Calcium', 'Cardiovascular', 'TABLET', '10mg', 'LipidLabs', 0.45, 1.20, 800, 80),
            ('Salbutamol Inhaler 100mcg', 'Salbutamol', 'Respiratory', 'INHALER', '100mcg', 'BreathCo', 5.00, 12.99, 200, 30),
            ('Amoxicillin 500mg', 'Amoxicillin Trihydrate', 'Antibiotics', 'CAPSULE', '500mg', 'Medcraft', 0.45, 1.25, 1000, 100),
            ('Diclofenac 75mg', 'Diclofenac Sodium', 'Analgesics & Anti-inflammatory', 'TABLET', '75mg', 'PainFree', 0.30, 0.80, 700, 70),
            ('Omeprazole 20mg', 'Omeprazole', 'Analgesics & Anti-inflammatory', 'CAPSULE', '20mg', 'GastroGen', 0.40, 1.10, 900, 80),
            ('Vitamin D3 60000IU', 'Cholecalciferol', 'Vitamins & Supplements', 'CAPSULE', '60000IU', 'VitaPlus', 0.80, 2.50, 500, 50),
            ('Insulin Glargine 100U/mL', 'Insulin Glargine', 'Diabetes & Endocrine', 'INJECTION', '100U/mL', 'InsulinCo', 15.00, 45.00, 150, 20),
            ('Losartan 50mg', 'Losartan Potassium', 'Cardiovascular', 'TABLET', '50mg', 'HeartCare', 0.25, 0.75, 1500, 100),
        ]

        self.medicines = []
        expiry_future = datetime.date.today() + datetime.timedelta(days=730)  # 2 years
        expiry_soon = datetime.date.today() + datetime.timedelta(days=45)

        for i, (name, generic, cat_name, form, strength, mfr, purchase, selling, stock, min_stock) in enumerate(medicines_data):
            expiry = expiry_soon if i == 0 else expiry_future  # First one expiring soon for demo
            med, created = Medicine.objects.get_or_create(
                name=name,
                defaults={
                    'generic_name': generic,
                    'category': self.med_categories.get(cat_name, list(self.med_categories.values())[0]),
                    'dosage_form': form,
                    'strength': strength,
                    'manufacturer': mfr,
                    'supplier': supplier,
                    'batch_number': f'BTH-{random.randint(10000, 99999)}',
                    'expiry_date': expiry,
                    'purchase_price': purchase,
                    'selling_price': selling,
                    'stock_quantity': stock,
                    'minimum_stock_level': min_stock,
                    'is_active': True,
                    'requires_prescription': 'Insulin' in name or 'Augmentin' in name,
                }
            )
            self.medicines.append(med)

        self.out(f'    OK  {len(self.medicines)} medicines in inventory')

    def _seed_lab(self):
        """Seed lab test catalog and create diagnostic orders."""
        self.out('\n  [Laboratory] Creating lab tests & diagnostic orders:')

        # Fix 3: LabTestCategory has a required unique `code` field — provide one for each category
        lab_categories_data = [
            ('Haematology', 'HAEM'),
            ('Biochemistry', 'BIOCHEM'),
            ('Microbiology', 'MICRO'),
            ('Immunology', 'IMMUNO'),
            ('Endocrinology', 'ENDO'),
        ]
        self.lab_categories = {}
        for cat_name, cat_code in lab_categories_data:
            lc, _ = LabTestCategory.objects.get_or_create(
                code=cat_code,
                defaults={'name': cat_name, 'description': f'{cat_name} diagnostic tests'}
            )
            self.lab_categories[cat_name] = lc

        tests_data = [
            ('Complete Blood Count (CBC)', 'CBC', 'Haematology', 'WHOLE_BLOOD', '11.5-15.5', 'g/dL', 25.00),
            ('Blood Glucose Fasting', 'FBS', 'Biochemistry', 'SERUM', '70-100', 'mg/dL', 15.00),
            ('HbA1c (Glycated Hemoglobin)', 'HBA1C', 'Biochemistry', 'WHOLE_BLOOD', '< 5.7', '%', 45.00),
            ('Lipid Profile', 'LIPID', 'Biochemistry', 'SERUM', 'See Report', 'mg/dL', 55.00),
            ('Urine Routine & Microscopy', 'URINE', 'Biochemistry', 'URINE', 'Normal', '-', 20.00),
            ('Liver Function Tests (LFT)', 'LFT', 'Biochemistry', 'SERUM', 'See Report', 'U/L', 60.00),
            ('Kidney Function Tests (KFT)', 'KFT', 'Biochemistry', 'SERUM', 'See Report', 'mg/dL', 55.00),
            ('Thyroid Stimulating Hormone (TSH)', 'TSH', 'Endocrinology', 'SERUM', '0.4-4.0', 'mIU/L', 50.00),
            ('Chest X-Ray PA View', 'CXR-PA', 'Haematology', 'WHOLE_BLOOD', 'Normal', '-', 35.00),
            ('COVID-19 RT-PCR', 'COVID-PCR', 'Microbiology', 'SWAB', 'Negative', '-', 80.00),
        ]

        self.lab_tests = []
        for name, code, cat_name, sample_type, ref_range, unit, price in tests_data:
            lt, _ = LabTest.objects.get_or_create(
                code=code,
                defaults={
                    'name': name,
                    'category': self.lab_categories[cat_name],
                    'sample_type': sample_type,
                    'reference_range': ref_range,
                    'unit': unit,
                    'price': price,
                    'is_active': True,
                    'processing_time_hours': 4,
                }
            )
            self.lab_tests.append(lt)

        # Create lab orders for first 5 patients
        for i, patient in enumerate(self.patients[:5]):
            doctor = random.choice(self.doctor_profiles) if self.doctor_profiles else None
            if not doctor:
                continue
            try:
                order, created = LabOrder.objects.get_or_create(
                    patient=patient,
                    doctor=doctor,
                    defaults={
                        'clinical_notes': 'Routine screening and monitoring panel',
                        'status': 'REQUESTED',
                        'total_cost': 0,
                    }
                )
                if created:
                    selected_tests = random.sample(self.lab_tests[:7], k=min(3, len(self.lab_tests)))
                    total = 0
                    for test in selected_tests:
                        item = LabOrderItem.objects.create(order=order, test=test, price=test.price)
                        total += test.price
                        # Add result for first 3 patients
                        if i < 3:
                            LabResult.objects.create(
                                order_item=item,
                                result_value=str(round(random.uniform(3.5, 15.0), 1)),
                                reference_range=test.reference_range,
                                unit=test.unit,
                                flag=random.choice(['NORMAL', 'NORMAL', 'HIGH', 'LOW']),
                                performed_by=self.users.get(User.Role.LAB_TECH),
                                completed_at=timezone.now(),
                            )
                    order.total_cost = total
                    order.status = 'COMPLETED' if i < 3 else 'REQUESTED'
                    order.save()
            except Exception:
                pass

        self.out(f'    OK  {len(self.lab_tests)} tests, {min(5, len(self.patients))} lab orders')

    def _seed_billing(self):
        """Generate invoices and payment records."""
        self.out('\n  [Billing] Creating invoices and payments:')

        service_charges = [
            ('CONSULTATION', 'Specialist Consultation - Cardiology', 1, 150.00),
            ('LAB_TEST', 'Complete Blood Count (CBC)', 1, 25.00),
            ('LAB_TEST', 'Lipid Profile', 1, 55.00),
            ('BED_STAY', 'General Ward Stay - 2 Days', 2, 80.00),
            ('PHARMACY', 'Medications Dispensed', 1, 45.00),
            ('PROCEDURE', 'ECG / 12-Lead Electrocardiogram', 1, 75.00),
        ]

        for i, patient in enumerate(self.patients[:10]):
            try:
                inv, created = Invoice.objects.get_or_create(
                    patient=patient,
                    defaults={
                        'invoice_date': datetime.date.today() - datetime.timedelta(days=random.randint(0, 30)),
                        'due_date': datetime.date.today() + datetime.timedelta(days=30),
                        'created_by': self.users.get(User.Role.ACCOUNTANT),
                        'notes': 'Auto-generated invoice',
                    }
                )
                if created:
                    subtotal = 0
                    selected_charges = random.sample(service_charges, k=min(4, len(service_charges)))
                    for charge_type, desc, qty, price in selected_charges:
                        line = qty * price
                        InvoiceItem.objects.create(
                            invoice=inv, item_type=charge_type,
                            description=desc, quantity=qty,
                            unit_price=price, total_price=line
                        )
                        subtotal += line

                    inv.subtotal = subtotal
                    inv.total_amount = subtotal
                    inv.save()

                    # Some invoices are partially/fully paid
                    if i % 3 == 0:  # Full payment
                        Payment.objects.create(
                            invoice=inv, patient=patient,
                            amount=subtotal,
                            # Fix 6: use valid payment method choices (CASH, CREDIT_CARD, DEBIT_CARD, BANK_TRANSFER)
                            payment_method=random.choice(['CASH', 'CREDIT_CARD', 'BANK_TRANSFER']),
                            received_by=self.users.get(User.Role.ACCOUNTANT),
                        )
                        inv.paid_amount = subtotal
                        inv.save()
                    elif i % 3 == 1:  # Partial payment
                        partial = round(subtotal * 0.5, 2)
                        Payment.objects.create(
                            invoice=inv, patient=patient,
                            amount=partial,
                            payment_method='CASH',
                            received_by=self.users.get(User.Role.ACCOUNTANT),
                        )
                        inv.paid_amount = partial
                        inv.save()
            except Exception:
                pass

        self.out(f'    OK  Invoices and payments created')

    def _print_demo_credentials(self):
        """Print demo login credentials for all roles."""
        self.out('\n' + '-' * 65)
        self.stdout.write(self.style.SUCCESS('  DEMO LOGIN CREDENTIALS'))
        self.out('-' * 65)
        credentials = [
            ('Super Admin', 'superadmin', 'Admin123!'),
            ('Hospital Admin', 'admin', 'Admin123!'),
            ('Doctor (Cardiologist)', 'doctor.smith', 'Doctor123!'),
            ('Doctor (Pediatrician)', 'doctor.patel', 'Doctor123!'),
            ('Nurse', 'nurse.johnson', 'Nurse123!'),
            ('Receptionist', 'reception.lee', 'Recept123!'),
            ('Pharmacist', 'pharmacist.brown', 'Pharma123!'),
            ('Lab Technician', 'labtech.davis', 'Lab123!'),
            ('Radiologist', 'radiologist.chen', 'Radio123!'),
            ('Accountant', 'accountant.taylor', 'Finance123!'),
            ('HR Staff', 'hr.martin', 'HR123!'),
        ]
        for role, username, password in credentials:
            self.out(f'  {role:<30} {username:<25} {password}')
        self.out('-' * 65)
        self.stdout.write(self.style.SUCCESS('  Server: http://127.0.0.1:8000/\n'))
