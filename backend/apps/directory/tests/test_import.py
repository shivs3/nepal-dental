from io import StringIO

from django.core.management import call_command

from apps.clinics.models import Clinic
from apps.directory.importing import from_overture, import_records
from apps.directory.models import DuplicateCandidate

from .base import DirectoryTestCase


def record(name, **values):
    return from_overture({
        'id': values.pop('id', name), 'name': name, 'phone': '+9779841000009', 'website': '', 'facebook_url': '',
        'address': 'Pulchowk', 'lat': 27.68, 'lon': 85.31, 'province': 'bagmati', 'district': 'Lalitpur',
        'municipality': 'Lalitpur Metropolitan City', 'confidence': 0.9, 'datasets': [], **values}, 'CDLA-Permissive-2.0')


class OvertureTests(DirectoryTestCase):
    def test_known_clinic_gets_missing_phone_and_no_second_listing(self):
        clinic = self.clinic('Beta Dental Clinic', phone='', address='Old Road')
        records = [record('Beta Dental Clinic Pvt. Ltd.', lat=27.6705, lon=85.32)]
        stats = import_records(records, attach=True)
        clinic.refresh_from_db()
        self.assertEqual((stats['created'], clinic.phone, clinic.address), (0, '+9779841000009', 'Old Road'))
        self.assertEqual(import_records(records, attach=True)['unchanged'], 1)
        self.assertEqual(Clinic.objects.count(), 1)

    def test_only_clean_records_are_published_and_never_verified(self):
        self.clinic('Gamma Dental', phone='')
        import_records([
            record('Delta Dental', phone=''),
            record('Doubtful Dental', phone='', confidence=0.5),
            record('Dental Clinic', phone='', lat=27.60),
            record('Gamma Dental Care', phone='', lat=27.681, lon=85.32),  # 1.2 km from Gamma Dental
        ], attach=True)
        self.assertEqual(DuplicateCandidate.objects.count(), 1)
        pending = Clinic.objects.filter(publication_status='pending_review')
        self.assertEqual(pending.count(), 4)
        call_command('publish_checked', '--dry-run', stdout=StringIO())
        self.assertEqual(pending.count(), 4)
        call_command('publish_checked', stdout=StringIO())
        self.assertEqual(
            set(pending.values_list('name', flat=True)), {'Doubtful Dental', 'Dental Clinic', 'Gamma Dental Care'})
        self.assertEqual(Clinic.objects.get(name='Delta Dental').verification_status, 'unverified')

    def test_a_clinics_own_submission_is_not_published(self):
        self.clinic('Own Dental', publication_status='pending_review')
        call_command('publish_checked', stdout=StringIO())
        self.assertEqual(Clinic.objects.get().publication_status, 'pending_review')
