import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth.models import AnonymousUser


class NotificationConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        user = self.scope.get('user')
        if user is None or isinstance(user, AnonymousUser) or not user.is_authenticated:
            await self.close(code=4001)
            return

        self.user = user
        self.group_name = f'notifications_{user.id}'

        await self.channel_layer.group_add(
            self.group_name,
            self.channel_name,
        )
        await self.accept()
        await self.send(text_data=json.dumps({
            'type': 'connection_established',
            'message': 'Connected to notification stream.',
        }))

    async def disconnect(self, close_code):
        if hasattr(self, 'group_name'):
            await self.channel_layer.group_discard(
                self.group_name,
                self.channel_name,
            )

    async def receive(self, text_data):
        try:
            data = json.loads(text_data)
        except json.JSONDecodeError:
            return

        msg_type = data.get('type')

        if msg_type == 'ping':
            await self.send(text_data=json.dumps({'type': 'pong'}))

        elif msg_type == 'mark_read':
            notification_id = data.get('notification_id')
            if notification_id:
                await self._mark_notification_read(notification_id)
                await self.send(text_data=json.dumps({
                    'type': 'marked_read',
                    'notification_id': notification_id,
                }))

    async def notification_message(self, event):
        """Handler called by channel layer group_send with type='notification.message'."""
        await self.send(text_data=json.dumps({
            'type': 'notification',
            'id': event.get('notification_id'),
            'title': event.get('title'),
            'body': event.get('body'),
            'notification_type': event.get('notification_type'),
            'data': event.get('data', {}),
            'created_at': event.get('created_at'),
        }))

    @database_sync_to_async
    def _mark_notification_read(self, notification_id):
        from .models import Notification
        try:
            notif = Notification.objects.get(id=notification_id, user=self.user)
            notif.mark_read()
        except Notification.DoesNotExist:
            pass
