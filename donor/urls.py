from django.urls import path
from . import views

app_name = 'donor'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('add-food/', views.add_food, name='add_food'),
    path('manage-food/', views.manage_food, name='manage_food'),
    path('view-requests/<int:food_id>/', views.view_requests, name='view_requests'),
    path('view-all-requests/', views.view_all_requests, name='view_all_requests'),
    path('mark-expired/<int:food_id>/', views.mark_expired, name='mark_expired'),
    path('delete-food/<int:food_id>/', views.delete_food, name='delete_food'),
    path('approve-request/<int:request_id>/', views.approve_request, name='approve_request'),
    path('reject-request/<int:request_id>/', views.reject_request, name='reject_request'),
    path('complete-request/<int:request_id>/', views.complete_request, name='complete_request'),
    path('view-feedback/', views.view_feedback, name='view_feedback'),
]
