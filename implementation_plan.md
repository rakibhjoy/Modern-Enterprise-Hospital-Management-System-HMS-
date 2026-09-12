# Implementation Plan: Modern Enterprise Hospital Management System (HMS)

Build a production-ready, full-featured, scalable, and beautifully designed **Hospital Management System (HMS)** using Python 3.12, Django 6, Django REST Framework, Chart.js, and a custom CSS3/HTML5 design system.

---

## 1. Architectural Blueprint & Technical Stack

```
                                  ┌─────────────────────────────┐
                                  │   Modern Healthcare UI/UX   │
                                  │ (HTML5 + CSS3 + JS + Charts)│
                                  └──────────────┬──────────────┘
                                                 │
                                                 ▼
                                  ┌─────────────────────────────┐
                                  │   Role-Based Routing & RBAC │
                                  │   (12 Granular User Roles)  │
                                  └──────────────┬──────────────┘
                                                 │
                   ┌─────────────────────────────┼────────────────────────────┐
                   ▼                             ▼                            ▼
        ┌────────────────────┐         ┌────────────────────┐       ┌────────────────────┐
        │ Clinical Services  │         │ Hospital Operations│       │ Financial & Supply │
        ├────────────────────┤         ├────────────────────┤       ├────────────────────┤
        │ • OPD Consultations│         │ • Patients & EMR   │       │ • Billing & Invoice│
        │ • Vital Signs Log  │         │ • Doctors & Staff  │       │ • Insurance Claims │
        │ • Emergency/Triage │         │ • Appointments & Q │       │ • Pharmacy & POS   │
        │ • Prescriptions    │         │ • Wards & Bed Grid │       │ • Lab & Radiology  │
        │ • Clinical History │         │ • HR & Attendance  │       │ • Inventory/Supply │
        └────────────────────┘         └────────────────────┘       └────────────────────┘
                   │                             │                            │
                   └─────────────────────────────┼────────────────────────────┘
                                                 │
                                                 ▼
                                  ┌─────────────────────────────┐
                                  │    Core Services & Tools    │
                                  │ • Audit Logs & Security     │
                                  │ • In-App Notifications     │
                                  │ • Global Search & Reports   │
                                  │ • Django REST Framework API │
                                  └──────────────┬──────────────┘
                                                 │
                                                 ▼
                                  ┌─────────────────────────────┐
                                  │   PostgreSQL / SQLite ORM   │
                                  │   Multi-Hospital Ready DB   │
                                  └─────────────────────────────┘
```

### Technology Highlights
- **Backend:** Django 6.0 + Django REST Framework 3.17.
- **Database:** SQLite (default development) with zero-code toggle to PostgreSQL via `dj-database-url` and environment variables.
- **Frontend / Styling:** Vanilla CSS3 Design System with CSS Custom Properties, dark/light theme readiness, glassmorphism cards, responsive sidebar/drawer, printable `@media print` sheets for prescriptions, lab results, and invoices.
- **Visuals & Charts:** Chart.js for real-time analytics (patient registrations, bed occupancy, revenue trends, department workloads, age/gender demographics), Bootstrap Icons & SVG icons.
- **Data & Seeders:** Management command `seed_hospital_data` with realistic records for all roles, departments, test catalog, medicine inventory, beds, and billing.

---

## 2. Django Modular App Decomposition

| App | Core Responsibilities & Models |
|---|---|
| `core` | Base `TimeStampedModel`, `Hospital`/Branch (multi-hospital support), Global Settings, Audit Log model & middleware, Dashboard analytics views, Global Search, 400/403/404/500 handlers. |
| `accounts` | Custom `User` model with 12 distinct roles, `UserProfile`, Role decorators (`@role_required`), Authentication views (Login, Logout, Register, Profile, Password Reset/Change), Session Security. |
| `departments` | `Department` model (Cardiology, Neurology, Emergency, ICU, etc.), `Room`, `Ward`, `Bed` (Bed types, visual status: Available, Occupied, Reserved, Cleaning, Maintenance). |
| `patients` | `Patient` model (MRN auto-generation: e.g. `MRN-2026-0001`, photo, blood group, allergies, emergency contacts, insurance), `Guardian`, `PatientDocument`, `PatientTimelineEvent`, comprehensive multi-tab profile. |
| `doctors` | `DoctorProfile` (specialization, department, license, consultation fee, room), `DoctorSchedule` (day-of-week slots, max patients, leave management). |
| `appointments` | `Appointment` (booking, slot conflict prevention, status: PENDING, CONFIRMED, CHECKED_IN, IN_CONSULTATION, COMPLETED, CANCELLED, NO_SHOW), `PatientQueue` (live token management system). |
| `clinical` | `OPDConsultation` (chief complaint, symptoms, diagnosis ICD-ready, treatment notes, follow-up), `VitalSigns` (BP, pulse, temp, SpO2, RR, BMI with color status & chart), `EmergencyTriage` (Triage Levels: Red, Orange, Yellow, Green, Blue), `MedicalCertificate`. |
| `prescriptions` | `Prescription`, `PrescriptionItem` (medicine, dosage, frequency, duration, route, food instructions, quantity), Printable prescription with hospital letterhead and verification QR/barcode layout. |
| `pharmacy` | `MedicineCategory`, `Medicine` (generic name, brand, dosage form, batch, expiry date, purchase/sale price, stock qty, min alert level), `MedicinePurchase`, `MedicineDispense`, Low-stock & Expiry alerts. |
| `laboratory` | `LabTestCategory`, `LabTest` (normal range, unit, price), `LabOrder`, `LabOrderItem`, `LabResult` (out-of-range visual highlights), `RadiologyOrder` with imaging attachments preview. |
| `billing` | `Invoice`, `InvoiceItem` (automatic aggregation from OPD, IPD beds, lab tests, prescriptions, custom services), `Payment` (Cash, Card, Bank, Mobile, Insurance), `InsuranceProvider`, `InsuranceClaim`, Printable receipt & invoice. |
| `staff` | `StaffProfile`, `Designation`, `StaffAttendance` (clock-in, clock-out, status), `LeaveRequest` (approval workflow). |
| `notifications` | `Notification` (types: appointment, lab result, critical alert, low stock, payment), in-app notification center, unread counters, mark-as-read API. |
| `reports` | Analytics & export engine for Patient demographics, Revenue, Bed Occupancy, Pharmacy sales, Lab workload, with date range filters and CSV/Print export. |
| `api` | DRF REST APIs (`/api/v1/`) with JWT/Session auth, serializers, and ViewSets for Appointments, Patients, Beds, Vitals, Prescriptions, and Inventory. |

---

## 3. Role-Based Access Control (RBAC) & Dashboard Matrix

| Role | Default Dashboard & Key Capabilities |
|---|---|
| **Super Admin** | Full system administration, hospital branches, user management, audit logs, backup tools, system settings. |
| **Hospital Admin** | Hospital operations, departments, doctors, nurses, billing overview, department stats, financial summary. |
| **Doctor** | Doctor workbench: today's appointments, active patient queue, OPD consultation notes, EMR, prescriptions, lab requests. |
| **Nurse** | Nurse station: assigned inpatient ward, patient vital sign logging, nursing notes, medication administration (MAR). |
| **Receptionist** | Front-desk: patient registration, instant MRN generation, appointment booking, token queue caller, admission/discharge. |
| **Pharmacist** | Pharmacy counter: medicine catalog, batch & expiry monitoring, dispensing prescriptions, point of sale, stock adjustments. |
| **Lab Technician** | Laboratory workbench: pending test orders, sample collection, test result entry, reference range validation, report release. |
| **Radiologist** | Radiology & Imaging orders, DICOM/image file uploads, diagnostic findings, verified reports. |
| **Accountant** | Billing desk: invoice creation, payment recording, insurance claim status, expense logs, revenue analytics. |
| **HR / Admin** | Staff directory, shift scheduling, daily attendance logs, leave approvals. |
| **Patient** | Patient Portal: my appointments, active prescriptions, lab report downloads, medical timeline, payment receipts. |
| **Guardian** | Linked family/patient medical view. |

---

## 4. UI/UX Design System & Aesthetics

1. **Design Tokens (`static/css/styles.css`):**
   - Palette: Deep Medical Navy (`#0f172a`, `#1e293b`), Clinical Cyan/Teal (`#0ea5e9`, `#0284c7`, `#14b8a6`), Emerald Success (`#10b981`), Amber Warning (`#f59e0b`), Rose Danger (`#ef4444`), Indigo Accent (`#6366f1`).
   - Typography: Google Font *Plus Jakarta Sans* / *Inter* with strict hierarchy (`h1`-`h6`, body, label, badge, code).
   - Micro-interactions: Subtle card hover lifts, glassmorphism modal backdrops, pulse badges for critical/urgent alerts, smooth collapsible sidebar.
2. **Components Library:**
   - Universal App Shell: Header with Global Search, Quick Action dropdown, Notification Bell with badge, User Profile menu, Theme switch.
   - Collapsible Sidebar with grouped navigation tailored to the active user's role.
   - Interactive KPI Summary Cards with metric comparison badges (`+12% vs last month`).
   - Dynamic Chart.js visualizations (Weekly Trends, Revenue Breakdown, Bed Status Doughnut, Department Load Bar Chart).
   - Visual Bed & Ward Map with real-time color-coded statuses (Green: Available, Red: Occupied, Yellow: Reserved, Blue: Cleaning, Gray: Maintenance).
   - Triage Urgency Badges (Red 🔴 Resuscitation, Orange 🟠 Emergency, Yellow 🟡 Urgent, Green 🟢 Semi-Urgent, Blue 🔵 Non-Urgent).
   - Printable Documents (`@media print`): Clean, branded A4 hospital letterhead for Prescriptions, Lab Reports, Invoices, and Discharge Summaries with verification QR layout.

---

## 5. Step-by-Step Implementation Roadmap

### Phase 1: Foundation, Settings & Core Architecture
- Create Django project `hospital_core` and configure `settings.py` (database, static, media, auth user model, installed apps, REST framework, templates, security headers).
- Create `core` app with `Hospital`, `AuditLog`, base models, context processors, custom 400/403/404/500 error templates, and global search.
- Create base CSS design system (`static/css/styles.css`), JavaScript helpers (`static/js/main.js`), and base layout templates (`base.html`, `sidebar.html`, `navbar.html`, `footer.html`, `messages.html`).

### Phase 2: Authentication, RBAC & Role Dashboards
- Create `accounts` app: Custom `User` model with 12 roles, `UserProfile`, role-based login redirect, login/logout/register/password views, user management views.
- Create role-specific dashboard views and templates for Super Admin, Hospital Admin, Doctor, Nurse, Receptionist, Pharmacist, Lab Tech, Accountant, and Patient Portal.
- Implement Chart.js analytic endpoints and visual KPI cards on dashboards.

### Phase 3: Patient Management & EMR
- Create `patients` app: `Patient` model with automatic MRN generator (`MRN-YYYY-XXXX`), `Guardian`, `PatientDocument`, `PatientTimelineEvent`.
- Implement Patient Registration, Patient List with live search and filters, and a comprehensive Multi-Tab Patient Profile (Overview, Vitals, Visits, Prescriptions, Lab Results, Admissions, Invoices, Timeline, Documents).

### Phase 4: Doctors, Departments & Ward/Bed Grid
- Create `departments` app: `Department`, `Room`, `Ward`, `Bed` models with visual status tracking.
- Create `doctors` app: `DoctorProfile`, `DoctorSchedule`, availability manager.
- Build visual Ward & Bed management interface (interactive grid showing room numbers, bed occupancies, patient info tooltip, and direct admit/transfer modals).

### Phase 5: Appointments, Live Queue & OPD Workflow
- Create `appointments` app: `Appointment` model with slot validation (prevent double-booking), booking form with doctor schedule picker, status management.
- Build Live Patient Queue module (Token numbers, call next patient, status transitions: Waiting, Called, In Consultation, Completed).
- Create `clinical` app: OPD Consultation module (Chief complaint, symptoms, diagnosis, vitals recording with BMI calculation and normal range indicators, treatment plan).
- Build Emergency & Triage module (Triage level color codes, rapid intake, emergency doctor assignment).

### Phase 6: Prescriptions, Pharmacy & Inventory
- Create `prescriptions` app: Prescription builder with dynamic multi-row medicine item entries, frequency, dosage, duration, food instructions, and printable prescription sheet.
- Create `pharmacy` app: `Medicine`, `MedicineCategory`, `MedicinePurchase`, `MedicineDispense`, low-stock and expiry tracking with visual alerts, dispensing workflow.

### Phase 7: Laboratory, Radiology & Diagnostics
- Create `laboratory` app: `LabTestCategory`, `LabTest`, `LabOrder`, `LabOrderItem`, `LabResult` with out-of-range visual alerts, result verification workflow, and printable lab reports.
- Radiology orders with imaging file attachments and report verification.

### Phase 8: Billing, Finance, Insurance & Invoices
- Create `billing` app: `Invoice`, `InvoiceItem` (automatic aggregation from OPD, bed stay, lab, medicines, procedures), `Payment`, `InsuranceProvider`, `InsuranceClaim`.
- Generate professional printable invoices and receipts with tax, discounts, insurance balance, and payment history.

### Phase 9: Staff HR, In-App Notifications, Audit Logs & Reports
- Create `staff` app: Staff directory, attendance tracker, and leave request management.
- Create `notifications` app: In-app notification center, real-time unread badge, mark-as-read AJAX.
- Create `reports` app: Analytics reports (Patients, Revenue, Pharmacy, Occupancy, Laboratory) with date filtering and CSV export.
- Audit Log view to inspect system actions, IP addresses, and object mutations.

### Phase 10: Django REST Framework API Layer
- Configure `/api/v1/` endpoints for Patients, Appointments, Doctors, Beds, Vitals, Prescriptions, Pharmacy, and Lab results with DRF serializers and permissions.

### Phase 11: Realistic Seed Data & Management Command
- Implement `python manage.py seed_hospital_data` to generate comprehensive realistic demo data across all 12 roles, 8 departments, 20+ medicines, 15+ lab tests, 10+ doctors, 20+ patients with complete medical histories, appointments, bed admissions, prescriptions, and invoices.

### Phase 12: Verification & Testing
- Automated Django test suite verifying:
  1. User authentication & role-based dashboard redirects.
  2. Patient registration & unique MRN generation.
  3. Appointment booking and double-booking conflict prevention.
  4. Prescription creation and pharmacy stock reduction upon dispensing.
  5. Billing invoice calculation and payment recording.
  6. DRF API endpoint responses.
- Browser subagent validation of dashboard, patient workflow, bed grid, OPD consultation, and printable sheets.

---

## 6. Verification Plan

### Automated Tests
- Run `python manage.py test` covering:
  - `accounts.tests.test_auth_and_rbac`
  - `patients.tests.test_patient_mrn`
  - `appointments.tests.test_appointment_booking_and_double_booking`
  - `prescriptions.tests.test_prescription_and_pharmacy_dispense`
  - `billing.tests.test_billing_and_payments`
  - `api.tests.test_api_endpoints`

### Manual & Visual Verification
- Start local development server with `python manage.py runserver 127.0.0.1:8000`.
- Use browser agent to verify:
  - Login as Super Admin / Hospital Admin: View KPI dashboard, charts, quick actions.
  - Login as Doctor: Open OPD Workbench, record consultation, vitals, write prescription.
  - Login as Receptionist: Register patient, book appointment, call next token in queue.
  - Login as Nurse: View Ward & Bed visual layout, record vital signs.
  - Login as Pharmacist: View low-stock/expiry alerts, dispense prescription.
  - Login as Lab Tech: Record lab test results, check out-of-range indicator, view printable report.
  - Login as Patient: Check patient portal, view medical timeline and prescriptions.
  - Verify responsive layouts across mobile (375px), tablet (768px), and desktop (1440px).
