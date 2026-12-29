import datetime

from django.contrib.auth.models import Group
from django.core.cache import cache
from django.test import TestCase

from apps.accounts.models import User
from apps.clinics.models import Clinic, ClinicService
from apps.directory.models import Location, Treatment, TreatmentPrice
from apps.directory.roles import setup_roles


class DirectoryTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        setup_roles()
        cls.city = Location.objects.create(name='Lalitpur', kind='city', latitude='27.6644', longitude='85.3188')
        cls.implant = Treatment.objects.create(name='Dental Implants', category='implant', is_published=True, aliases=['implant'])
        cls.rct = Treatment.objects.create(name='Root Canal Treatment', category='rootcanal', is_published=True)

    def setUp(self):
        cache.clear()

    def clinic(self, name='Alpha Dental', **values):
        defaults = dict(
            city='Lalitpur', district='lalitpur', location=self.city, phone='+9779841000001',
            latitude='27.6700000', longitude='85.3200000', publication_status='published',
        )
        return Clinic.objects.create(name=name, **{**defaults, **values})

    def service(self, clinic, treatment, **values):
        return ClinicService.objects.create(
            clinic=clinic, treatment=treatment, name=treatment.name, **{'is_confirmed': True, **values})

    def price(self, clinic, treatment, amount, **values):
        return TreatmentPrice.objects.create(clinic=clinic, treatment=treatment, price_min=amount, **{
            'source_type': 'clinic_direct', 'verified_on': datetime.date(2026, 1, 1), 'is_published': True, **values})

    def user(self, email, role='patient', group=None, **values):
        user = User.objects.create_user(email=email, password='Pass-word-123', first_name='A', last_name='B', role=role, **values)
        if group:
            user.is_staff = True
            user.save()
            user.groups.add(Group.objects.get(name=group))
        return user
