from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.models import User
from .models import Profile

class CustomUserCreationForm(UserCreationForm):
    first_name = forms.CharField(max_length=30, required=True)
    last_name = forms.CharField(max_length=30, required=True)
    phone = forms.CharField(max_length=15, required=True)
    # Exclude 'admin' from registration choices
    REGISTRATION_ROLE_CHOICES = [
        ('donor', 'Donor'),
        ('receiver', 'Receiver'),
    ]
    role = forms.ChoiceField(choices=REGISTRATION_ROLE_CHOICES, required=True)
    location = forms.CharField(max_length=100, required=True)
    license_document = forms.FileField(required=False, help_text='Upload government verified license (PDF only)')

    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name', 'email', 'password1', 'password2', 'phone', 'role', 'location', 'license_document')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for name, field in self.fields.items():
            widget = field.widget
            existing = widget.attrs.get('class', '')

            if isinstance(widget, forms.Select):
                widget.attrs['class'] = (existing + ' form-select').strip()
            else:
                widget.attrs['class'] = (existing + ' form-control').strip()

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
            Profile.objects.create(
                user=user,
                phone=self.cleaned_data['phone'],
                role=self.cleaned_data['role'],
                location=self.cleaned_data['location'],
                license_document=self.cleaned_data.get('license_document')
            )
        return user

class CustomAuthenticationForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for name, field in self.fields.items():
            widget = field.widget
            existing = widget.attrs.get('class', '')
            widget.attrs['class'] = (existing + ' form-control').strip()
