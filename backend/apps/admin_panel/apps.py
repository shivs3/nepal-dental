from django.apps import AppConfig


class AdminPanelConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.admin_panel'

    def ready(self):
        try:
            import apps.admin_panel.signals  # noqa: F401
        except ImportError:
            pass
