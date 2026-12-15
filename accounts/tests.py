from django.contrib.auth.models import User
from django.test import TestCase, override_settings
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

    def test_unverified_account_can_log_in(self):
        self.profile.is_verified = False
        self.profile.save(update_fields=['is_verified'])

        response = self.client.post(
            reverse('accounts:login'),
            {'username': self.user.username, 'password': 'test-password'},
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('accounts:dashboard'))
        self.assertIn('_auth_user_id', self.client.session)

    def test_account_without_profile_can_log_in_and_complete_profile(self):
        user_without_profile = User.objects.create_user(
            username='legacy-user',
            password='test-password',
        )

        login_response = self.client.post(
            reverse('accounts:login'),
            {'username': user_without_profile.username, 'password': 'test-password'},
        )
        dashboard_response = self.client.get(reverse('accounts:dashboard'))
        profile_response = self.client.get(reverse('accounts:create_profile'))

        self.assertEqual(login_response.status_code, 302)
        self.assertEqual(dashboard_response.status_code, 302)
        self.assertEqual(dashboard_response.url, reverse('accounts:create_profile'))
        self.assertEqual(profile_response.status_code, 200)

    def test_blocked_account_cannot_log_in(self):
        self.profile.is_blocked = True
        self.profile.save(update_fields=['is_blocked'])

        response = self.client.post(
            reverse('accounts:login'),
            {'username': self.user.username, 'password': 'test-password'},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Your account has been blocked.')
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_blocked_account_session_is_logged_out(self):
        self.client.force_login(self.user)
        self.profile.is_blocked = True
        self.profile.save(update_fields=['is_blocked'])

        response = self.client.get(reverse('accounts:profile'))

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('accounts:login'))
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_admin_can_block_and_unblock_accounts(self):
        admin = User.objects.create_user(username='admin', password='test-password')
        Profile.objects.create(
            user=admin,
            phone='6666666666',
            role='admin',
            location='Admin location',
            is_verified=True,
        )
        self.client.force_login(admin)
        toggle_url = reverse('adminpanel:toggle_user_status', args=[self.user.pk])

        block_response = self.client.post(toggle_url)

        self.assertEqual(block_response.status_code, 302)
        self.profile.refresh_from_db()
        self.assertTrue(self.profile.is_blocked)

        unblock_response = self.client.post(toggle_url)

        self.assertEqual(unblock_response.status_code, 302)
        self.profile.refresh_from_db()
        self.assertFalse(self.profile.is_blocked)

    def test_profile_creation_requires_authentication(self):
        response = self.client.get(reverse('accounts:create_profile'))

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            response.url,
            f"/accounts/login/?next={reverse('accounts:create_profile')}",
        )
