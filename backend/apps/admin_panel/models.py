import uuid
from django.db import models
from utils.models import TimestampedModel
from apps.accounts.models import User


class SystemSetting(models.Model):
    key = models.CharField(max_length=100, unique=True)
    value = models.JSONField(default=dict)
    description = models.TextField(blank=True)
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'admin_panel_system_settings'
        ordering = ['key']

    def __str__(self):
        return self.key

    @classmethod
    def get(cls, key, default=None):
        try:
            return cls.objects.get(key=key).value
        except cls.DoesNotExist:
            return default

    @classmethod
    def set(cls, key, value, user=None, description=''):
        obj, _ = cls.objects.update_or_create(
            key=key,
            defaults={'value': value, 'updated_by': user, 'description': description},
        )
        return obj
