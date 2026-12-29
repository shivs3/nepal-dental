import datetime
from unittest import mock

from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from rest_framework.test import APIClient

from apps.appointments.models import Appointment
from apps.clinics.hours import is_open_at, is_open_weekend
from apps.dentists.models import Dentist
from apps.directory.intent import parse
from apps.directory.models import AppointmentRequest, ClinicSubmission, Location, Treatment
from apps.directory.search import search_clinics

from .base import DirectoryTestCase

API = '/api/v1/'
HOURS = {d: {'open': '09:00', 'close': '17:00', 'is_closed': False} for d in ('sun', 'mon', 'tue', 'wed', 'thu', 'fri')}


class ApiTestCase(DirectoryTestCase):
    def setUp(self):
        super().setUp()
        self.api = APIClient()

    def as_user(self, user):
        api = APIClient()
        api.force_authenticate(user)
        return api

    def names(self, **params):
        response = self.api.get(API + 'clinics/', params)
        self.assertEqual(response.status_code, 200, response.content)
        return [c['name'] for c in response.json()['results']]


class SearchTests(ApiTestCase):
    def setUp(self):
        super().setUp()
        self.near = self.clinic('Near Dental', opening_hours={**HOURS, 'sat': {'open': '10:00', 'close': '14:00'}})
        self.far = self.clinic('Far Dental', latitude='28.2096000', longitude='83.9856000', city='Pokhara',
                               location=Location.objects.create(name='Pokhara', kind='city'), website='https://example.com')
        self.hidden = self.clinic('Hidden Dental', publication_status='pending_review')
        self.service(self.near, self.implant)
        self.price(self.near, self.implant, 45000)
        self.price(self.far, self.implant, 80000)

    def test_only_published_clinics(self):
        self.assertCountEqual(self.names(), ['Near Dental', 'Far Dental'])
        self.assertEqual(self.api.get(f'{API}clinics/{self.hidden.slug}/').status_code, 404)

    def test_location_and_radius(self):
        self.assertEqual(self.names(location='lalitpur'), ['Near Dental'])
        self.assertEqual(self.names(lat='27.67', lng='85.32', radius_km='5'), ['Near Dental'])
        self.assertEqual(self.names(lat='27.67', lng='85.32', sort='nearest'), ['Near Dental', 'Far Dental'])
        body = self.api.get(API + 'clinics/', {'lat': '28.2096', 'lng': '83.9856'}).json()['results']
        self.assertEqual(body[0]['distance_km'], 0.0)
        self.assertAlmostEqual(body[1]['distance_km'], 144, delta=6)

    def test_treatment_needs_evidence(self):
        self.clinic('Claims Nothing')
        unconfirmed = self.clinic('Unconfirmed')
        self.service(unconfirmed, self.implant, is_confirmed=False)
        self.price(unconfirmed, self.rct, 5000, is_published=False)
        self.assertCountEqual(self.names(treatment='dental-implants'), ['Near Dental', 'Far Dental'])
        self.assertEqual(self.names(treatment='root-canal-treatment'), [])

    def test_prices_and_sorting(self):
        self.assertEqual(self.names(treatment='dental-implants', price_max='50000'), ['Near Dental'])
        self.assertEqual(self.names(treatment='dental-implants', price_min='60000'), ['Far Dental'])
        self.assertEqual(self.names(treatment='dental-implants', sort='lowest_price'), ['Near Dental', 'Far Dental'])
        self.assertEqual(self.names(has_website='true'), ['Far Dental'])

    def test_hours(self):
        self.assertEqual(self.names(weekend='true'), ['Near Dental'])
        nepal = timezone.get_default_timezone()
        for hour, expected in ((10, ['Near Dental']), (20, [])):
            moment = datetime.datetime(2026, 6, 1, hour, tzinfo=nepal)  # a Monday
            with mock.patch('django.utils.timezone.now', return_value=moment):
                qs, _ = search_clinics({'open_now': 'true'})
                self.assertEqual([c.name for c in qs], expected)

    def test_natural_language(self):
        response = self.api.get(API + 'clinics/', {'q': 'Find the best dental implant clinic near Lalitpur under NPR 50,000'}).json()
        self.assertEqual([c['name'] for c in response['results']], ['Near Dental'])
        info = response['interpreted']
        self.assertEqual((info['treatment']['slug'], info['location']['slug'], info['price_max'], info['sort']),
                         ('dental-implants', 'lalitpur', 50000, 'rating'))

    def test_bad_values(self):
        for params in ({'lat': 'x', 'lng': '1'}, {'lat': '27'}, {'price_max': 'NaN'}, {'treatment': 'nope'}, {'radius_km': '9999'}):
            self.assertEqual(self.api.get(API + 'clinics/', params).status_code, 400, params)
        for q in ("' OR 1=1 --", '%', '<script>', '\\', 'a' * 500):
            self.assertEqual(self.api.get(API + 'clinics/', {'q': q}).status_code, 200, q)


class IntentTests(DirectoryTestCase):
    def parsed(self, text):
        return parse(text, Treatment.objects.all(), Location.objects.all())

    def test_money(self):
        for text, high in (('under 50k', 50000), ('below rs 1,20,000', 120000), ('up to 1 lakh', 100000), ('रु ५०००० सम्म', 50000)):
            self.assertEqual(self.parsed('implant ' + text).price_max, high, text)
        both = self.parsed('implant between 20000 and 50000')
        self.assertEqual((both.price_min, both.price_max), (20000, 50000))

    def test_words(self):
        self.assertTrue(self.parsed('dentist near me open now').near_me)
        self.assertEqual(self.parsed('dentist open now').flags, ['open_now'])
        self.assertEqual(self.parsed('Everest dental').text, 'everest')
        self.assertEqual(self.parsed('cheap root canal treatment in lalitpur').sort, 'lowest_price')


class HoursTests(DirectoryTestCase):
    def at(self, hours, day, hour):
        return is_open_at(hours, datetime.datetime(2026, 6, day, hour, tzinfo=timezone.get_default_timezone()))

    def test_open(self):
        self.assertTrue(self.at(HOURS, 1, 10))
        self.assertFalse(self.at(HOURS, 1, 18))
        self.assertIsNone(self.at(HOURS, 6, 10))  # Saturday was never given
        self.assertFalse(self.at({'sat': {'is_closed': True}}, 6, 10))
        self.assertIsNone(is_open_at({}))
        self.assertTrue(self.at({'mon': {'open': '20:00', 'close': '02:00'}}, 2, 1))
        self.assertFalse(is_open_weekend(HOURS))


class RequestTests(ApiTestCase):
    url = API + 'directory/appointment-requests/'

    def payload(self, clinic, **values):
        return {'clinic': clinic.slug, 'treatment': 'dental-implants', 'name': 'Test Person', 'phone': '9841234567',
                'preferred_date': str(timezone.localdate() + datetime.timedelta(days=2)), 'preferred_time': 'Morning',
                'message': 'Upper & lower? #1', 'consent': True, **values}

    def test_whatsapp_and_email(self):
        clinic = self.clinic(whatsapp='+9779841000002', email='desk@example.com')
        response = self.api.post(self.url, self.payload(clinic), format='json')
        self.assertEqual(response.status_code, 201, response.content)
        data = response.json()['data']
        self.assertEqual([c['type'] for c in data['channels']], ['whatsapp', 'email', 'phone'])
        whatsapp, email = data['channels'][0]['url'], data['channels'][1]['url']
        self.assertTrue(whatsapp.startswith('https://wa.me/9779841000002?text=Hello%2C%20I%20found%20your%20clinic'))
        self.assertIn('Upper%20%26%20lower%3F%20%231', whatsapp)
        self.assertIn('subject=Appointment%20Request%20%E2%80%93%20NepalDental.com', email)
        self.assertFalse(data['clinic_sees_request'])
        self.assertIsNotNone(AppointmentRequest.objects.get().consent_at)

    def test_phone_only(self):
        data = self.api.post(self.url, self.payload(self.clinic()), format='json').json()['data']
        self.assertEqual([c['type'] for c in data['channels']], ['phone'])

    def test_rejected(self):
        clinic, hidden = self.clinic(), self.clinic('Hidden', publication_status='draft')
        yesterday = str(timezone.localdate() - datetime.timedelta(days=1))
        for bad in ({'consent': False}, {'phone': '12'}, {'name': ''}, {'preferred_date': yesterday}, {'company_fax': 'x'},
                    {'clinic': hidden.slug}, {'treatment': 'nope'}, {'email': 'nope'}):
            with mock.patch('apps.directory.views.SubmissionThrottle.allow_request', return_value=True):
                response = self.api.post(self.url, {**self.payload(clinic), **bad}, format='json')
            self.assertEqual(response.status_code, 400, bad)
        self.assertFalse(AppointmentRequest.objects.exists())

    def test_rate_limited(self):
        clinic = self.clinic()
        with mock.patch('utils.throttling.SubmissionThrottle.get_rate', return_value='3/hour'):
            codes = [self.api.post(self.url, self.payload(clinic), format='json').status_code for _ in range(4)]
        self.assertEqual(codes[0], 201)
        self.assertEqual(codes[-1], 429)

    def test_not_readable_by_the_public(self):
        self.assertEqual(self.api.get(self.url).status_code, 405)
        self.assertEqual(self.api.get(API + 'directory/owner/requests/').status_code, 401)

    def test_owner_sees_only_own(self):
        owner, other = self.user('o@example.com', 'clinic_owner'), self.user('p@example.com', 'clinic_owner')
        mine = self.clinic('Mine', owner=owner, accepts_online_requests=True)
        self.clinic('Theirs', owner=other, accepts_online_requests=True)
        data = self.api.post(self.url, self.payload(mine), format='json').json()['data']
        self.assertTrue(data['clinic_sees_request'])
        item = AppointmentRequest.objects.get()
        listed = self.as_user(owner).get(API + 'directory/owner/requests/').json()['results']
        self.assertEqual([r['reference'] for r in listed], [data['reference']])
        self.assertEqual(self.as_user(other).get(API + 'directory/owner/requests/').json()['results'], [])
        url = f'{API}directory/owner/requests/{item.pk}/'
        self.assertEqual(self.as_user(other).patch(url, {'status': 'confirmed'}, format='json').status_code, 404)
        self.assertEqual(self.as_user(owner).patch(url, {'status': 'spam'}, format='json').status_code, 400)
        self.assertEqual(self.as_user(owner).patch(url, {'status': 'confirmed', 'name': 'X'}, format='json').status_code, 200)
        item.refresh_from_db()
        self.assertEqual((item.status, item.name), ('confirmed', 'Test Person'))
        for status, count in (('confirmed', 1), ('new', 0)):
            answer = self.as_user(owner).get(API + 'directory/owner/requests/', {'status': status}).json()
            self.assertEqual(answer['count'], count, status)


class SubmissionTests(ApiTestCase):
    url = API + 'directory/submissions/'
    who = {'contact_name': 'Test Person', 'contact_phone': '9841234567', 'contact_email': 'x@example.com'}

    def test_new_clinic_waits_for_approval(self):
        response = self.api.post(self.url, {**self.who, 'kind': 'new', 'details': {
            'name': 'Fresh Dental', 'city': 'Lalitpur', 'phone': '9841000009', 'treatments': ['dental-implants'],
            'verification_status': 'verified', 'opening_hours': {'mon': {'open': '09:00', 'close': '17:00'}},
        }}, format='json')
        self.assertEqual(response.status_code, 201, response.content)
        self.assertNotIn('verification_status', ClinicSubmission.objects.get().payload)
        self.assertEqual(self.names(), [])

    def test_invalid(self):
        clinic = self.clinic()
        for bad in ({'kind': 'new', 'details': {'name': 'X'}}, {'kind': 'claim'},
                    {'kind': 'update', 'clinic': clinic.slug, 'details': {'website': 'javascript:alert(1)'}},
                    {'kind': 'update', 'clinic': clinic.slug, 'details': {'opening_hours': {'mon': {'open': '9', 'close': '5'}}}}):
            with mock.patch('apps.directory.views.SubmissionThrottle.allow_request', return_value=True):
                self.assertEqual(self.api.post(self.url, {**self.who, **bad}, format='json').status_code, 400, bad)


class OwnerTests(ApiTestCase):
    def test_changes_to_a_public_clinic_are_held(self):
        owner = self.user('o@example.com', 'clinic_owner')
        clinic = self.clinic(owner=owner)
        response = self.as_user(owner).patch(f'{API}clinics/{clinic.slug}/', {'phone': '9841555555'}, format='json')
        self.assertEqual(response.status_code, 200, response.content)
        clinic.refresh_from_db()
        self.assertEqual(clinic.phone, '+9779841000001')
        self.assertEqual(ClinicSubmission.objects.get().kind, 'update')

    def test_strangers_cannot_edit(self):
        clinic = self.clinic(owner=self.user('o@example.com', 'clinic_owner'))
        url = f'{API}clinics/{clinic.slug}/'
        for user in (self.user('a@example.com', 'clinic_owner'), self.user('b@example.com')):
            self.assertEqual(self.as_user(user).patch(url, {'name': 'Mine'}, format='json').status_code, 403)
            self.assertEqual(self.as_user(user).delete(url).status_code, 403)
        self.assertEqual(self.api.patch(url, {'name': 'Mine'}, format='json').status_code, 401)

    def test_dashboard_with_two_clinics(self):
        owner = self.user('o@example.com', 'clinic_owner')
        self.clinic('One', owner=owner)
        two = self.clinic('Two', owner=owner)
        api = self.as_user(owner)
        self.assertEqual(api.get(API + 'dashboard/clinic/').json()['data']['clinic']['name'], 'One')
        self.assertEqual(api.get(API + 'dashboard/clinic/', {'clinic': two.slug}).json()['data']['clinic']['name'], 'Two')


class StaffApiTests(ApiTestCase):
    def test_limited_staff_are_not_api_administrators(self):
        researcher = self.as_user(self.user('r@example.com', group='Data Researcher'))
        admin = self.as_user(self.user('ad@example.com', 'admin'))
        for path in ('dashboard/admin/', 'admin-panel/users/'):
            self.assertEqual(researcher.get(API + path).status_code, 403, path)
            self.assertEqual(admin.get(API + path).status_code, 200, path)


class BookingTests(ApiTestCase):
    def setUp(self):
        super().setUp()
        self.patient = self.user('pat@example.com')
        self.owner = self.user('o@example.com', 'clinic_owner')

    def book(self, clinic, service=None, dentist_clinic=None):
        user = self.user(f'd{Dentist.objects.count()}@example.com', 'dentist')
        dentist = Dentist.objects.create(user=user, clinic=dentist_clinic or clinic)
        day = str(timezone.localdate() + datetime.timedelta(days=3))
        return self.as_user(self.patient).post(API + 'appointments/appointments/', {
            'clinic': str(clinic.pk), 'dentist': str(dentist.pk), 'service': str(service.pk) if service else None,
            'appointment_date': day, 'appointment_time': '10:00', 'amount': '1',
        }, format='json')

    def test_only_clinics_that_joined_can_be_booked(self):
        self.assertEqual(self.book(self.clinic('Unclaimed')).status_code, 400)
        joined = self.clinic('Joined', owner=self.owner, accepts_online_requests=True)
        self.assertEqual(self.book(joined, dentist_clinic=self.clinic('Elsewhere')).status_code, 400)
        response = self.book(joined, self.service(joined, self.implant, price_min=9000))
        self.assertEqual(response.status_code, 201, response.content)
        item = Appointment.objects.get()
        self.assertEqual((item.amount, item.status), (9000, 'pending'))
        self.assertEqual(len(self.as_user(self.patient).get(API + 'dashboard/patient/').json()['data']['upcoming_appointments']), 1)
        overview = self.as_user(self.owner).get(API + 'dashboard/clinic/').json()['data']
        self.assertEqual(overview['pending_appointments'], 1)
        self.assertEqual(overview['recent_appointments'][0]['patient_name'], self.patient.full_name)

        url = f'{API}appointments/appointments/{item.pk}/'
        for change in ({'payment_status': 'paid'}, {'amount': '0'}, {'status': 'confirmed'}):
            self.assertEqual(self.as_user(self.patient).patch(url, change, format='json').status_code, 400, change)


class PrivateFileTests(ApiTestCase):
    def upload(self, name, kind='application/pdf'):
        return self.as_user(self.user(f'{name}@example.com'[:40])).post(API + 'uploads/', {
            'file': SimpleUploadedFile(name, b'%PDF-1.4 test', content_type=kind), 'file_type': 'report'})

    def test_signed_link(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder, self.settings(MEDIA_ROOT=folder):
            response = self.upload('scan.pdf')
            self.assertEqual(response.status_code, 201, response.content)
            url = response.json()['data']['file_url']
            path = url[url.index('/api/'):]
            opened = self.api.get(path)
            self.assertEqual(b''.join(opened.streaming_content), b'%PDF-1.4 test')
            self.assertEqual(self.api.get(path[:-4] + 'abc/').status_code, 404)
            with mock.patch('time.time', return_value=timezone.now().timestamp() + 4000):
                self.assertEqual(self.api.get(path).status_code, 404)
            self.assertEqual(self.upload('page.html', 'image/png').status_code, 400)


class PublicContentTests(ApiTestCase):
    def test_owner_details_never_leak(self):
        owner = self.user('secret@example.com', 'clinic_owner')
        clinic = self.clinic(owner=owner)
        for path in ('clinics/', f'clinics/{clinic.slug}/'):
            self.assertNotContains(self.api.get(API + path), 'secret@example.com')

    def test_sitemap_leaves_out_thin_pages(self):
        self.clinic('A')
        self.assertEqual(self.api.get(API + 'directory/sitemap/').json()['data']['locations'], [])
        self.clinic('B')
        self.clinic('C')
        self.assertEqual([x['slug'] for x in self.api.get(API + 'directory/sitemap/').json()['data']['locations']], ['lalitpur'])

    def test_autocomplete(self):
        self.clinic('Lali Smiles')
        items = self.api.get(API + 'directory/autocomplete/', {'q': 'lal'}).json()['data']
        self.assertEqual({i['type'] for i in items}, {'location', 'clinic'})
