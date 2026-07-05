from django.apps import AppConfig


class PaymentsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.payments'

    def ready(self):
        try:
            import apps.payments.signals  # noqa: F401
        except ImportError:
            pass
