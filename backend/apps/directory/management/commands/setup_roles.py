from django.core.management.base import BaseCommand

from apps.directory.roles import setup_roles


class Command(BaseCommand):
    help = 'Create the staff roles (groups) and reset their permissions.'

    def handle(self, *args, **options):
        for name, count in setup_roles().items():
            self.stdout.write(f'{name}: {count} permissions')
