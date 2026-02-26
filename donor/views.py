from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import FoodListing, FoodRequest
from .forms import FoodListingForm

@login_required
def dashboard(request):
    if request.user.profile.role != 'donor':
        return redirect('accounts:home')

    food_listings = FoodListing.objects.filter(donor=request.user)
    total_food_posted = food_listings.count()
    active_requests = FoodRequest.objects.filter(food_listing__donor=request.user, status__in=['pending', 'approved']).count()
    donated_food_count = food_listings.filter(status='donated').count()
    supported_centers = FoodRequest.objects.filter(
        food_listing__donor=request.user,
        status='completed'
    ).values('requester').distinct().count()

    # Calculate donation increase percentage vs last month
    from django.utils import timezone
    from datetime import timedelta
    now = timezone.now()
    current_month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    last_month_start = (current_month_start - timedelta(days=1)).replace(day=1)
    last_month_end = current_month_start - timedelta(seconds=1)

    current_month_donations = food_listings.filter(
        status='donated',
        updated_at__gte=current_month_start
    ).count()
    last_month_donations = food_listings.filter(
        status='donated',
        updated_at__gte=last_month_start,
        updated_at__lte=last_month_end
    ).count()

    if last_month_donations > 0:
        donation_increase_percentage = round(((current_month_donations - last_month_donations) / last_month_donations) * 100)
    else:
        donation_increase_percentage = 0 if current_month_donations == 0 else 100

    # Get expiring soon food (within 24 hours)
    from django.utils import timezone
    from datetime import timedelta
    expiring_soon = food_listings.filter(
        expiry_time__lte=timezone.now() + timedelta(hours=24),
        status='available'
    )

    # Get recent activity (last 5 food listings)
    recent_activity = food_listings.order_by('-created_at')[:5]

    context = {
        'food_listings': food_listings,
        'total_food_posted': total_food_posted,
        'active_requests': active_requests,
        'donated_food_count': donated_food_count,
        'supported_centers': supported_centers,
        'donation_increase_percentage': donation_increase_percentage,
        'expiring_soon': expiring_soon,
        'recent_activity': recent_activity,
    }
    return render(request, 'donor/dashboard.html', context)

@login_required
def add_food(request):
    if request.user.profile.role != 'donor':
        return redirect('accounts:home')

    if request.method == 'POST':
        form = FoodListingForm(request.POST)
        if form.is_valid():
            food_listing = form.save(commit=False)
            food_listing.donor = request.user

            # Handle location fields from JavaScript
            latitude = request.POST.get('latitude')
            longitude = request.POST.get('longitude')
            pickup_location = request.POST.get('pickup_location')

            if latitude and longitude:
                food_listing.latitude = float(latitude)
                food_listing.longitude = float(longitude)
                food_listing.pickup_location = pickup_location or f"{latitude}, {longitude}"

            food_listing.save()
            messages.success(request, 'Food listing added successfully!')
            return redirect('donor:dashboard')
    else:
        form = FoodListingForm()

    context = {
        'form': form,
    }
    return render(request, 'donor/add_food.html', context)

@login_required
def manage_food(request):
    if request.user.profile.role != 'donor':
        return redirect('accounts:home')

    food_listings = FoodListing.objects.filter(donor=request.user)
    context = {
        'food_listings': food_listings,
    }
    return render(request, 'donor/manage_food.html', context)

@login_required
def view_requests(request, food_id):
    if request.user.profile.role != 'donor':
        return redirect('accounts:home')

    food = get_object_or_404(FoodListing, id=food_id, donor=request.user)
    requests = FoodRequest.objects.filter(food_listing=food)
    context = {
        'food': food,
        'requests': requests,
    }
    return render(request, 'donor/view_requests.html', context)

@login_required
def view_all_requests(request):
    if request.user.profile.role != 'donor':
        return redirect('accounts:home')

    requests = FoodRequest.objects.filter(food_listing__donor=request.user).order_by('-requested_at')
    context = {
        'requests': requests,
    }
    return render(request, 'donor/view_all_requests.html', context)

@login_required
def mark_expired(request, food_id):
    if request.user.profile.role != 'donor':
        return redirect('accounts:home')

    food = get_object_or_404(FoodListing, id=food_id, donor=request.user)
    food.status = 'expired'
    food.save()
    messages.success(request, 'Food marked as expired.')
    return redirect('donor:manage_food')

@login_required
def delete_food(request, food_id):
    if request.user.profile.role != 'donor':
        return redirect('accounts:home')

    food = get_object_or_404(FoodListing, id=food_id, donor=request.user)
    food.delete()
    messages.success(request, 'Food listing deleted.')
    return redirect('donor:manage_food')

@login_required
def approve_request(request, request_id):
    if request.user.profile.role != 'donor':
        return redirect('accounts:home')

    food_request = get_object_or_404(FoodRequest, id=request_id, food_listing__donor=request.user)
    food_request.status = 'approved'
    food_request.save()
    messages.success(request, 'Request approved successfully!')
    return redirect('donor:view_requests', food_id=food_request.food_listing.id)

@login_required
def reject_request(request, request_id):
    if request.user.profile.role != 'donor':
        return redirect('accounts:home')

    food_request = get_object_or_404(FoodRequest, id=request_id, food_listing__donor=request.user)
    food_request.status = 'rejected'
    food_request.save()
    messages.success(request, 'Request rejected.')
    return redirect('donor:view_requests', food_id=food_request.food_listing.id)

@login_required
def complete_request(request, request_id):
    if request.user.profile.role != 'donor':
        return redirect('accounts:home')

    food_request = get_object_or_404(FoodRequest, id=request_id, food_listing__donor=request.user)
    food_request.status = 'completed'
    food_request.save()
    # Optionally mark the food listing as donated if all requests are completed
    food_listing = food_request.food_listing
    if not food_listing.requests.filter(status__in=['pending', 'approved']).exists():
        food_listing.status = 'donated'
        food_listing.save()
    messages.success(request, 'Request marked as completed!')
    return redirect('donor:view_requests', food_id=food_request.food_listing.id)

@login_required
def view_feedback(request):
    if request.user.profile.role != 'donor':
        return redirect('accounts:home')

    from receiver.models import Feedback
    feedback_list = Feedback.objects.filter(
        food_request__food_listing__donor=request.user
    ).select_related('food_request__food_listing', 'receiver').order_by('-created_at')

    context = {
        'feedback_list': feedback_list,
    }
    return render(request, 'donor/view_feedback.html', context)
