from django import forms
from .models import FoodListing, FoodRequest

class FoodListingForm(forms.ModelForm):
    class Meta:
        model = FoodListing
        fields = ['food_name', 'food_type', 'quantity', 'prepared_time', 'expiry_time', 'notes']
        widgets = {
            'prepared_time': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'expiry_time': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'notes': forms.Textarea(attrs={'rows': 3}),
        }

class FoodRequestForm(forms.ModelForm):
    class Meta:
        model = FoodRequest
        fields = ['pickup_time', 'contact_person', 'contact_number', 'vehicle_info']
        widgets = {
            'pickup_time': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        }
