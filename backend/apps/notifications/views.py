from rest_framework import viewsets, generics, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from .models import Notification, NotificationPreference, PushToken
from .serializers import NotificationSerializer, NotificationPreferenceSerializer, PushTokenSerializer


class NotificationViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = Notification.objects.filter(user=self.request.user)
        notification_type = self.request.query_params.get('type')
        is_read = self.request.query_params.get('is_read')
        if notification_type:
            qs = qs.filter(notification_type=notification_type)
        if is_read is not None:
            qs = qs.filter(is_read=is_read.lower() == 'true')
        return qs

    def list(self, request, *args, **kwargs):
        qs = self.get_queryset()
        unread_count = qs.filter(is_read=False).count()
        page = self.paginate_queryset(qs)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            paginated = self.get_paginated_response(serializer.data).data
            paginated['unread_count'] = unread_count
            return Response({'success': True, 'data': paginated})
        serializer = self.get_serializer(qs, many=True)
        return Response({'success': True, 'data': serializer.data, 'unread_count': unread_count})

    def retrieve(self, request, *args, **kwargs):
        instance = get_object_or_404(Notification, pk=kwargs['pk'], user=request.user)
        serializer = self.get_serializer(instance)
        return Response({'success': True, 'data': serializer.data})

    @action(detail=True, methods=['post'], url_path='mark-read')
    def mark_read(self, request, pk=None):
        notification = get_object_or_404(Notification, pk=pk, user=request.user)
        notification.mark_read()
        return Response({'success': True, 'message': 'Notification marked as read.'})

    @action(detail=False, methods=['post'], url_path='mark-all-read')
    def mark_all_read(self, request):
        updated = Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
        return Response({'success': True, 'message': f'{updated} notifications marked as read.'})

    @action(detail=False, methods=['delete'], url_path='delete-all')
    def delete_all(self, request):
        deleted_count, _ = Notification.objects.filter(user=request.user).delete()
        return Response({'success': True, 'message': f'{deleted_count} notifications deleted.'})


class NotificationPreferenceView(generics.RetrieveUpdateAPIView):
    serializer_class = NotificationPreferenceSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        obj, _ = NotificationPreference.objects.get_or_create(user=self.request.user)
        return obj

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return Response({'success': True, 'data': serializer.data})

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({'success': True, 'data': serializer.data})


class PushTokenView(generics.CreateAPIView):
    serializer_class = PushTokenSerializer
    permission_classes = [IsAuthenticated]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        token_obj = serializer.save()
        return Response(
            {'success': True, 'data': PushTokenSerializer(token_obj).data},
            status=status.HTTP_201_CREATED,
        )

    def delete(self, request, *args, **kwargs):
        token_str = request.data.get('token')
        if token_str:
            PushToken.objects.filter(user=request.user, token=token_str).update(is_active=False)
        return Response({'success': True, 'message': 'Push token deactivated.'})
