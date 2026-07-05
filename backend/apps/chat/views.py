import logging
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from .models import ChatRoom, ChatMessage
from .serializers import ChatRoomSerializer, ChatMessageSerializer

logger = logging.getLogger(__name__)


class ChatRoomViewSet(viewsets.ModelViewSet):
    serializer_class = ChatRoomSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'post', 'head', 'options']

    def get_queryset(self):
        user = self.request.user
        if user.role == 'clinic_owner':
            return ChatRoom.objects.filter(clinic__owner=user, is_active=True)
        return ChatRoom.objects.filter(patient=user, is_active=True)

    def create(self, request):
        clinic_id = request.data.get('clinic_id')
        if not clinic_id:
            return Response({'success': False, 'message': 'clinic_id is required.'}, status=400)
        from apps.clinics.models import Clinic
        try:
            clinic = Clinic.objects.get(id=clinic_id, is_active=True)
        except Clinic.DoesNotExist:
            return Response({'success': False, 'message': 'Clinic not found.'}, status=404)

        room, created = ChatRoom.objects.get_or_create(
            patient=request.user, clinic=clinic,
            defaults={'is_active': True},
        )
        serializer = self.get_serializer(room, context={'request': request})
        return Response(
            {'success': True, 'data': serializer.data},
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class ChatMessageViewSet(viewsets.ModelViewSet):
    serializer_class = ChatMessageSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'post', 'head', 'options']

    def get_queryset(self):
        room_id = self.request.query_params.get('room_id') or self.kwargs.get('room_id')
        if not room_id:
            return ChatMessage.objects.none()
        user = self.request.user
        rooms = ChatRoom.objects.filter(id=room_id).filter(
            patient=user
        ) | ChatRoom.objects.filter(id=room_id, clinic__owner=user)
        if not rooms.exists():
            return ChatMessage.objects.none()
        return ChatMessage.objects.filter(room_id=room_id).order_by('created_at')

    def perform_create(self, serializer):
        serializer.save(sender=self.request.user)

    @action(detail=False, methods=['post'], url_path='mark-read')
    def mark_read(self, request):
        room_id = request.data.get('room_id')
        if not room_id:
            return Response({'success': False, 'message': 'room_id required.'}, status=400)
        from django.utils import timezone
        ChatMessage.objects.filter(
            room_id=room_id, is_read=False
        ).exclude(sender=request.user).update(
            is_read=True, read_at=timezone.now()
        )
        return Response({'success': True, 'message': 'Messages marked as read.'})
