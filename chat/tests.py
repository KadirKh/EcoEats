from django.test import TestCase
from django.contrib.auth.models import User
from django.test import override_settings
from django.urls import reverse

from accounts.models import Profile
from .models import Message


@override_settings(
    STORAGES={
        'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
        'staticfiles': {
            'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage',
        },
    }
)
class ChatSecurityTests(TestCase):
    def setUp(self):
        self.sender = self.create_user('sender')
        self.recipient = self.create_user('recipient')
        self.other_user = self.create_user('other')

    def create_user(self, username):
        user = User.objects.create_user(username=username, password='test-password')
        Profile.objects.create(
            user=user,
            phone='1111111111',
            role='donor',
            location='Test location',
            is_verified=True,
        )
        return user

    def test_chat_page_escapes_stored_message_markup(self):
        Message.objects.create(
            sender=self.sender,
            receiver=self.recipient,
            content='<img src=x onerror=alert(1)>',
        )
        self.client.force_login(self.recipient)

        response = self.client.get(
            reverse('chat:chat', args=[self.sender.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '&lt;img src=x onerror=alert(1)&gt;')

    def test_message_poll_only_returns_messages_in_selected_pair(self):
        own_message = Message.objects.create(
            sender=self.sender,
            receiver=self.recipient,
            content='Visible to this pair',
        )
        Message.objects.create(
            sender=self.other_user,
            receiver=self.sender,
            content='Not part of this pair',
        )
        self.client.force_login(self.recipient)

        response = self.client.get(
            reverse('chat:get_messages', args=[self.sender.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [message['id'] for message in response.json()['messages']],
            [own_message.pk],
        )
