"""
Listings that exist before this release were already public, and services entered
by verified clinics were already shown. Keep both as they were; new records start
out waiting for review.
"""
from django.db import migrations


def forwards(apps, schema_editor):
    Clinic = apps.get_model('clinics', 'Clinic')
    ClinicService = apps.get_model('clinics', 'ClinicService')
    Clinic.objects.filter(is_active=True, deleted_at__isnull=True).update(publication_status='published')
    ClinicService.objects.filter(clinic__is_verified=True).update(is_confirmed=True)


class Migration(migrations.Migration):
    dependencies = [('clinics', '0003_clinic_location_clinic_meta_description_and_more')]
    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
