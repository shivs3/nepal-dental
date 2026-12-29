"""Profiles that exist before this release were already public; keep them so."""
from django.db import migrations
from django.utils.text import slugify


def forwards(apps, schema_editor):
    Dentist = apps.get_model('dentists', 'Dentist')
    Dentist.objects.filter(is_active=True, deleted_at__isnull=True).update(is_published=True)
    used = set()
    for dentist in Dentist.objects.filter(slug__isnull=True).order_by('created_at'):
        base, n = slugify(dentist.full_name) or 'dentist', 1
        slug = base
        while slug in used or Dentist.objects.filter(slug=slug).exists():
            n += 1
            slug = f'{base}-{n}'
        used.add(slug)
        Dentist.objects.filter(pk=dentist.pk).update(slug=slug)


class Migration(migrations.Migration):
    dependencies = [('dentists', '0003_dentist_is_published')]
    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
