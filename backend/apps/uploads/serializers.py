from rest_framework import serializers
from .models import UploadedFile

ALLOWED_IMAGE_TYPES = ['image/jpeg', 'image/png', 'image/webp', 'image/gif']
ALLOWED_DOC_TYPES = [
    'application/pdf',
    'application/msword',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
]
ALLOWED_EXTENSIONS = ('.jpg', '.jpeg', '.png', '.webp', '.gif', '.pdf', '.doc', '.docx')
MAX_IMAGE_SIZE = 10 * 1024 * 1024   # 10 MB
MAX_DOC_SIZE = 25 * 1024 * 1024     # 25 MB


class FileUploadSerializer(serializers.Serializer):
    file = serializers.FileField()
    file_type = serializers.ChoiceField(
        choices=['image', 'document', 'xray', 'prescription', 'report', 'other'],
        default='other',
    )

    def validate_file(self, value):
        mime = getattr(value, 'content_type', '')
        size = value.size
        # The declared type is only the browser's word, so the file name has to agree.
        if not value.name.lower().endswith(ALLOWED_EXTENSIONS):
            raise serializers.ValidationError('Unsupported file type. Allowed: JPEG, PNG, WebP, GIF, PDF, DOC, DOCX.')
        if mime in ALLOWED_IMAGE_TYPES and size > MAX_IMAGE_SIZE:
            raise serializers.ValidationError('Image must be under 10 MB.')
        if mime in ALLOWED_DOC_TYPES and size > MAX_DOC_SIZE:
            raise serializers.ValidationError('Document must be under 25 MB.')
        if mime not in ALLOWED_IMAGE_TYPES + ALLOWED_DOC_TYPES:
            raise serializers.ValidationError(
                'Unsupported file type. Allowed: JPEG, PNG, WebP, PDF, DOC, DOCX.'
            )
        return value


class UploadedFileSerializer(serializers.ModelSerializer):
    file_url = serializers.ReadOnlyField()
    file_size_human = serializers.ReadOnlyField()

    class Meta:
        model = UploadedFile
        fields = [
            'id', 'file_url', 'original_filename', 'file_type',
            'file_size', 'file_size_human', 'mime_type', 'created_at',
        ]
        read_only_fields = ['id', 'file_url', 'file_size', 'mime_type', 'created_at']
