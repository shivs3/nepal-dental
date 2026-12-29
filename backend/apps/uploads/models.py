import uuid
from django.db import models
from utils.models import TimestampedModel
from apps.accounts.models import User
from utils.private_files import private_storage


class UploadedFile(TimestampedModel):
    FILE_TYPE_CHOICES = [
        ('image', 'Image'),
        ('document', 'Document'),
        ('xray', 'X-Ray'),
        ('prescription', 'Prescription'),
        ('report', 'Report'),
        ('other', 'Other'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='uploaded_files')
    file = models.FileField(upload_to='uploads/%Y/%m/', storage=private_storage)
    original_filename = models.CharField(max_length=255)
    file_type = models.CharField(max_length=20, choices=FILE_TYPE_CHOICES, default='other')
    file_size = models.PositiveBigIntegerField(help_text='Size in bytes')
    mime_type = models.CharField(max_length=100, blank=True)
    is_processed = models.BooleanField(default=False)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = 'uploads_files'
        ordering = ['-created_at']
        indexes = [models.Index(fields=['user', 'file_type'])]

    def __str__(self):
        return f'{self.original_filename} ({self.user.email})'

    @property
    def file_url(self):
        return self.file.url if self.file else None

    @property
    def file_size_human(self):
        size = self.file_size
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024:
                return f'{size:.1f} {unit}'
            size /= 1024
        return f'{size:.1f} TB'
