from django.apps import AppConfig


class ClinicsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.clinics'

    def ready(self):
        try:
            import apps.clinics.signals  # noqa: F401
        except ImportError:
            pass
