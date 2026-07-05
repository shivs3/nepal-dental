from django.apps import AppConfig


class ChatConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.chat'

    def ready(self):
        try:
            import apps.chat.signals  # noqa: F401
        except ImportError:
            pass
