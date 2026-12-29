from apps.clinics.models import Clinic
from apps.directory.dedupe import THRESHOLD, compare, merge
from apps.directory.models import Redirect

from .base import DirectoryTestCase


class CompareTests(DirectoryTestCase):
    def score(self, a, b):
        blank = dict(phone='', latitude=None, longitude=None, address='')
        return compare(Clinic(**{**blank, **a}), Clinic(**{**blank, **b}))[0]

    def test_same_clinic(self):
        for a, b in (
            ({'name': 'Everest Dental Clinic', 'phone': '9841000001'}, {'name': 'Everest Dental Care', 'phone': '+977 9841000001'}),
            ({'name': 'Everest Dental', 'latitude': 27.7, 'longitude': 85.3}, {'name': 'Everest Dental', 'latitude': 27.7005, 'longitude': 85.3}),
            ({'name': 'Everest Dental', 'website': 'https://www.everest.example/a'}, {'name': 'Everest Dental', 'website': 'http://everest.example'}),
        ):
            self.assertGreaterEqual(self.score(a, b), THRESHOLD, (a, b))

    def test_different_clinics(self):
        for a, b in (
            # The generic words match, the names do not.
            ({'name': 'Smile Dental Clinic'}, {'name': 'Everest Dental Clinic'}),
            # One common name in two towns.
            ({'name': 'Smile Dental', 'latitude': 27.7, 'longitude': 85.3}, {'name': 'Smile Dental', 'latitude': 28.2, 'longitude': 83.98}),
            # A page on a shared site says nothing.
            ({'name': 'Smile Dental', 'website': 'https://facebook.com/a'}, {'name': 'Smile Dental', 'website': 'https://facebook.com/b'}),
        ):
            self.assertLess(self.score(a, b), THRESHOLD, (a, b))


class MergeTests(DirectoryTestCase):
    def test_merge_keeps_known_values_and_redirects(self):
        staff = self.user('s@example.com')
        keep = self.clinic('Alpha Dental', website='')
        drop = self.clinic('Alpha Dental Care', phone='+9779841000002', website='https://alpha.example')
        self.price(drop, self.implant, 50000)
        merge(keep, drop, staff)
        keep.refresh_from_db(), drop.refresh_from_db()
        self.assertEqual((keep.phone, keep.website), ('+9779841000001', 'https://alpha.example'))
        self.assertEqual(keep.treatment_prices.count(), 1)
        self.assertNotEqual(drop.publication_status, 'published')
        self.assertEqual(Redirect.objects.get(old_path=f'/clinics/{drop.slug}').new_path, f'/clinics/{keep.slug}')
