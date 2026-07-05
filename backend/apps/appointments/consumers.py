import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async


class AppointmentConsumer(AsyncWebsocketConsumer):
    """
    WebSocket consumer that sends real-time appointment status updates
    to patients and clinic staff.

    Connect URL: ws/appointments/?token=<jwt_token>
    Supports room-based groups:
      - patient_{user_id}   — personal updates for the patient
      - clinic_{clinic_id}  — all updates for a clinic
    """

    async def connect(self):
        self.user = self.scope.get('user')
        if self.user is None or not self.user.is_authenticated:
            await self.close(code=4001)
            return

        self.user_group = f'patient_{self.user.id}'
        await self.channel_layer.group_add(self.user_group, self.channel_name)

        # If clinic owner, also join clinic group
        if self.user.role == 'clinic_owner':
            clinic_id = await self._get_clinic_id()
            if clinic_id:
                self.clinic_group = f'clinic_{clinic_id}'
                await self.channel_layer.group_add(self.clinic_group, self.channel_name)

        # If dentist, join dentist group
        if self.user.role == 'dentist':
            dentist_id = await self._get_dentist_id()
            if dentist_id:
                self.dentist_group = f'dentist_{dentist_id}'
                await self.channel_layer.group_add(self.dentist_group, self.channel_name)

        await self.accept()
        await self.send(text_data=json.dumps({
            'type': 'connection_established',
            'message': 'Connected to NepalDental appointment updates.',
            'user_id': str(self.user.id),
        }))

    async def disconnect(self, close_code):
        if hasattr(self, 'user_group'):
            await self.channel_layer.group_discard(self.user_group, self.channel_name)
        if hasattr(self, 'clinic_group'):
            await self.channel_layer.group_discard(self.clinic_group, self.channel_name)
        if hasattr(self, 'dentist_group'):
            await self.channel_layer.group_discard(self.dentist_group, self.channel_name)

    async def receive(self, text_data):
        """Handle incoming messages from WebSocket client."""
        try:
            data = json.loads(text_data)
            msg_type = data.get('type', '')

            if msg_type == 'ping':
                await self.send(text_data=json.dumps({'type': 'pong'}))
            elif msg_type == 'subscribe_appointment':
                appointment_id = data.get('appointment_id')
                if appointment_id:
                    group_name = f'appointment_{appointment_id}'
                    await self.channel_layer.group_add(group_name, self.channel_name)
                    await self.send(text_data=json.dumps({
                        'type': 'subscribed',
                        'appointment_id': appointment_id,
                    }))
        except json.JSONDecodeError:
            await self.send(text_data=json.dumps({'type': 'error', 'message': 'Invalid JSON.'}))

    # --- Group message handlers ---

    async def appointment_status_update(self, event):
        """Receive appointment status update from channel layer and forward to WebSocket."""
        await self.send(text_data=json.dumps({
            'type': 'appointment_status_update',
            'appointment_id': event['appointment_id'],
            'booking_reference': event.get('booking_reference', ''),
            'status': event['status'],
            'status_display': event.get('status_display', ''),
            'message': event.get('message', ''),
            'timestamp': event.get('timestamp', ''),
        }))

    async def appointment_created(self, event):
        await self.send(text_data=json.dumps({
            'type': 'appointment_created',
            'appointment_id': event['appointment_id'],
            'booking_reference': event.get('booking_reference', ''),
            'patient_name': event.get('patient_name', ''),
            'appointment_date': event.get('appointment_date', ''),
            'appointment_time': event.get('appointment_time', ''),
            'timestamp': event.get('timestamp', ''),
        }))

    async def appointment_cancelled(self, event):
        await self.send(text_data=json.dumps({
            'type': 'appointment_cancelled',
            'appointment_id': event['appointment_id'],
            'booking_reference': event.get('booking_reference', ''),
            'reason': event.get('reason', ''),
            'timestamp': event.get('timestamp', ''),
        }))

    # --- DB helpers ---

    @database_sync_to_async
    def _get_clinic_id(self):
        try:
            clinic = self.user.owned_clinics.filter(is_active=True).first()
            return str(clinic.id) if clinic else None
        except Exception:
            return None

    @database_sync_to_async
    def _get_dentist_id(self):
        try:
            dentist = self.user.dentist_profile
            return str(dentist.id) if dentist else None
        except Exception:
            return None
