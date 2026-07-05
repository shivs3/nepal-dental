import json
import logging
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.utils import timezone

logger = logging.getLogger(__name__)


class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        user = self.scope['user']
        if not user or not user.is_authenticated:
            await self.close(code=4001)
            return

        self.room_id = self.scope['url_route']['kwargs']['room_id']
        self.room_group = f'chat_{self.room_id}'

        # Verify user belongs to this room
        if not await self.user_in_room(user, self.room_id):
            await self.close(code=4003)
            return

        await self.channel_layer.group_add(self.room_group, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        if hasattr(self, 'room_group'):
            await self.channel_layer.group_discard(self.room_group, self.channel_name)

    async def receive(self, text_data=None, bytes_data=None):
        if not text_data:
            return
        try:
            data = json.loads(text_data)
        except json.JSONDecodeError:
            return

        msg_type = data.get('type', 'message')
        if msg_type == 'message':
            content = data.get('content', '').strip()
            if not content:
                return

            user = self.scope['user']
            message = await self.save_message(user, self.room_id, content)

            await self.channel_layer.group_send(self.room_group, {
                'type': 'chat_message',
                'message_id': str(message.id),
                'content': content,
                'sender_id': str(user.id),
                'sender_name': user.full_name,
                'sender_avatar': user.avatar.url if user.avatar else None,
                'created_at': message.created_at.isoformat(),
            })
        elif msg_type == 'read':
            await self.mark_messages_read(self.scope['user'], self.room_id)

    async def chat_message(self, event):
        await self.send(text_data=json.dumps({
            'type': 'message',
            'message_id': event['message_id'],
            'content': event['content'],
            'sender_id': event['sender_id'],
            'sender_name': event['sender_name'],
            'sender_avatar': event['sender_avatar'],
            'created_at': event['created_at'],
        }))

    @database_sync_to_async
    def user_in_room(self, user, room_id):
        from .models import ChatRoom
        return ChatRoom.objects.filter(
            id=room_id, is_active=True
        ).filter(
            patient=user
        ).union(
            ChatRoom.objects.filter(id=room_id, is_active=True, clinic__owner=user)
        ).exists()

    @database_sync_to_async
    def save_message(self, user, room_id, content):
        from .models import ChatRoom, ChatMessage
        room = ChatRoom.objects.get(id=room_id)
        return ChatMessage.objects.create(
            room=room,
            sender=user,
            message_type='text',
            content=content,
        )

    @database_sync_to_async
    def mark_messages_read(self, user, room_id):
        from .models import ChatMessage
        ChatMessage.objects.filter(
            room_id=room_id, is_read=False
        ).exclude(sender=user).update(
            is_read=True, read_at=timezone.now()
        )
