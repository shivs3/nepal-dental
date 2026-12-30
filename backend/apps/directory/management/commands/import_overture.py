import json
from pathlib import Path

from django.core.management.base import BaseCommand

from apps.directory.importing import from_overture, import_records

DEFAULT = Path(__file__).resolve().parents[2] / 'data' / 'overture_dental_nepal.json'


class Command(BaseCommand):
    help = 'Import dental clinics from our Overture Maps extract. They wait for review; see publish_checked.'

    def add_arguments(self, parser):
        parser.add_argument('file', nargs='?', default=str(DEFAULT))

    def handle(self, *args, **options):
        data = json.loads(Path(options['file']).read_text(encoding='utf-8'))
        stats = import_records((from_overture(r, data['licence']) for r in data['records']), attach=True)
        for key, value in sorted(stats.items()):
            self.stdout.write(f'{key}: {value}')
