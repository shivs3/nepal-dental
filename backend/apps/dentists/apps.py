from django.apps import AppConfig


class DentistsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.dentists'

    def ready(self):
        try:
            import apps.dentists.signals  # noqa: F401
        except ImportError:
            pass
