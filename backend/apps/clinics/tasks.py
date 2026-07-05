import logging
from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings
from django.db.models import Avg

logger = logging.getLogger(__name__)


@shared_task
def update_clinic_ratings():
    """Recalculate average_rating and total_reviews for all clinics from their review records."""
    from .models import Clinic
    try:
        from apps.reviews.models import Review
    except ImportError:
        logger.warning('update_clinic_ratings: reviews app not found, skipping.')
        return

    updated = 0
    for clinic in Clinic.objects.filter(is_active=True):
        reviews = Review.objects.filter(clinic=clinic, is_active=True)
        count = reviews.count()
        avg = reviews.aggregate(avg=Avg('rating'))['avg'] or 0.0
        clinic.total_reviews = count
        clinic.average_rating = round(avg, 2)
        clinic.save(update_fields=['total_reviews', 'average_rating', 'updated_at'])
        updated += 1

    logger.info('update_clinic_ratings: updated %d clinics.', updated)
    return updated


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def send_clinic_verification_email(self, clinic_id: str, verification_status: str):
    """Notify clinic owner of their verification result."""
    from .models import Clinic
    try:
        clinic = Clinic.objects.select_related('owner').get(id=clinic_id)
    except Clinic.DoesNotExist:
        logger.error('send_clinic_verification_email: clinic %s not found', clinic_id)
        return

    status_display = {
        'verified': 'approved',
        'rejected': 'rejected',
        'pending': 'set back to pending review',
    }.get(verification_status, verification_status)

    subject = f'NepalDental — Clinic Verification {status_display.capitalize()}'
    if verification_status == 'verified':
        body = (
            f'Dear {clinic.owner.first_name},\n\n'
            f'Great news! Your clinic "{clinic.name}" has been verified on NepalDental.com.\n\n'
            f'Patients can now discover and book appointments with your clinic.\n\n'
            f'— The NepalDental Team'
        )
    elif verification_status == 'rejected':
        body = (
            f'Dear {clinic.owner.first_name},\n\n'
            f'We regret to inform you that your clinic "{clinic.name}" could not be verified at this time.\n\n'
            f'Please ensure all required documents are submitted correctly and contact our support team for assistance.\n\n'
            f'— The NepalDental Team'
        )
    else:
        body = (
            f'Dear {clinic.owner.first_name},\n\n'
            f'Your clinic "{clinic.name}" verification status has been updated to: {status_display}.\n\n'
            f'— The NepalDental Team'
        )

    try:
        send_mail(
            subject=subject,
            message=body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[clinic.owner.email],
            fail_silently=False,
        )
        logger.info('Clinic verification email sent: clinic=%s status=%s', clinic_id, verification_status)
    except Exception as exc:
        logger.exception('Failed to send clinic verification email to %s', clinic.owner.email)
        raise self.retry(exc=exc)
