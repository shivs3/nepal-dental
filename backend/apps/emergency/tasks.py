import logging
import math
from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=2, default_retry_delay=10)
def notify_emergency_clinics(self, emergency_request_id):
    """
    Notify all nearby emergency clinics about a new emergency request.
    Sends urgent notifications via the notification service.
    """
    try:
        from apps.emergency.models import EmergencyRequest, EmergencyClinic
        from apps.notifications.services import NotificationService

        emergency = EmergencyRequest.objects.select_related(
            'patient', 'assigned_clinic',
        ).get(id=emergency_request_id)

        ec_qs = EmergencyClinic.objects.select_related('clinic__owner').filter(
            clinic__is_active=True,
        )

        notified = 0
        for ec in ec_qs:
            clinic = ec.clinic

            # Calculate distance if coordinates are available
            if (emergency.latitude and emergency.longitude and
                    getattr(clinic, 'latitude', None) and getattr(clinic, 'longitude', None)):
                dist = _haversine(
                    emergency.latitude, emergency.longitude,
                    float(clinic.latitude), float(clinic.longitude),
                )
                if dist > 50:
                    continue  # Skip clinics more than 50 km away

            # Notify clinic owner if they exist
            owner = getattr(clinic, 'owner', None)
            if owner:
                NotificationService.send(
                    user=owner,
                    title=f'EMERGENCY: {emergency.get_urgency_level_display()} Dental Emergency',
                    body=(
                        f'Patient: {emergency.patient_name} | '
                        f'Phone: {emergency.patient_phone} | '
                        f'Location: {emergency.location_text or "Not specified"} | '
                        f'Details: {emergency.description[:100]}'
                    ),
                    notification_type='emergency',
                    data={
                        'emergency_id': str(emergency.id),
                        'urgency_level': emergency.urgency_level,
                        'patient_name': emergency.patient_name,
                        'patient_phone': emergency.patient_phone,
                        'latitude': str(emergency.latitude or ''),
                        'longitude': str(emergency.longitude or ''),
                    },
                )
                notified += 1

        logger.info(
            f'Emergency {emergency_request_id}: notified {notified} clinics.'
        )
        return {'emergency_id': emergency_request_id, 'notified_clinics': notified}

    except EmergencyRequest.DoesNotExist:
        logger.error(f'EmergencyRequest {emergency_request_id} not found.')
        return {'error': 'Emergency request not found'}
    except Exception as exc:
        logger.error(f'notify_emergency_clinics error: {exc}')
        raise self.retry(exc=exc)


def _haversine(lat1, lon1, lat2, lon2):
    R = 6371
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = (math.sin(dphi / 2) ** 2 +
         math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2)
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
