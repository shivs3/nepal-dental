import json
from pathlib import Path

from django.core.management.base import BaseCommand

from apps.directory.importing import from_osm, import_records

DEFAULT = Path(__file__).resolve().parents[2] / 'data' / 'osm_dental_nepal.json'


class Command(BaseCommand):
    help = 'Import dental clinics from an OpenStreetMap extract. They wait for review unless --publish is given.'

    def add_arguments(self, parser):
        parser.add_argument('file', nargs='?', default=str(DEFAULT))
        parser.add_argument(
            '--publish', action='store_true',
            help='Publish records without problems, labelled "unverified". Others still wait for review.',
        )

    def handle(self, *args, **options):
        data = json.loads(Path(options['file']).read_text(encoding='utf-8'))
        stats = import_records((from_osm(r, data['licence']) for r in data['records']), options['publish'])
        for key, value in sorted(stats.items()):
            self.stdout.write(f'{key}: {value}')
