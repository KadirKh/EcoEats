from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.models import User
from django.db.models import Count
from django.db.models.functions import TruncDate
from datetime import timedelta
from django.utils import timezone
import json
from accounts.models import Profile, ActivityLog, ContactSalesInquiry
from donor.models import FoodListing, FoodRequest
from receiver.models import Report
from django.core.exceptions import ObjectDoesNotExist


def _get_profile(user):
    try:
        return user.profile
    except (ObjectDoesNotExist, AttributeError):
        return None


def _ensure_profile(user):
    profile = _get_profile(user)
    if profile is not None:
        return profile

    profile, _ = Profile.objects.get_or_create(
        user=user,
        defaults={
            'phone': '',
            'location': '',
        },
    )
    return profile


def _is_admin(user):
    if not getattr(user, 'is_authenticated', False):
        return False
    if user.is_superuser:
        return True
    profile = _get_profile(user)
    return profile is not None and profile.role == 'admin'

@login_required
def dashboard(request):
    if not _is_admin(request.user):
        return redirect('accounts:home')

    # Statistics
    total_users = User.objects.count()
    total_food_saved = FoodRequest.objects.filter(status='completed').count()
    active_donations = FoodListing.objects.filter(status__in=['available', 'requested']).count()

    # Analytics data for last 30 days
    end_date = timezone.now().date()
    start_date = end_date - timedelta(days=30)

    # Food saved per day
    food_saved_data = FoodRequest.objects.filter(
        status='completed',
        requested_at__date__gte=start_date,
        requested_at__date__lte=end_date
    ).annotate(date=TruncDate('requested_at')).values('date').annotate(count=Count('id')).order_by('date')

    food_saved_labels = []
    food_saved_values = []
    current_date = start_date
    while current_date <= end_date:
        food_saved_labels.append(current_date.strftime('%Y-%m-%d'))
        count = next((item['count'] for item in food_saved_data if item['date'] == current_date), 0)
        food_saved_values.append(count)
        current_date += timedelta(days=1)

    # Donation trends per day
    donation_data = FoodListing.objects.filter(
        created_at__date__gte=start_date,
        created_at__date__lte=end_date
    ).annotate(date=TruncDate('created_at')).values('date').annotate(count=Count('id')).order_by('date')

    donation_trends_labels = []
    donation_trends_values = []
    current_date = start_date
    while current_date <= end_date:
        donation_trends_labels.append(current_date.strftime('%Y-%m-%d'))
        count = next((item['count'] for item in donation_data if item['date'] == current_date), 0)
        donation_trends_values.append(count)
        current_date += timedelta(days=1)

    context = {
        'total_users': total_users,
        'total_food_saved': total_food_saved,
        'active_donations': active_donations,
        'food_saved_labels': json.dumps(food_saved_labels),
        'food_saved_values': json.dumps(food_saved_values),
        'donation_trends_labels': json.dumps(donation_trends_labels),
        'donation_trends_values': json.dumps(donation_trends_values),
    }
    return render(request, 'adminpanel/dashboard.html', context)

@login_required
def view_users(request):
    if not _is_admin(request.user):
        return redirect('accounts:home')

    user_ids = list(User.objects.values_list('id', flat=True))
    existing_profile_user_ids = set(Profile.objects.values_list('user_id', flat=True))
    missing_profile_user_ids = [user_id for user_id in user_ids if user_id not in existing_profile_user_ids]

    if missing_profile_user_ids:
        Profile.objects.bulk_create(
            [
                Profile(user_id=user_id, phone='', location='')
                for user_id in missing_profile_user_ids
            ],
            ignore_conflicts=True,
        )

    users = User.objects.select_related('profile').all()
    context = {
        'users': users,
    }
    return render(request, 'adminpanel/view_users.html', context)

@login_required
def toggle_user_status(request, user_id):
    if not _is_admin(request.user):
        return redirect('accounts:home')

    user = get_object_or_404(User, id=user_id)
    profile = _ensure_profile(user)

    if profile.is_blocked:
        profile.is_blocked = False
        messages.success(request, f'User {user.username} has been unblocked.')
    else:
        profile.is_blocked = True
        messages.success(request, f'User {user.username} has been blocked.')

    profile.save(update_fields=['is_blocked'])
    return redirect('adminpanel:view_users')

@login_required
def user_detail(request, user_id):
    if not _is_admin(request.user):
        return redirect('accounts:home')

    user = get_object_or_404(User, id=user_id)
    profile = _ensure_profile(user)

    # Get user's food listings (if donor)
    food_listings = FoodListing.objects.filter(donor=user).select_related('donor')

    # Get user's food requests (if receiver)
    food_requests = FoodRequest.objects.filter(requester=user).select_related('food_listing__donor')

    # Get user's activity logs
    activity_logs = ActivityLog.objects.filter(user=user).order_by('-created_at')[:10]  # Last 10 activities

    context = {
        'user': user,
        'profile': profile,
        'food_listings': food_listings,
        'food_requests': food_requests,
        'activity_logs': activity_logs,
    }
    return render(request, 'adminpanel/user_detail.html', context)

@login_required
def view_food_listings(request):
    if not _is_admin(request.user):
        return redirect('accounts:home')

    from .forms import FoodListingFilterForm

    food_listings = FoodListing.objects.select_related('donor').all()
    filter_form = FoodListingFilterForm(request.GET)

    if filter_form.is_valid():
        # Apply filters
        food_name = filter_form.cleaned_data.get('food_name')
        if food_name:
            food_listings = food_listings.filter(food_name__icontains=food_name)

        food_type = filter_form.cleaned_data.get('food_type')
        if food_type:
            food_listings = food_listings.filter(food_type=food_type)

        status = filter_form.cleaned_data.get('status')
        if status:
            food_listings = food_listings.filter(status=status)

        donor = filter_form.cleaned_data.get('donor')
        if donor:
            food_listings = food_listings.filter(donor=donor)

        min_quantity = filter_form.cleaned_data.get('min_quantity')
        if min_quantity is not None:
            food_listings = food_listings.filter(quantity__gte=min_quantity)

        max_quantity = filter_form.cleaned_data.get('max_quantity')
        if max_quantity is not None:
            food_listings = food_listings.filter(quantity__lte=max_quantity)

        expiry_from = filter_form.cleaned_data.get('expiry_from')
        if expiry_from:
            food_listings = food_listings.filter(expiry_time__gte=expiry_from)

        expiry_to = filter_form.cleaned_data.get('expiry_to')
        if expiry_to:
            food_listings = food_listings.filter(expiry_time__lte=expiry_to)

        pickup_location = filter_form.cleaned_data.get('pickup_location')
        if pickup_location:
            food_listings = food_listings.filter(pickup_location__icontains=pickup_location)

    context = {
        'food_listings': food_listings,
        'filter_form': filter_form,
    }
    return render(request, 'adminpanel/view_food_listings.html', context)

@login_required
def view_reports(request):
    if not _is_admin(request.user):
        return redirect('accounts:home')

    reports = Report.objects.select_related('reporter', 'food_request__food_listing').all()

    status_filter = request.GET.get('status', '')
    if status_filter:
        reports = reports.filter(status=status_filter)

    report_type_filter = request.GET.get('report_type', '')
    if report_type_filter:
        reports = reports.filter(report_type=report_type_filter)

    context = {
        'reports': reports,
        'status_filter': status_filter,
        'report_type_filter': report_type_filter,
        'report_type_choices': Report.REPORT_TYPE_CHOICES,
        'status_choices': Report.STATUS_CHOICES,
    }
    return render(request, 'adminpanel/view_reports.html', context)


@login_required
def update_report_status(request, report_id):
    if not _is_admin(request.user):
        return redirect('accounts:home')
    if request.method == 'POST':
        report = get_object_or_404(Report, id=report_id)
        new_status = request.POST.get('status')
        if new_status in dict(Report.STATUS_CHOICES):
            report.status = new_status
            report.save()
            messages.success(request, f'Report status updated to {report.get_status_display()}.')
    return redirect('adminpanel:view_reports')


@login_required
def view_inquiries(request):
    if not _is_admin(request.user):
        return redirect('accounts:home')

    inquiries = ContactSalesInquiry.objects.all()

    status_filter = request.GET.get('status', '')
    if status_filter:
        inquiries = inquiries.filter(status=status_filter)

    inquiry_type_filter = request.GET.get('inquiry_type', '')
    if inquiry_type_filter:
        inquiries = inquiries.filter(inquiry_type=inquiry_type_filter)

    context = {
        'inquiries': inquiries,
        'status_filter': status_filter,
        'inquiry_type_filter': inquiry_type_filter,
        'inquiry_type_choices': ContactSalesInquiry.INQUIRY_TYPE_CHOICES,
        'status_choices': ContactSalesInquiry.STATUS_CHOICES,
    }
    return render(request, 'adminpanel/view_inquiries.html', context)


@login_required
def update_inquiry_status(request, inquiry_id):
    if not _is_admin(request.user):
        return redirect('accounts:home')
    if request.method == 'POST':
        inquiry = get_object_or_404(ContactSalesInquiry, id=inquiry_id)
        new_status = request.POST.get('status')
        if new_status in dict(ContactSalesInquiry.STATUS_CHOICES):
            inquiry.status = new_status
            inquiry.save()
            messages.success(request, f'Inquiry status updated to {inquiry.get_status_display()}.')
    return redirect('adminpanel:view_inquiries')


@login_required
def promote_to_admin(request, user_id):
    if not _is_admin(request.user):
        return redirect('accounts:home')

    user = get_object_or_404(User, id=user_id)
    profile = _ensure_profile(user)

    if profile.role != 'admin':
        profile.role = 'admin'
        profile.save()
        messages.success(request, f'User {user.username} has been promoted to admin.')
    else:
        messages.warning(request, f'User {user.username} is already an admin.')

    return redirect('adminpanel:view_users')
