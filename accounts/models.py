from django.db import models
from django.contrib.auth.models import User

class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    phone = models.CharField(max_length=15)
    ROLE_CHOICES = [
        ('donor', 'Donor'),
        ('receiver', 'Receiver'),
        ('admin', 'Admin'),
    ]
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='donor')
    location = models.CharField(max_length=100)
    is_verified = models.BooleanField(default=False)
    is_blocked = models.BooleanField(default=False)
    license_document = models.FileField(upload_to='licenses/', null=True, blank=True, help_text='Upload government verified license (PDF only)')

    def __str__(self):
        return f'{self.user.username} - {self.role}'

class ActivityLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    action = models.CharField(max_length=100)
    description = models.TextField()
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    ACTION_CHOICES = [
        ('login', 'User Login'),
        ('logout', 'User Logout'),
        ('register', 'User Registration'),
        ('food_added', 'Food Listing Added'),
        ('food_updated', 'Food Listing Updated'),
        ('food_deleted', 'Food Listing Deleted'),
        ('request_made', 'Food Request Made'),
        ('request_approved', 'Request Approved'),
        ('request_rejected', 'Request Rejected'),
        ('request_completed', 'Request Completed'),
        ('profile_updated', 'Profile Updated'),
    ]

    action_type = models.CharField(max_length=20, choices=ACTION_CHOICES, default='login')

    def __str__(self):
        return f'{self.action} - {self.user.username if self.user else "System"} - {self.created_at}'

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Activity Log'
        verbose_name_plural = 'Activity Logs'


class ContactSalesInquiry(models.Model):
    INQUIRY_TYPE_CHOICES = [
        ('partnership', 'Partnership'),
        ('bulk_donation', 'Bulk Donation'),
        ('sponsorship', 'Sponsorship'),
        ('other', 'Other'),
    ]
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('reviewed', 'Reviewed'),
        ('resolved', 'Resolved'),
    ]
    organization_name = models.CharField(max_length=200)
    contact_name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=20, blank=True)
    inquiry_type = models.CharField(max_length=20, choices=INQUIRY_TYPE_CHOICES, default='other')
    message = models.TextField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Contact Sales Inquiry'
        verbose_name_plural = 'Contact Sales Inquiries'

    def __str__(self):
        return f"Inquiry from {self.organization_name} ({self.contact_name})"
