import uuid
from django.db import models
from utils.models import TimestampedModel
from apps.accounts.models import User


class Notification(models.Model):
    NOTIFICATION_TYPE_CHOICES = [
        ('appointment', 'Appointment'),
        ('payment', 'Payment'),
        ('review', 'Review'),
        ('system', 'System'),
        ('emergency', 'Emergency'),
        ('chat', 'Chat'),
        ('reminder', 'Reminder'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=255)
    body = models.TextField()
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPE_CHOICES, default='system')
    data = models.JSONField(default=dict, blank=True)
    is_read = models.BooleanField(default=False)
    is_sent_email = models.BooleanField(default=False)
    is_sent_sms = models.BooleanField(default=False)
    is_sent_push = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'notifications_notification'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'is_read']),
            models.Index(fields=['user', 'notification_type']),
            models.Index(fields=['created_at']),
        ]

    def __str__(self):
        return f'{self.notification_type}: {self.title} -> {self.user.email}'

    def mark_read(self):
        if not self.is_read:
            self.is_read = True
            self.save(update_fields=['is_read'])


class NotificationPreference(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='notification_preference')
    email_appointment = models.BooleanField(default=True)
    email_payment = models.BooleanField(default=True)
    email_review = models.BooleanField(default=True)
    email_system = models.BooleanField(default=True)
    sms_appointment = models.BooleanField(default=True)
    sms_payment = models.BooleanField(default=False)
    sms_emergency = models.BooleanField(default=True)
    push_appointment = models.BooleanField(default=True)
    push_payment = models.BooleanField(default=True)
    push_chat = models.BooleanField(default=True)
    push_promotions = models.BooleanField(default=False)
    push_emergency = models.BooleanField(default=True)

    class Meta:
        db_table = 'notifications_preference'

    def __str__(self):
        return f'Preferences for {self.user.email}'

    def allows_email(self, notification_type):
        mapping = {
            'appointment': self.email_appointment,
            'payment': self.email_payment,
            'review': self.email_review,
            'system': self.email_system,
        }
        return mapping.get(notification_type, True)

    def allows_push(self, notification_type):
        mapping = {
            'appointment': self.push_appointment,
            'payment': self.push_payment,
            'chat': self.push_chat,
            'emergency': self.push_emergency,
        }
        return mapping.get(notification_type, False)


class PushToken(models.Model):
    PLATFORM_CHOICES = [
        ('android', 'Android'),
        ('ios', 'iOS'),
        ('web', 'Web'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='push_tokens')
    token = models.TextField(unique=True)
    platform = models.CharField(max_length=10, choices=PLATFORM_CHOICES)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'notifications_push_token'
        indexes = [
            models.Index(fields=['user', 'is_active']),
            models.Index(fields=['platform']),
        ]

    def __str__(self):
        return f'{self.user.email} - {self.platform}'
