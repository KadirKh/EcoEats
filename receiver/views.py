from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q, Count
from django.http import JsonResponse
import json
from donor.models import FoodListing, FoodRequest
from donor.forms import FoodRequestForm
from .models import Feedback
from .forms import FeedbackForm

@login_required
def dashboard(request):
    if request.user.profile.role != 'receiver':
        return redirect('accounts:home')

    # Get user's requests with status badges
    user_requests = FoodRequest.objects.filter(requester=request.user).select_related('food_listing')

    food_listings = FoodListing.objects.filter(status='available')

    # Apply filters
    food_type = request.GET.get('food_type')
    location = request.GET.get('location')
    expiry_filter = request.GET.get('expiry')

    if food_type:
        food_listings = food_listings.filter(food_type=food_type)
    if location:
        food_listings = food_listings.filter(pickup_location__icontains=location)
    if expiry_filter:
        from django.utils import timezone
        now = timezone.now()
        if expiry_filter == '1h':
            food_listings = food_listings.filter(expiry_time__lte=now + timezone.timedelta(hours=1))
        elif expiry_filter == '6h':
            food_listings = food_listings.filter(expiry_time__lte=now + timezone.timedelta(hours=6))
        elif expiry_filter == '24h':
            food_listings = food_listings.filter(expiry_time__lte=now + timezone.timedelta(hours=24))

    # Get request counts for pipeline
    request_counts = FoodRequest.objects.filter(requester=request.user).values('status').annotate(count=Count('status')).order_by('status')

    # Convert to dict for template
    request_counts_dict = {item['status']: item['count'] for item in request_counts}

    # Prepare food listings JSON for JavaScript
    food_listings_json = json.dumps([
        {
            'id': food.id,
            'expiry_time': food.expiry_time.isoformat(),
            'pickup_location': food.pickup_location,
            'food_name': food.food_name,
            'food_type': food.food_type,
            'quantity': food.quantity,
            'donor': food.donor.username
        } for food in food_listings
    ])

    context = {
        'food_listings': food_listings,
        'user_requests': user_requests,
        'food_type': food_type,
        'location': location,
        'expiry_filter': expiry_filter,
        'request_counts': request_counts_dict,
        'food_listings_json': food_listings_json,
    }
    return render(request, 'receiver/dashboard.html', context)

@login_required
def food_detail(request, food_id):
    if request.user.profile.role != 'receiver':
        return redirect('accounts:home')

    food = get_object_or_404(FoodListing, id=food_id, status='available')
    form = FoodRequestForm()

    if request.method == 'POST':
        form = FoodRequestForm(request.POST)
        if form.is_valid():
            food_request = form.save(commit=False)
            food_request.food_listing = food
            food_request.requester = request.user
            food_request.save()
            food.status = 'requested'
            food.save()
            messages.success(request, 'Your request has been submitted successfully!')
            return redirect('receiver:dashboard')

    # Check if user has already requested this food
    has_requested = FoodRequest.objects.filter(food_listing=food, requester=request.user).exists()

    context = {
        'food': food,
        'form': form,
        'has_requested': has_requested,
    }
    return render(request, 'receiver/food_detail.html', context)

@login_required
def submit_feedback(request):
    if request.method == 'POST':
        request_id = request.POST.get('request_id')
        rating = request.POST.get('rating')
        feedback_text = request.POST.get('feedback_text', '')

        try:
            food_request = FoodRequest.objects.get(id=request_id, requester=request.user)
            feedback = Feedback.objects.create(
                food_request=food_request,
                receiver=request.user,
                rating=rating,
                feedback_text=feedback_text
            )
            messages.success(request, 'Thank you for your feedback!')
        except FoodRequest.DoesNotExist:
            messages.error(request, 'Request not found.')

    return redirect('receiver:dashboard')
