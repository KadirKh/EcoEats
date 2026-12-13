from django.contrib.auth.models import User
from django.test import TestCase, modify_settings, override_settings
from django.urls import reverse

from .models import Profile


@override_settings(
    STORAGES={
        'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
        'staticfiles': {
            'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage',
        },
    }
)
class ProfileRoleSecurityTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='member', password='test-password')
        self.profile = Profile.objects.create(
            user=self.user,
            phone='1111111111',
            role='donor',
            location='Old location',
            is_verified=True,
        )

    def test_profile_edit_ignores_submitted_admin_role(self):
        self.client.force_login(self.user)

        response = self.client.post(
            reverse('accounts:edit_profile'),
            {
                'phone': '2222222222',
                'role': 'admin',
                'location': 'New location',
            },
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('accounts:profile'))
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.role, 'donor')
        self.assertEqual(self.profile.phone, '2222222222')
        self.assertEqual(self.profile.location, 'New location')

    def test_non_admin_cannot_promote_another_user(self):
        target = User.objects.create_user(username='target', password='test-password')
        target_profile = Profile.objects.create(
            user=target,
            phone='3333333333',
            role='receiver',
            location='Target location',
            is_verified=True,
        )
        self.client.force_login(self.user)

        response = self.client.get(
            reverse('adminpanel:promote_to_admin', args=[target.pk])
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('accounts:home'))
        target_profile.refresh_from_db()
        self.assertEqual(target_profile.role, 'receiver')

    @modify_settings(MIDDLEWARE={'remove': 'accounts.middleware.VerificationMiddleware'})
    def test_profile_creation_rejects_admin_role(self):
        user_without_profile = User.objects.create_user(
            username='new-member',
            password='test-password',
        )
        self.client.force_login(user_without_profile)

        response = self.client.post(
            reverse('accounts:create_profile'),
            {
                'phone': '4444444444',
                'role': 'admin',
                'location': 'New location',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(Profile.objects.filter(user=user_without_profile).exists())

    @modify_settings(MIDDLEWARE={'remove': 'accounts.middleware.VerificationMiddleware'})
    def test_profile_creation_accepts_a_standard_role(self):
        user_without_profile = User.objects.create_user(
            username='new-donor',
            password='test-password',
        )
        self.client.force_login(user_without_profile)

        response = self.client.post(
            reverse('accounts:create_profile'),
            {
                'phone': '5555555555',
                'role': 'donor',
                'location': 'New location',
            },
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('accounts:dashboard'))
        self.assertEqual(
            Profile.objects.get(user=user_without_profile).role,
            'donor',
        )

    def test_profile_creation_requires_authentication(self):
        response = self.client.get(reverse('accounts:create_profile'))

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            response.url,
            f"/accounts/login/?next={reverse('accounts:create_profile')}",
        )
