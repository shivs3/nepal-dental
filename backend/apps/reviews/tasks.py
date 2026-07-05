import logging
from celery import shared_task
from django.db.models import Avg, Count

logger = logging.getLogger(__name__)


@shared_task(bind=True)
def update_clinic_rating(self, clinic_id: str):
    """Recalculate and persist a clinic's average rating and total reviews count."""
    from apps.reviews.models import Review
    from apps.clinics.models import Clinic

    try:
        clinic = Clinic.objects.get(id=clinic_id)
    except Clinic.DoesNotExist:
        logger.error(f'Clinic {clinic_id} not found')
        return

    stats = Review.objects.filter(
        clinic=clinic,
        is_approved=True,
        deleted_at__isnull=True,
    ).aggregate(avg=Avg('rating'), count_val=Count('id'))

    clinic.average_rating = round(stats['avg'] or 0, 2)
    clinic.total_reviews = stats['count_val'] or 0
    clinic.save(update_fields=['average_rating', 'total_reviews'])
    logger.info(
        f'Updated clinic {clinic_id} rating: {clinic.average_rating} ({clinic.total_reviews} reviews)'
    )
    return f'Clinic {clinic_id}: avg={clinic.average_rating}, total={clinic.total_reviews}'


@shared_task(bind=True)
def update_dentist_rating(self, dentist_id: str):
    """Recalculate and persist a dentist's average rating and total reviews count."""
    from apps.reviews.models import Review
    from apps.dentists.models import Dentist

    try:
        dentist = Dentist.objects.get(id=dentist_id)
    except Dentist.DoesNotExist:
        logger.error(f'Dentist {dentist_id} not found')
        return

    stats = Review.objects.filter(
        dentist=dentist,
        is_approved=True,
        deleted_at__isnull=True,
    ).aggregate(avg=Avg('rating'), count_val=Count('id'))

    dentist.average_rating = round(stats['avg'] or 0, 2)
    dentist.total_reviews = stats['count_val'] or 0
    dentist.save(update_fields=['average_rating', 'total_reviews'])
    logger.info(f'Updated dentist {dentist_id} rating: {dentist.average_rating}')
    return f'Dentist {dentist_id}: avg={dentist.average_rating}, total={dentist.total_reviews}'
