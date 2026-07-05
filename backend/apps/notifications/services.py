import logging
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.utils import timezone
from .models import Notification, NotificationPreference, PushToken

logger = logging.getLogger(__name__)


class NotificationService:
    @staticmethod
    def send(user, title, body, notification_type='system', data=None):
        """
        Create a Notification record and push it to the user's WebSocket group.
        Respects the user's NotificationPreference.
        """
        if data is None:
            data = {}

        # Determine channel flags based on preferences
        pref = None
        try:
            pref = user.notification_preference
        except NotificationPreference.DoesNotExist:
            pref, _ = NotificationPreference.objects.get_or_create(user=user)

        notification = Notification.objects.create(
            user=user,
            title=title,
            body=body,
            notification_type=notification_type,
            data=data,
        )

        # Push via WebSocket channel layer
        NotificationService._push_to_ws(user, notification)

        # Queue async channels
        from .tasks import send_push_notification
        if pref.allows_push(notification_type):
            send_push_notification.delay(
                str(user.id), title, body, data,
            )

        return notification

    @staticmethod
    def send_bulk(users, title, body, notification_type='system', data=None):
        """Send the same notification to multiple users."""
        if data is None:
            data = {}
        notifications = []
        for user in users:
            try:
                n = NotificationService.send(user, title, body, notification_type, data)
                notifications.append(n)
            except Exception as exc:
                logger.error(f'Failed to notify user {user.id}: {exc}')
        return notifications

    @staticmethod
    def send_appointment_reminder(appointment):
        """Send appointment reminder to the patient."""
        user = appointment.patient if hasattr(appointment, 'patient') else None
        if user is None:
            return

        clinic_name = getattr(getattr(appointment, 'clinic', None), 'name', 'your clinic')
        scheduled_at = getattr(appointment, 'scheduled_at', None)
        time_str = scheduled_at.strftime('%d %b %Y at %I:%M %p') if scheduled_at else 'soon'

        NotificationService.send(
            user=user,
            title='Appointment Reminder',
            body=f'You have an appointment at {clinic_name} on {time_str}.',
            notification_type='reminder',
            data={
                'appointment_id': str(appointment.id),
                'clinic_name': clinic_name,
                'scheduled_at': str(scheduled_at),
            },
        )

    @staticmethod
    def send_payment_confirmation(payment):
        """Send payment confirmation to the payer."""
        user = getattr(payment, 'user', None) or getattr(payment, 'patient', None)
        if user is None:
            return

        amount = getattr(payment, 'amount', 0)
        currency = getattr(payment, 'currency', 'NPR')

        NotificationService.send(
            user=user,
            title='Payment Confirmed',
            body=f'Your payment of {currency} {amount} has been confirmed.',
            notification_type='payment',
            data={
                'payment_id': str(payment.id),
                'amount': str(amount),
                'currency': currency,
            },
        )

    @staticmethod
    def _push_to_ws(user, notification):
        """Push notification to WebSocket group channel."""
        channel_layer = get_channel_layer()
        if channel_layer is None:
            return
        group_name = f'notifications_{user.id}'
        try:
            async_to_sync(channel_layer.group_send)(
                group_name,
                {
                    'type': 'notification.message',
                    'notification_id': str(notification.id),
                    'title': notification.title,
                    'body': notification.body,
                    'notification_type': notification.notification_type,
                    'data': notification.data,
                    'created_at': notification.created_at.isoformat(),
                },
            )
        except Exception as exc:
            logger.warning(f'WebSocket push failed for user {user.id}: {exc}')
