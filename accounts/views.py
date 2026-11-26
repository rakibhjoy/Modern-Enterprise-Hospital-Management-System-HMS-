from django.conf import settings
from django.http.request import split_domain_port
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from .demo_accounts import DEMO_ACCOUNTS
from .models import User, UserActivity
from .forms import LoginForm, PatientRegistrationForm, UserProfileForm, StaffUserCreationForm
from .decorators import admin_required
from patients.models import Patient, PatientTimelineEvent
from core.middleware import get_client_ip


def login_view(request):
    """User authentication with role-based routing."""
    if request.user.is_authenticated:
        return redirect('core:dashboard')

    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            remember_me = form.cleaned_data.get('remember_me', False)

            user = authenticate(request, username=username, password=password)
            # If failed, try email as username
            if not user:
                user_obj = User.objects.filter(email__iexact=username).first()
                if user_obj:
                    user = authenticate(request, username=user_obj.username, password=password)

            if user is not None:
                if user.is_active:
                    login(request, user)
                    if not remember_me:
                        request.session.set_expiry(0)  # Session expires when browser closes
                    else:
                        request.session.set_expiry(1209600)  # 2 weeks

                    # Log login activity
                    UserActivity.objects.create(
                        user=user,
                        ip_address=get_client_ip(request),
                        user_agent=request.META.get('HTTP_USER_AGENT', '')[:250],
                        session_key=request.session.session_key or '',
                    )

                    messages.success(request, f"Welcome back, {user.get_full_name() or user.username}!")
                    
                    next_url = request.GET.get('next')
                    if next_url:
                        return redirect(next_url)
                    return redirect('core:dashboard')
                else:
                    messages.error(request, "This account is currently inactive. Please contact administration.")
            else:
                messages.error(request, "Invalid username/email or password.")
    else:
        form = LoginForm()

    demo_accounts = []
    loopback_addresses = ('127.0.0.1', '::1')
    if (
        settings.DEBUG
        and request.META.get('REMOTE_ADDR') in loopback_addresses
        and split_domain_port(request.get_host())[0] in ('localhost', '127.0.0.1', '[::1]')
    ):
        active_accounts = set(
            User.objects.filter(
                username__in=[account.username for account in DEMO_ACCOUNTS],
                is_active=True,
            ).values_list('username', 'email', 'role')
        )
        demo_accounts = [
            account for account in DEMO_ACCOUNTS
            if (account.username, account.email, account.role) in active_accounts
        ]

    return render(request, 'accounts/login.html', {'form': form, 'demo_accounts': demo_accounts})


def logout_view(request):
    """Sign out user and terminate session."""
    logout(request)
    messages.info(request, "You have been successfully logged out.")
    return redirect('accounts:login')


def register_patient_view(request):
    """Self-service registration portal for new patients."""
    if request.user.is_authenticated:
        return redirect('core:dashboard')

    if request.method == 'POST':
        form = PatientRegistrationForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    username = form.cleaned_data['username']
                    password = form.cleaned_data['password']
                    email = form.cleaned_data.get('email', '')

                    # Check username uniqueness
                    if User.objects.filter(username=username).exists():
                        form.add_error('username', 'This username is already taken.')
                        return render(request, 'accounts/register.html', {'form': form})

                    # Create Patient User account
                    user = User.objects.create_user(
                        username=username,
                        email=email,
                        password=password,
                        first_name=form.cleaned_data['first_name'],
                        last_name=form.cleaned_data['last_name'],
                        role=User.Role.PATIENT,
                        phone_number=form.cleaned_data.get('phone', ''),
                        gender=form.cleaned_data.get('gender', 'O'),
                        date_of_birth=form.cleaned_data.get('date_of_birth'),
                        address=form.cleaned_data.get('address', ''),
                        city=form.cleaned_data.get('city', ''),
                        national_id=form.cleaned_data.get('national_id', ''),
                    )

                    # Create Patient Record
                    patient = form.save(commit=False)
                    patient.user = user
                    patient.save()

                    # Record Initial Timeline Event
                    PatientTimelineEvent.objects.create(
                        patient=patient,
                        event_type='REGISTRATION',
                        title='Patient Registered',
                        description=f"Patient {patient.full_name} registered via online portal.",
                        created_by=user,
                    )

                    # Auto-login newly registered patient
                    login(request, user)
                    messages.success(request, f"Welcome {patient.full_name}! Your Medical Record Number is {patient.mrn}.")
                    return redirect('core:dashboard')
            except Exception as e:
                messages.error(request, f"Registration failed: {e}")
    else:
        form = PatientRegistrationForm()

    return render(request, 'accounts/register.html', {'form': form})


@login_required
def profile_view(request):
    """View and update current user's profile information."""
    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Your profile has been updated successfully.")
            return redirect('accounts:profile')
    else:
        form = UserProfileForm(instance=request.user)

    activities = request.user.activities.all()[:10]
    return render(request, 'accounts/profile.html', {'form': form, 'activities': activities})


@admin_required
def user_list_view(request):
    """Admin directory of all staff and patient accounts."""
    role_filter = request.GET.get('role', '')
    search_query = request.GET.get('q', '')

    users = User.objects.all().select_related('hospital')
    if role_filter:
        users = users.filter(role=role_filter)
    if search_query:
        users = users.filter(username__icontains=search_query) | users.filter(first_name__icontains=search_query) | users.filter(last_name__icontains=search_query) | users.filter(email__icontains=search_query)

    return render(request, 'accounts/user_list.html', {
        'users': users,
        'role_filter': role_filter,
        'search_query': search_query,
        'roles': User.Role.choices,
    })


@admin_required
def user_create_view(request):
    """Admin staff user onboarding form."""
    if request.method == 'POST':
        form = StaffUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password'])
            user.save()
            messages.success(request, f"Staff account for {user.get_full_name() or user.username} ({user.get_role_display()}) created successfully.")
            return redirect('accounts:user_list')
    else:
        form = StaffUserCreationForm()

    return render(request, 'accounts/user_form.html', {'form': form, 'title': 'Create Staff Account'})


@admin_required
def user_toggle_status_view(request, user_id):
    """Toggle user active status."""
    target_user = get_object_or_404(User, id=user_id)
    if target_user == request.user:
        messages.error(request, "You cannot deactivate your own administrative account.")
    else:
        target_user.is_active = not target_user.is_active
        target_user.save()
        status_text = "activated" if target_user.is_active else "deactivated"
        messages.success(request, f"User {target_user.username} has been {status_text}.")
    return redirect('accounts:user_list')
