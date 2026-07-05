from rest_framework import serializers
from .models import ChatRoom, ChatMessage
from apps.accounts.models import User


class ChatMessageSerializer(serializers.ModelSerializer):
    sender_name = serializers.SerializerMethodField()
    sender_avatar = serializers.SerializerMethodField()

    class Meta:
        model = ChatMessage
        fields = [
            'id', 'room', 'sender', 'sender_name', 'sender_avatar',
            'message_type', 'content', 'file', 'is_read', 'read_at', 'created_at',
        ]
        read_only_fields = ['id', 'sender', 'is_read', 'read_at', 'created_at']

    def get_sender_name(self, obj):
        return obj.sender.full_name

    def get_sender_avatar(self, obj):
        request = self.context.get('request')
        if obj.sender.avatar and request:
            return request.build_absolute_uri(obj.sender.avatar.url)
        return None


class ChatRoomSerializer(serializers.ModelSerializer):
    last_message = serializers.SerializerMethodField()
    unread_count = serializers.SerializerMethodField()
    clinic_name = serializers.CharField(source='clinic.name', read_only=True)
    patient_name = serializers.CharField(source='patient.full_name', read_only=True)

    class Meta:
        model = ChatRoom
        fields = [
            'id', 'patient', 'patient_name', 'clinic', 'clinic_name',
            'is_active', 'last_message', 'unread_count', 'created_at',
        ]
        read_only_fields = ['id', 'patient', 'created_at']

    def get_last_message(self, obj):
        last = obj.messages.order_by('-created_at').first()
        if last:
            return {'content': last.content, 'created_at': last.created_at.isoformat()}
        return None

    def get_unread_count(self, obj):
        request = self.context.get('request')
        if not request:
            return 0
        return obj.messages.filter(is_read=False).exclude(sender=request.user).count()
