/**
 * APEX HOSPITAL MANAGEMENT SYSTEM - CORE JAVASCRIPT
 * Interactive UI components, Tab management, Vitals calculations, Modals & Notifications
 */

document.addEventListener('DOMContentLoaded', function () {
    // 1. Mobile Sidebar Toggle
    const sidebarToggleBtn = document.getElementById('sidebarToggleBtn');
    const appSidebar = document.querySelector('.app-sidebar');

    if (sidebarToggleBtn && appSidebar) {
        sidebarToggleBtn.addEventListener('click', function () {
            appSidebar.classList.toggle('sidebar-open');
        });

        // Close sidebar when clicking outside on mobile
        document.addEventListener('click', function (e) {
            if (window.innerWidth <= 1024) {
                if (!appSidebar.contains(e.target) && !sidebarToggleBtn.contains(e.target) && appSidebar.classList.contains('sidebar-open')) {
                    appSidebar.classList.remove('sidebar-open');
                }
            }
        });
    }

    // 2. Dynamic Tab Switching
    const tabButtons = document.querySelectorAll('.tab-btn');
    tabButtons.forEach(btn => {
        btn.addEventListener('click', function () {
            const targetId = this.getAttribute('data-tab');
            const parentContainer = this.closest('.tab-wrapper') || document;

            // Remove active from sibling tabs
            parentContainer.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
            parentContainer.querySelectorAll('.tab-pane').forEach(p => p.classList.remove('active'));

            // Activate current
            this.classList.add('active');
            const targetPane = document.getElementById(targetId);
            if (targetPane) {
                targetPane.classList.add('active');
            }
        });
    });

    // 3. BMI Auto-Calculation Helper
    const heightInput = document.getElementById('id_height_cm');
    const weightInput = document.getElementById('id_weight_kg');
    const bmiInput = document.getElementById('id_bmi');

    function calculateBMI() {
        if (heightInput && weightInput && bmiInput) {
            const height = parseFloat(heightInput.value);
            const weight = parseFloat(weightInput.value);
            if (height > 0 && weight > 0) {
                const heightM = height / 100.0;
                const bmi = (weight / (heightM * heightM)).toFixed(1);
                bmiInput.value = bmi;
            }
        }
    }

    if (heightInput && weightInput) {
        heightInput.addEventListener('input', calculateBMI);
        weightInput.addEventListener('input', calculateBMI);
    }

    // 4. Modal Open/Close Management
    document.querySelectorAll('[data-modal-target]').forEach(trigger => {
        trigger.addEventListener('click', function () {
            const modalId = this.getAttribute('data-modal-target');
            const modal = document.getElementById(modalId);
            if (modal) {
                modal.style.display = 'flex';
            }
        });
    });

    document.querySelectorAll('[data-modal-close]').forEach(closeBtn => {
        closeBtn.addEventListener('click', function () {
            const modal = this.closest('.modal-overlay');
            if (modal) {
                modal.style.display = 'none';
            }
        });
    });

    // Close modal on ESC key
    document.addEventListener('keydown', function (e) {
        if (e.key === 'Escape') {
            document.querySelectorAll('.modal-overlay').forEach(modal => {
                modal.style.display = 'none';
            });
        }
    });

    // 5. Toast Notification Dismissal
    document.querySelectorAll('.alert-dismissible .btn-close').forEach(btn => {
        btn.addEventListener('click', function () {
            const alert = this.closest('.alert');
            if (alert) {
                alert.style.opacity = '0';
                setTimeout(() => alert.remove(), 200);
            }
        });
    });

    // 6. Print Trigger Helper
    document.querySelectorAll('[data-action="print"]').forEach(btn => {
        btn.addEventListener('click', function () {
            window.print();
        });
    });
});
