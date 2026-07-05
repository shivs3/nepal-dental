from rest_framework import serializers
from .models import Notification, NotificationPreference, PushToken


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = [
            'id', 'title', 'body', 'notification_type', 'data',
            'is_read', 'is_sent_email', 'is_sent_sms', 'is_sent_push', 'created_at',
        ]
        read_only_fields = [
            'id', 'title', 'body', 'notification_type', 'data',
            'is_sent_email', 'is_sent_sms', 'is_sent_push', 'created_at',
        ]


class NotificationPreferenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = NotificationPreference
        fields = [
            'email_appointment', 'email_payment', 'email_review', 'email_system',
            'sms_appointment', 'sms_payment', 'sms_emergency',
            'push_appointment', 'push_payment', 'push_chat', 'push_promotions', 'push_emergency',
        ]


class PushTokenSerializer(serializers.ModelSerializer):
    class Meta:
        model = PushToken
        fields = ['id', 'token', 'platform', 'is_active', 'created_at']
        read_only_fields = ['id', 'created_at']

    def create(self, validated_data):
        user = self.context['request'].user
        token = validated_data['token']
        # Deactivate existing tokens for this token string
        PushToken.objects.filter(token=token).update(is_active=False)
        obj, _ = PushToken.objects.update_or_create(
            token=token,
            defaults={
                'user': user,
                'platform': validated_data['platform'],
                'is_active': True,
            }
        )
        return obj
