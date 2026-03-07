from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator

class Feedback(models.Model):
    food_request = models.OneToOneField('donor.FoodRequest', on_delete=models.CASCADE, related_name='feedback')
    receiver = models.ForeignKey(User, on_delete=models.CASCADE)
    rating = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text="Rate the food quality and donation experience (1-5)"
    )
    feedback_text = models.TextField(blank=True, null=True, help_text="Optional feedback about the food and donation process")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Feedback by {self.receiver.username} for {self.food_request.food_listing.food_name}"


class Report(models.Model):
    REPORT_TYPE_CHOICES = [
        ('food_quality', 'Food Quality Issue'),
        ('donation_issue', 'Donation Issue'),
        ('user_concern', 'User Concern'),
        ('other', 'Other'),
    ]
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('reviewed', 'Reviewed'),
        ('resolved', 'Resolved'),
    ]
    reporter = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reports')
    food_request = models.ForeignKey(
        'donor.FoodRequest', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='reports'
    )
    report_type = models.CharField(max_length=20, choices=REPORT_TYPE_CHOICES, default='other')
    subject = models.CharField(max_length=200)
    description = models.TextField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Report by {self.reporter.username}: {self.subject}"
