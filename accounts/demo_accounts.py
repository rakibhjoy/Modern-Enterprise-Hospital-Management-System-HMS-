"""Account details for the local hospital demo."""

from typing import NamedTuple

from .models import User


class DemoAccount(NamedTuple):
    username: str
    email: str
    password: str
    role: User.Role
    first_name: str
    last_name: str
    is_superuser: bool = False

    @property
    def label(self):
        if self.role == User.Role.DOCTOR:
            return f"Doctor {self.last_name}"
        return self.role.label


DEMO_ACCOUNTS = (
    DemoAccount('superadmin', 'super@carepoint.hospital', 'Admin123!', User.Role.SUPER_ADMIN, 'Super', 'Administrator', True),
    DemoAccount('admin', 'admin@carepoint.hospital', 'Admin123!', User.Role.HOSPITAL_ADMIN, 'Hospital', 'Admin'),
    DemoAccount('doctor.smith', 'smith@carepoint.hospital', 'Doctor123!', User.Role.DOCTOR, 'Dr. James', 'Smith'),
    DemoAccount('doctor.patel', 'patel@carepoint.hospital', 'Doctor123!', User.Role.DOCTOR, 'Dr. Priya', 'Patel'),
    DemoAccount('doctor.williams', 'williams@carepoint.hospital', 'Doctor123!', User.Role.DOCTOR, 'Dr. Sarah', 'Williams'),
    DemoAccount('nurse.johnson', 'nurse@carepoint.hospital', 'Nurse123!', User.Role.NURSE, 'Emily', 'Johnson'),
    DemoAccount('reception.lee', 'reception@carepoint.hospital', 'Recept123!', User.Role.RECEPTIONIST, 'Michael', 'Lee'),
    DemoAccount('pharmacist.brown', 'pharmacy@carepoint.hospital', 'Pharma123!', User.Role.PHARMACIST, 'David', 'Brown'),
    DemoAccount('labtech.davis', 'lab@carepoint.hospital', 'Lab123!', User.Role.LAB_TECH, 'Lisa', 'Davis'),
    DemoAccount('radiologist.chen', 'radiology@carepoint.hospital', 'Radio123!', User.Role.RADIOLOGIST, 'Robert', 'Chen'),
    DemoAccount('accountant.taylor', 'finance@carepoint.hospital', 'Finance123!', User.Role.ACCOUNTANT, 'Jennifer', 'Taylor'),
    DemoAccount('hr.martin', 'hr@carepoint.hospital', 'HR123!', User.Role.HR_STAFF, 'Andrew', 'Martin'),
    DemoAccount('patient.john', 'patient.john@carepoint.hospital', 'Patient123!', User.Role.PATIENT, 'John', 'Demo'),
)
