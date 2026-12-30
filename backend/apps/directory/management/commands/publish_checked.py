from collections import Counter

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.clinics.models import Clinic
from apps.directory.dedupe import scan
from apps.directory.models import DuplicateCandidate


class Command(BaseCommand):
    help = (
        'Publish collected clinics that passed every automatic check. They stay "unverified". Possible '
        'duplicates, doubtful names and clinics that sent in their own details still wait for a person.'
    )

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true', help='Only count.')

    @transaction.atomic
    def handle(self, *args, **options):
        everything = Clinic.objects.filter(deleted_at__isnull=True, is_active=True)
        scan(everything.exclude(publication_status='rejected').order_by('created_at'))
        # Of two listings that may be one clinic, the older may go live and the newer waits.
        newer = set()
        for pair in DuplicateCandidate.objects.filter(status='open').select_related('clinic', 'other'):
            newer.add(max(pair.clinic, pair.other, key=lambda c: (c.created_at, str(c.pk))).pk)

        stats = Counter()
        waiting = everything.filter(publication_status='pending_review', owner=None).prefetch_related('data_sources')
        for clinic in waiting:
            sources = [s for s in clinic.data_sources.all() if s.source_type in ('openstreetmap', 'directory', 'clinic_website')]
            if not sources:
                stats['held: not from a collected source'] += 1
            elif any(s.raw.get('_issues') for s in sources):
                stats['held: doubtful name or place'] += 1
            elif clinic.pk in newer:
                stats['held: possible duplicate'] += 1
            else:
                clinic.publication_status = 'published'
                clinic.save()
                stats['published'] += 1
        for key, value in sorted(stats.items()):
            self.stdout.write(f'{key}: {value}')
        if options['dry_run']:
            transaction.set_rollback(True)
            self.stdout.write('Nothing was saved.')
