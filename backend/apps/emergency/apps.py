from django.apps import AppConfig


class EmergencyConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.emergency'

    def ready(self):
        try:
            import apps.emergency.signals  # noqa: F401
        except ImportError:
            pass
