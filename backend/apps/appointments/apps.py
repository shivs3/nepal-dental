from django.apps import AppConfig


class AppointmentsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.appointments'

    def ready(self):
        try:
            import apps.appointments.signals  # noqa: F401
        except ImportError:
            pass
