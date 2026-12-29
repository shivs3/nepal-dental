from datetime import timedelta
from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone

from .models import OTPVerification, User

PASSWORD = 'Long-enough-9!'


class OtpTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(email='a@example.com', password=PASSWORD, first_name='A', last_name='B')
        self.otp = OTPVerification.objects.create(
            user=self.user, otp_type='password_reset', otp_code='123456',
            expires_at=timezone.now() + timedelta(minutes=10))

    def reset(self, code, email='a@example.com'):
        return self.client.post('/api/v1/auth/password-reset/confirm/', {
            'email': email, 'otp_code': code, 'new_password': 'Another-one-8!', 'confirm_password': 'Another-one-8!',
        }, content_type='application/json')

    def test_right_code(self):
        self.assertEqual(self.reset('123456').status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('Another-one-8!'))
        self.assertEqual(self.reset('123456').status_code, 400)

    def test_guessing_is_stopped(self):
        for n in range(5):
            self.assertEqual(self.reset(f'00000{n}').status_code, 400)
        self.assertEqual(self.reset('123456').status_code, 400)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(PASSWORD))

    def test_unknown_email_looks_the_same(self):
        self.assertEqual(self.reset('1', 'nobody@example.com').json(), self.reset('1').json())


@override_settings(GOOGLE_CLIENT_ID='test')
class GoogleTests(TestCase):
    def sign_in(self, verified=True, **body):
        cache.clear()
        with patch('google.oauth2.id_token.verify_oauth2_token',
                   return_value={'email': 'g@example.com', 'email_verified': verified, 'given_name': 'G'}):
            return self.client.post('/api/v1/auth/google/', {'token': 't', **body}, content_type='application/json')

    def test_cannot_register_as_admin(self):
        self.assertEqual(self.sign_in(role='admin').status_code, 200)
        self.assertEqual(User.objects.get(email='g@example.com').role, 'patient')

    def test_unverified_google_email(self):
        self.assertEqual(self.sign_in(verified=False).status_code, 400)
        self.assertFalse(User.objects.filter(email='g@example.com').exists())
