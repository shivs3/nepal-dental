import uuid
from django.db import models
from django.utils import timezone
from utils.models import TimestampedModel
from apps.accounts.models import User
from utils.private_files import private_storage


class ChatRoom(TimestampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    patient = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='patient_chat_rooms',
    )
    clinic = models.ForeignKey(
        'clinics.Clinic', on_delete=models.CASCADE, related_name='chat_rooms',
    )
    dentist = models.ForeignKey(
        'dentists.Dentist', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='chat_rooms',
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'chat_rooms'
        unique_together = [('patient', 'clinic')]
        indexes = [
            models.Index(fields=['patient', 'is_active']),
            models.Index(fields=['clinic', 'is_active']),
        ]

    def __str__(self):
        return f'Chat: {self.patient.email} <-> {self.clinic.name}'

    @property
    def last_message(self):
        return self.messages.order_by('-created_at').first()

    @property
    def unread_count_for(self):
        """Call with a user to get their unread count."""
        return lambda user: self.messages.filter(is_read=False).exclude(sender=user).count()


class ChatMessage(TimestampedModel):
    MESSAGE_TYPE_CHOICES = [
        ('text', 'Text'),
        ('image', 'Image'),
        ('file', 'File'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    message_type = models.CharField(max_length=10, choices=MESSAGE_TYPE_CHOICES, default='text')
    content = models.TextField(blank=True)
    file = models.FileField(upload_to='chat/files/', storage=private_storage, null=True, blank=True)
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'chat_messages'
        ordering = ['created_at']
        indexes = [
            models.Index(fields=['room', 'created_at']),
            models.Index(fields=['room', 'is_read']),
        ]

    def __str__(self):
        return f'[{self.message_type}] {self.sender.email} in room {self.room_id}'

    def mark_read(self):
        if not self.is_read:
            self.is_read = True
            self.read_at = timezone.now()
            self.save(update_fields=['is_read', 'read_at'])
