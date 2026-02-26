from django.urls import path

from . import views

app_name = 'receiver'

urlpatterns = [
    path('dashboard/', views.dashboard, name='dashboard'),
    path('food/<int:food_id>/', views.food_detail, name='food_detail'),
    path('submit-feedback/', views.submit_feedback, name='submit_feedback'),
]
