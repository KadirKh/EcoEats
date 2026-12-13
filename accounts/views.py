from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .forms import CustomUserCreationForm, CustomAuthenticationForm
from .models import Profile, ActivityLog, ContactSalesInquiry

def get_client_ip(request):
    """Get the client IP address from the request"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip

def home_view(request):
    community_centers_supported = 0
    if request.user.is_authenticated:
        try:
            if request.user.profile.role == 'donor':
                # Count unique receivers who have received donations from this donor
                from donor.models import Request
                community_centers_supported = Request.objects.filter(
                    food_listing__donor=request.user,
                    status='completed'
                ).values('receiver').distinct().count()
        except:
            pass
    return render(request, 'home.html', {'community_centers_supported': community_centers_supported})

def register_view(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST, request.FILES)
        if form.is_valid():
            user = form.save()
            login(request, user)
            # Log registration activity
            ActivityLog.objects.create(
                user=user,
                action='User Registration',
                description=f'New user {user.username} registered',
                action_type='register',
                ip_address=get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', '')
            )
            messages.success(request, 'Registration successful!')
            return redirect('accounts:dashboard')
    else:
        form = CustomUserCreationForm()
    return render(request, 'accounts/register.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        form = CustomAuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = authenticate(username=form.cleaned_data['username'], password=form.cleaned_data['password'])
            if user is not None:
                try:
                    if not user.profile.is_verified:
                        messages.error(request, 'Your account has been blocked. Please contact support.')
                        return render(request, 'accounts/login.html', {'form': form})
                except Profile.DoesNotExist:
                    messages.error(request, 'Your account has been blocked. Please contact support.')
                    return render(request, 'accounts/login.html', {'form': form})
                login(request, user)
                # Log login activity
                ActivityLog.objects.create(
                    user=user,
                    action='User Login',
                    description=f'User {user.username} logged in',
                    action_type='login',
                    ip_address=get_client_ip(request),
                    user_agent=request.META.get('HTTP_USER_AGENT', '')
                )
                messages.success(request, 'Login successful!')
                return redirect('accounts:dashboard')
    else:
        form = CustomAuthenticationForm()
    return render(request, 'accounts/login.html', {'form': form})

def logout_view(request):
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('accounts:home')

@login_required
def dashboard_view(request):
    try:
        profile = request.user.profile
    except:
        # If profile doesn't exist, redirect to profile creation
        return redirect('accounts:create_profile')
    
    if profile.role == 'donor':
        return redirect('donor:dashboard')
    elif profile.role == 'receiver':
        return redirect('receiver:dashboard')
    elif profile.role == 'admin':
        return redirect('adminpanel:dashboard')
    else:
        return redirect('/')

@login_required
def profile_view(request):
    try:
        profile = request.user.profile
    except Profile.DoesNotExist:
        return redirect('accounts:create_profile')

    return render(request, 'accounts/profile.html', {'profile': profile})

@login_required
def edit_profile_view(request):
    try:
        profile = request.user.profile
    except Profile.DoesNotExist:
        return redirect('accounts:create_profile')

    if request.method == 'POST':
        phone = request.POST.get('phone')
        location = request.POST.get('location')
        license_document = request.FILES.get('license_document')

        if phone and location:
            profile.phone = phone
            profile.location = location
            if license_document:
                profile.license_document = license_document
            profile.save()
            # Log profile update activity
            ActivityLog.objects.create(
                user=request.user,
                action='Profile Updated',
                description=f'User {request.user.username} updated their profile',
                action_type='profile_updated',
                ip_address=get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', '')
            )
            messages.success(request, 'Profile updated successfully!')
            return redirect('accounts:profile')
        else:
            messages.error(request, 'All fields are required.')

    return render(request, 'accounts/edit_profile.html', {'profile': profile})

@login_required
def contact_sales_view(request):
    if request.method == 'POST':
        organization_name = request.POST.get('organization_name', '').strip()
        contact_name = request.POST.get('contact_name', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        inquiry_type = request.POST.get('inquiry_type', 'other')
        message = request.POST.get('message', '').strip()

        if organization_name and contact_name and email and message:
            ContactSalesInquiry.objects.create(
                organization_name=organization_name,
                contact_name=contact_name,
                email=email,
                phone=phone,
                inquiry_type=inquiry_type,
                message=message,
            )
            messages.success(request, 'Thank you! Your inquiry has been submitted. Our team will reach out soon.')
            return redirect('accounts:home')
        else:
            messages.error(request, 'Please fill in all required fields.')

    inquiry_types = ContactSalesInquiry.INQUIRY_TYPE_CHOICES
    return render(request, 'accounts/contact_sales.html', {'inquiry_types': inquiry_types})


@login_required
def create_profile_view(request):
    if hasattr(request.user, 'profile'):
        return redirect('accounts:dashboard')

    if request.method == 'POST':
        phone = request.POST.get('phone')
        role = request.POST.get('role')
        location = request.POST.get('location')
        if phone and role in ('donor', 'receiver') and location:
            Profile.objects.create(user=request.user, phone=phone, role=role, location=location)
            messages.success(request, 'Profile created successfully!')
            return redirect('accounts:dashboard')
        else:
            messages.error(request, 'Please provide valid profile details and select a valid role.')

    return render(request, 'accounts/create_profile.html')
