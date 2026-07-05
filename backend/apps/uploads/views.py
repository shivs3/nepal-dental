import logging
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser
from .models import UploadedFile
from .serializers import FileUploadSerializer, UploadedFileSerializer

logger = logging.getLogger(__name__)


class FileUploadViewSet(viewsets.ViewSet):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def create(self, request):
        serializer = FileUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        uploaded = serializer.validated_data['file']
        file_type = serializer.validated_data['file_type']

        instance = UploadedFile.objects.create(
            user=request.user,
            file=uploaded,
            original_filename=uploaded.name,
            file_type=file_type,
            file_size=uploaded.size,
            mime_type=getattr(uploaded, 'content_type', ''),
        )

        out = UploadedFileSerializer(instance, context={'request': request})
        return Response({'success': True, 'data': out.data}, status=status.HTTP_201_CREATED)

    def list(self, request):
        qs = UploadedFile.objects.filter(user=request.user)
        file_type = request.query_params.get('file_type')
        if file_type:
            qs = qs.filter(file_type=file_type)
        serializer = UploadedFileSerializer(qs, many=True, context={'request': request})
        return Response({'success': True, 'data': serializer.data})

    def retrieve(self, request, pk=None):
        try:
            instance = UploadedFile.objects.get(id=pk, user=request.user)
        except UploadedFile.DoesNotExist:
            return Response({'success': False, 'message': 'File not found.'}, status=404)
        serializer = UploadedFileSerializer(instance, context={'request': request})
        return Response({'success': True, 'data': serializer.data})

    def destroy(self, request, pk=None):
        try:
            instance = UploadedFile.objects.get(id=pk, user=request.user)
        except UploadedFile.DoesNotExist:
            return Response({'success': False, 'message': 'File not found.'}, status=404)
        instance.file.delete(save=False)
        instance.delete()
        return Response({'success': True, 'message': 'File deleted.'}, status=status.HTTP_204_NO_CONTENT)
