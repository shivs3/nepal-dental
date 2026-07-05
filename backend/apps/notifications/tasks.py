import logging
from celery import shared_task
from django.conf import settings

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3, default_retry_delay=30)
def send_push_notification(self, user_id, title, body, data=None):
    """
    Send a push notification to all active push tokens for a user.
    Uses FCM (Firebase Cloud Messaging) when configured.
    """
    if data is None:
        data = {}
    try:
        from apps.notifications.models import PushToken
        tokens = PushToken.objects.filter(user_id=user_id, is_active=True).values_list('token', 'platform')

        if not tokens:
            logger.info(f'No active push tokens for user {user_id}')
            return {'sent': 0}

        sent = 0
        for token, platform in tokens:
            try:
                _deliver_push(token, platform, title, body, data)
                sent += 1
            except Exception as exc:
                logger.warning(f'Push delivery failed for token {token[:20]}...: {exc}')

        logger.info(f'Sent {sent} push notifications for user {user_id}')
        return {'sent': sent}
    except Exception as exc:
        logger.error(f'send_push_notification error for user {user_id}: {exc}')
        raise self.retry(exc=exc)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def send_sms_otp(self, phone, otp):
    """
    Send an OTP SMS to a phone number.
    Integrates with Sparrow SMS or similar Nepal SMS gateway.
    """
    try:
        import requests
        sms_token = getattr(settings, 'SPARROW_SMS_TOKEN', None)
        sms_from = getattr(settings, 'SPARROW_SMS_FROM', 'NepDental')

        if not sms_token:
            logger.warning('SPARROW_SMS_TOKEN not configured. SMS not sent.')
            return {'sent': False, 'reason': 'No SMS token configured'}

        payload = {
            'token': sms_token,
            'from': sms_from,
            'to': phone,
            'text': f'Your NepalDental verification code is: {otp}. Valid for 10 minutes.',
        }
        response = requests.post(
            'https://api.sparrowsms.com/v2/sms/',
            data=payload,
            timeout=10,
        )
        response.raise_for_status()
        logger.info(f'SMS OTP sent to {phone}')
        return {'sent': True, 'phone': phone}
    except Exception as exc:
        logger.error(f'SMS OTP failed for {phone}: {exc}')
        raise self.retry(exc=exc)


@shared_task(bind=True, max_retries=2)
def send_bulk_notification(self, user_ids, title, body, notification_type='system', data=None):
    """
    Send notification to a list of user IDs in bulk.
    Creates DB records and dispatches push tasks.
    """
    if data is None:
        data = {}
    try:
        from apps.accounts.models import User
        from apps.notifications.models import Notification
        from apps.notifications.services import NotificationService

        users = User.objects.filter(id__in=user_ids, is_active=True)
        count = 0
        for user in users:
            try:
                NotificationService.send(user, title, body, notification_type, data)
                count += 1
            except Exception as exc:
                logger.warning(f'Bulk notify failed for user {user.id}: {exc}')

        logger.info(f'Bulk notification sent to {count}/{len(user_ids)} users')
        return {'sent': count, 'total': len(user_ids)}
    except Exception as exc:
        logger.error(f'send_bulk_notification error: {exc}')
        raise self.retry(exc=exc)


def _deliver_push(token, platform, title, body, data):
    """
    Internal helper: delivers push notification via FCM HTTP v1 API.
    Silently no-ops if FCM is not configured.
    """
    fcm_key = getattr(settings, 'FCM_SERVER_KEY', None)
    if not fcm_key:
        return

    import requests
    headers = {
        'Authorization': f'key={fcm_key}',
        'Content-Type': 'application/json',
    }
    payload = {
        'to': token,
        'notification': {
            'title': title,
            'body': body,
        },
        'data': {str(k): str(v) for k, v in data.items()},
    }
    response = requests.post(
        'https://fcm.googleapis.com/fcm/send',
        json=payload,
        headers=headers,
        timeout=10,
    )
    response.raise_for_status()
