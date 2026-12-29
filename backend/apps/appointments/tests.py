import datetime
import re
from unittest import mock

from django.conf import settings
from django.core import mail
from django.core.cache import cache
from django.test import SimpleTestCase
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.clinics.models import Clinic
from apps.dentists.models import Dentist
from config.celery import app

from .models import Appointment, AppointmentSlot
from .tasks import send_appointment_reminders

URL = '/api/v1/appointments/appointments/'


class BookingCase(APITestCase):
    def setUp(self):
        cache.clear()
        user = lambda name, role: User.objects.create_user(
            email=f'{name}@example.com', password='Long-pass-word-1', first_name=name, last_name='Rai',
            phone=f'+97798000000{len(name):02d}', role=role, is_verified=True)
        self.patient, self.stranger, owner = user('mina', 'patient'), user('other', 'patient'), user('olivia', 'clinic_owner')
        self.clinic = Clinic.objects.create(
            name='Test Dental', city='Kathmandu', owner=owner, publication_status='published', accepts_online_requests=True)
        self.dentist = Dentist.objects.create(full_name='Asha Rai', clinic=self.clinic, is_published=True)
        self.date = timezone.localdate() + datetime.timedelta(days=3)
        self.slot = AppointmentSlot.objects.create(
            dentist=self.dentist, date=self.date, start_time='11:00', end_time='11:30')

    def book(self):
        return self.client.post(URL, {
            'clinic': str(self.clinic.pk), 'dentist': str(self.dentist.pk),
            'appointment_date': str(self.date), 'appointment_time': '11:00',
        }, format='json')


class BookingTests(BookingCase):
    def test_book_list_and_cancel(self):
        self.client.force_authenticate(self.patient)
        booked = self.book()
        self.assertEqual(booked.status_code, 201, booked.content)
        self.assertEqual(booked.json()['data']['status'], 'pending')

        mine = self.client.get(f'{URL}my-appointments/').json()
        self.assertEqual((mine['count'], mine['total_pages'], len(mine['results'])), (1, 1, 1))

        pk = mine['results'][0]['id']
        self.assertEqual(self.client.post(f'{URL}{pk}/cancel/', {}, format='json').status_code, 200)
        self.assertEqual(Appointment.objects.get().status, 'cancelled')
        self.slot.refresh_from_db()
        self.assertFalse(self.slot.is_booked)

    def test_bad_dentist_is_a_plain_error(self):
        self.client.force_authenticate(self.patient)
        self.assertEqual(self.client.post(URL, {'dentist': 'x'}, format='json').status_code, 400)

    def test_one_time_cannot_be_taken_twice(self):
        self.client.force_authenticate(self.patient)
        self.book()
        self.client.force_authenticate(self.stranger)
        self.assertEqual(self.book().status_code, 400)

    def test_strangers_and_patients_cannot_change_it(self):
        self.client.force_authenticate(self.patient)
        self.book()
        pk = Appointment.objects.get().pk
        self.client.patch(f'{URL}{pk}/', {'status': 'confirmed'}, format='json')
        self.assertEqual(Appointment.objects.get().status, 'pending')
        self.client.force_authenticate(self.stranger)
        self.assertEqual(self.client.get(f'{URL}{pk}/').status_code, 404)
        self.assertEqual(self.client.get(f'{URL}my-appointments/').json()['count'], 0)


class SignInTests(APITestCase):
    def test_sign_in_returns_what_the_settings_form_shows(self):
        cache.clear()
        User.objects.create_user(
            email='mina@example.com', password='Long-pass-word-1', first_name='Mina', last_name='Rai',
            phone='+9779800000004', role='patient', is_verified=True)
        user = self.client.post('/api/v1/auth/login/', {
            'email': 'mina@example.com', 'password': 'Long-pass-word-1'}, format='json').json()['data']['user']
        self.assertEqual((user['first_name'], user['last_name'], user['phone']), ('Mina', 'Rai', '+9779800000004'))


class EmailTests(BookingCase):
    """What patients are told, and when. Times are Nepal time."""

    def test_booking_email_does_not_claim_confirmation(self):
        self.client.force_authenticate(self.patient)
        with self.captureOnCommitCallbacks(execute=True):
            self.book()
        self.assertIn('booking received', mail.outbox[0].subject)
        self.assertIn('not confirmed until the clinic', mail.outbox[0].body)

    def test_patient_hears_when_the_clinic_confirms(self):
        self.client.force_authenticate(self.patient)
        self.book()
        mail.outbox.clear()
        self.client.force_authenticate(self.clinic.owner)
        url = f'{URL}{Appointment.objects.get().pk}/'
        for _ in range(2):  # Saving again must not send again.
            self.assertEqual(self.client.patch(url, {'status': 'confirmed'}, format='json').status_code, 200)
        self.assertEqual([m.subject.split(' — ')[0] for m in mail.outbox], ['NepalDental: Appointment confirmed'])

    def test_reminders_go_once_and_on_time(self):
        self.client.force_authenticate(self.patient)
        self.book()
        mail.outbox.clear()
        start = timezone.make_aware(datetime.datetime.combine(self.date, datetime.time(11)))
        hour = datetime.timedelta(hours=1)
        for before, minutes, total in ((26, 1440, 0), (23.75, 1440, 1), (23.25, 1440, 1), (2, 60, 1), (0.75, 60, 2), (0.25, 60, 2)):
            with mock.patch('django.utils.timezone.now', return_value=start - before * hour):
                send_appointment_reminders(minutes)
            self.assertEqual(len(mail.outbox), total, (before, minutes))


class QueueTests(SimpleTestCase):
    def test_the_worker_listens_to_every_queue_in_use(self):
        compose = (settings.BASE_DIR.parent / 'docker-compose.yml')
        if not compose.exists():
            self.skipTest('Only the backend folder is here.')
        listened = re.search(r'worker .*-Q (\S+)', compose.read_text()).group(1).split(',')
        for name in app.tasks:
            if name.startswith('apps.'):
                self.assertIn(app.amqp.router.route({}, name)['queue'].name, listened)
