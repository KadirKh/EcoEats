# TODO: Add Contact Number to Food Request Form

## Steps to Complete:
- [x] Add contact_number field to FoodRequest model in donor/models.py
- [x] Create and run migration for the new contact_number field
- [x] Update FoodRequestForm in donor/forms.py to include contact_number field
- [x] Update templates/receiver/food_detail.html to include contact number input in the form
- [x] Update templates/donor/view_requests.html to display the contact number for donors
- [x] Update templates/donor/view_all_requests.html to display the contact number for donors
- [x] Test the changes to ensure contact number is saved and displayed correctly

# TODO: Implement Advanced Filters for Global Food Listings

## Steps to Complete:
- [x] Create FoodListingFilterForm in adminpanel/forms.py with fields for food_name, food_type, status, donor, quantity range, expiry date range, and pickup_location
- [x] Update view_food_listings view in adminpanel/views.py to handle GET parameters and apply filters to the FoodListing queryset
- [x] Update templates/adminpanel/view_food_listings.html to make the Advanced Filters button open a modal
- [x] Add modal with filter form fields in the template
- [x] Test the advanced filters functionality - Django check passed with no issues

# TODO: Implement Feedback Form for Receivers on Completed Food Requests

## Steps to Complete:
- [x] Create Feedback model in receiver/models.py with OneToOneField to FoodRequest
- [x] Create FeedbackForm in receiver/forms.py with rating (1-5 stars) and feedback_text fields
- [x] Add submit_feedback view in receiver/views.py to handle feedback submission
- [x] Add URL pattern for feedback submission in receiver/urls.py
- [x] Update receiver dashboard template to display completed requests with feedback options
- [x] Add star rating JavaScript functionality to the dashboard template
- [x] Create and run migrations for the Feedback model
- [x] Test the feedback functionality to ensure forms work correctly
