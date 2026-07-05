import logging
from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from django.template.loader import render_to_string

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def send_verification_email(self, user_id: str, otp_code: str):
    """Send email OTP to verify a user's email address."""
    from .models import User
    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        logger.error('send_verification_email: user %s not found', user_id)
        return

    subject = 'Verify your NepalDental account'
    message = (
        f'Hello {user.first_name},\n\n'
        f'Your email verification code is: {otp_code}\n\n'
        f'This code expires in 15 minutes.\n\n'
        f'If you did not create an account on NepalDental.com, please ignore this email.\n\n'
        f'— The NepalDental Team'
    )

    try:
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=False,
        )
        logger.info('Verification email sent to %s', user.email)
    except Exception as exc:
        logger.exception('Failed to send verification email to %s', user.email)
        raise self.retry(exc=exc)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def send_password_reset_email(self, user_id: str, otp_code: str):
    """Send password reset OTP email."""
    from .models import User
    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        logger.error('send_password_reset_email: user %s not found', user_id)
        return

    subject = 'NepalDental — Password Reset OTP'
    message = (
        f'Hello {user.first_name},\n\n'
        f'You requested a password reset. Your OTP is: {otp_code}\n\n'
        f'This code expires in 15 minutes.\n\n'
        f'If you did not request this, please secure your account immediately.\n\n'
        f'— The NepalDental Team'
    )

    try:
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=False,
        )
        logger.info('Password reset email sent to %s', user.email)
    except Exception as exc:
        logger.exception('Failed to send password reset email to %s', user.email)
        raise self.retry(exc=exc)


@shared_task
def cleanup_expired_otps():
    """Periodically remove used or expired OTP records older than 24 hours."""
    from .models import OTPVerification
    cutoff = timezone.now() - timezone.timedelta(hours=24)
    deleted_count, _ = OTPVerification.objects.filter(
        created_at__lt=cutoff,
    ).filter(
        is_used=True,
    ).delete()
    # Also hard-delete un-used but very stale (72 h) OTPs
    stale_cutoff = timezone.now() - timezone.timedelta(hours=72)
    stale_count, _ = OTPVerification.objects.filter(
        created_at__lt=stale_cutoff,
    ).delete()
    total = deleted_count + stale_count
    logger.info('cleanup_expired_otps: removed %d OTP records', total)
    return total
